import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Component, EventEmitter, Output } from '@angular/core';
import { FormsModule } from '@angular/forms';

interface Message {
  content: string;
  isUser: boolean;
  timestamp: Date;
}

interface ChatResponse {
  response: string;
  session_id: string;
  action?: string;
  action_params?: {
    type?: string;
    generation?: number;
    query?: string;
    id?: number;
    name?: string;
    pokemon_ids?: number[];  // IDs específicos de la búsqueda RAG
    id_start?: number;       // Rango de IDs - inicio
    id_end?: number;         // Rango de IDs - fin
    type1?: string;          // Primer tipo para filtro dual
    type2?: string;          // Segundo tipo para filtro dual
  };
}

// Evento que se emite cuando el agente ejecuta una acción
export interface FilterAction {
  type: 'filter_type' | 'filter_generation' | 'filter_combined' | 'dual_type' | 'range_ids' | 'clear_filters' | 'search_description' | 'search_description_rag' | 'search_id' | 'search_name';
  params: {
    type?: string;
    generation?: number;
    query?: string;
    id?: number;
    name?: string;
    pokemon_ids?: number[];  // IDs específicos de la búsqueda RAG
    id_start?: number;       // Rango de IDs - inicio
    id_end?: number;         // Rango de IDs - fin
    type1?: string;          // Primer tipo para filtro dual
    type2?: string;          // Segundo tipo para filtro dual
  };
}

@Component({
  selector: 'app-chatbot',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './chatbot.component.html',
  styleUrls: ['./chatbot.component.css']
})
export class ChatbotComponent {
  @Output() filterAction = new EventEmitter<FilterAction>();
  
  isOpen = false;
  messages: Message[] = [];
  inputMessage = '';
  isLoading = false;
  sessionId = 'session_' + Date.now();
  
  private apiUrl = 'http://localhost:8001';
  
  // Mensaje de ayuda con todas las opciones
  private helpMessage = `🎮 <b>¡Tu Pokédex Inteligente!</b><br><br>` +
    `<b>═══ FILTROS BÁSICOS ═══</b><br><br>` +
    `🔥 <b>Por tipo:</b><br>• "Pokémon de fuego"<br>• "Muéstrame los tipo agua"<br><br>` +
    `🌟 <b>Por generación/región:</b><br>` +
    `• "Pokémon de Kanto" (Gen 1)<br>` +
    `• "Los de Johto" (Gen 2)<br>` +
    `• "Dame los de Hoenn" (Gen 3)<br>` +
    `• "Pokémon de Sinnoh" (Gen 4)<br>` +
    `• "Los de Teselia" (Gen 5)<br>` +
    `• "Pokémon de Kalos" (Gen 6)<br>` +
    `• "Los de Alola" (Gen 7)<br>` +
    `• "Pokémon de Galar" (Gen 8)<br>` +
    `• "Los de Paldea" (Gen 9)<br><br>` +
    `<b>═══ FILTROS AVANZADOS ═══</b><br><br>` +
    `🎯 <b>Combinado (tipo + región):</b><br>• "Fuego de Kanto"<br>• "Tipo agua de Johto"<br>• "Dragones de Hoenn"<br><br>` +
    `🔥💧 <b>Dos tipos a la vez:</b><br>• "Tipo fuego y volador"<br>• "Pokémon agua/hielo"<br>• "Que sean dragón y volador"<br><br>` +
    `📊 <b>Por rango de números:</b><br>• "Del 10 al 20"<br>• "Dame los pokémon del 100 al 150"<br><br>` +
    `<b>═══ BÚSQUEDAS ═══</b><br><br>` +
    `🔢 <b>Por número:</b><br>• "El pokémon 25"<br>• "Muéstrame el #150"<br><br>` +
    `🔤 <b>Por nombre:</b><br>• "Busca pikachu"<br>• "¿Dónde está Charizard?"<br><br>` +
    `🔍 <b>Por descripción (IA):</b><br>• "Uno que parezca un ratón"<br>• "Pokémon legendarios de fuego"<br><br>` +
    `<b>═══ OTROS ═══</b><br><br>` +
    `✨ <b>Ver todos:</b><br>• "Quita los filtros"<br>• "Limpiar búsqueda"`;

  constructor(private http: HttpClient) {
    // Mensaje de bienvenida
    this.messages.push({
      content: '¡Hola, entrenador! 👋✨<br><br>Bienvenido al Centro Pokémon. Soy tu asistente virtual y estoy aquí para ayudarte a explorar el mundo Pokémon.<br><br>¿Qué Pokémon te gustaría conocer hoy?',
      isUser: false,
      timestamp: new Date()
    });
  }

  toggleChat(): void {
    this.isOpen = !this.isOpen;
  }

  // Mostrar ayuda como si el usuario preguntara
  showHelp(): void {
    this.messages.push({
      content: '¿Qué puedes hacer?',
      isUser: true,
      timestamp: new Date()
    });
    this.messages.push({
      content: this.helpMessage,
      isUser: false,
      timestamp: new Date()
    });
    this.scrollToBottom();
  }

  // Reiniciar el chat
  resetChat(): void {
    this.messages = [];
    this.sessionId = 'session_' + Date.now();
    this.messages.push({
      content: '¡Hola, entrenador! 👋✨<br><br>Bienvenido al Centro Pokémon. Soy tu asistente virtual y estoy aquí para ayudarte a explorar el mundo Pokémon.<br><br>¿Qué Pokémon te gustaría conocer hoy?',
      isUser: false,
      timestamp: new Date()
    });
  }

  async sendMessage(): Promise<void> {
    if (!this.inputMessage.trim() || this.isLoading) return;

    const userMessage = this.inputMessage.trim();
    this.inputMessage = '';

    // Añadir mensaje del usuario
    this.messages.push({
      content: userMessage,
      isUser: true,
      timestamp: new Date()
    });

    // Comprobar si es comando de ayuda (local, no necesita API)
    if (userMessage.toLowerCase() === 'ayuda' || userMessage.toLowerCase() === 'help') {
      this.messages.push({
        content: this.helpMessage,
        isUser: false,
        timestamp: new Date()
      });
      this.scrollToBottom();
      return;
    }

    this.isLoading = true;

    try {
      const response = await this.http.post<ChatResponse>(
        `${this.apiUrl}/chat`,
        {
          message: userMessage,
          session_id: this.sessionId
        }
      ).toPromise();

      if (response) {
        this.messages.push({
          content: response.response,
          isUser: false,
          timestamp: new Date()
        });

        // Si hay una acción, emitir el evento para que el componente de lista la procese
        if (response.action && response.action_params) {
          this.filterAction.emit({
            type: response.action as FilterAction['type'],
            params: response.action_params
          });
        }
      }
    } catch (error) {
      console.error('Error al enviar mensaje:', error);
      this.messages.push({
        content: '❌ Lo siento, hubo un error al procesar tu mensaje. ¿Puedes intentarlo de nuevo?',
        isUser: false,
        timestamp: new Date()
      });
    } finally {
      this.isLoading = false;
      this.scrollToBottom();
    }
  }

  private scrollToBottom(): void {
    setTimeout(() => {
      const chatBody = document.querySelector('.chat-body');
      if (chatBody) {
        chatBody.scrollTop = chatBody.scrollHeight;
      }
    }, 100);
  }

  handleKeyPress(event: KeyboardEvent): void {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      this.sendMessage();
    }
  }
}
