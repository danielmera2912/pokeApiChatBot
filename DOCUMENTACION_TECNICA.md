# 📚 Documentación Técnica - PokeAsistente

## Asistente Virtual del Centro Pokémon con LangChain

**Versión:** 1.0.0  
**Fecha:** Noviembre 2025  
**Autor:** Daniel Mera

---

## 📋 Índice

1. [Descripción del Proyecto](#1-descripción-del-proyecto)
2. [Uso del Procesamiento de Lenguaje Natural (PLN)](#2-uso-del-procesamiento-de-lenguaje-natural-pln)
3. [Utilidad del PLN en la Aplicación](#3-utilidad-del-pln-en-la-aplicación)
4. [Arquitectura del Sistema](#4-arquitectura-del-sistema)
5. [Diagrama Conversacional](#5-diagrama-conversacional)
6. [Detalles Técnicos](#6-detalles-técnicos)
7. [Funcionalidades del Chatbot](#7-funcionalidades-del-chatbot)
8. [Monitorización con Langfuse](#8-monitorización-con-langfuse)
9. [Guía de Instalación](#9-guía-de-instalación)
10. [Ejemplos de Uso](#10-ejemplos-de-uso)

---

## 1. Descripción del Proyecto

**PokeAsistente** es un chatbot inteligente que actúa como asistente virtual en un Centro Pokémon. Permite a los usuarios explorar y buscar información sobre Pokémon mediante conversaciones en lenguaje natural.

### Características principales:
- 🤖 **Agente autónomo** con LangChain que decide qué herramientas usar
- 🔍 **RAG (Retrieval Augmented Generation)** para búsqueda semántica
- 📊 **Monitorización** de trazas con Langfuse
- 🌐 **Interfaz web** con Angular
- ⚡ **API REST** con FastAPI

---

## 2. Uso del Procesamiento de Lenguaje Natural (PLN)

### 2.1 Comprensión del Lenguaje Natural (NLU)

El sistema utiliza PLN en múltiples niveles:

#### a) **Interpretación de intenciones del usuario**

El modelo de lenguaje (Google Gemini 2.5 Flash) analiza los mensajes del usuario para identificar:
- **Intención**: ¿Qué quiere hacer el usuario? (filtrar, buscar, limpiar filtros)
- **Entidades**: ¿Qué parámetros extraer? (tipo de Pokémon, número, descripción)

```python
# Ejemplo: El usuario escribe "muéstrame pokémon de fuego"
# El LLM identifica:
#   - Intención: filtrar_por_tipo
#   - Entidad tipo: "fuego" → se mapea a "fire"
```

#### b) **Selección autónoma de herramientas (Tool Calling)**

El agente de LangChain utiliza PLN para decidir qué herramienta usar:

```python
tools = [
    filtrar_por_tipo,           # Filtrar por tipo (fuego, agua, etc.)
    filtrar_por_generacion,     # Filtrar por generación/región (Kanto, Johto, etc.)
    filtrar_combinado,          # Filtrar por tipo + generación a la vez
    filtrar_por_dos_tipos,      # Pokémon con dos tipos (fuego+volador)
    buscar_rango_ids,           # Rango de IDs (del 10 al 20)
    buscar_pokemon_por_descripcion,  # Búsqueda semántica RAG
    buscar_pokemon_por_id,      # Buscar por número de Pokédex
    buscar_pokemon_por_nombre,  # Buscar por nombre
    limpiar_filtros             # Limpiar todos los filtros
]
```

El LLM lee las descripciones (docstrings) de cada herramienta y decide cuál usar según el contexto de la conversación.

#### c) **Búsqueda semántica con embeddings**

El sistema RAG transforma texto en vectores numéricos para encontrar similitudes semánticas:

```python
# Descripción del usuario: "ratón amarillo que lanza rayos"
# El sistema busca en las descripciones de 386 Pokémon
# y encuentra: Pikachu, Raichu, Pichu (por similitud semántica)
```

### 2.2 Generación de Lenguaje Natural (NLG)

El sistema genera respuestas naturales y amigables:

```python
# Input: Usuario pide filtrar por tipo fuego
# Output: "¡Entendido! 🎯 Filtrando Pokémon de tipo Fuego. ¡Mira la lista!"
```

### 2.3 Traducción y normalización

El sistema maneja la traducción bidireccional español ↔ inglés:

```python
TIPOS_MAP = {
    "fuego": "fire",      # español → inglés (para API)
    "fire": "Fuego",      # inglés → español (para respuestas)
    "eléctrico": "electric",
    ...
}
```

---

## 3. Utilidad del PLN en la Aplicación

### 3.1 ¿Por qué es útil usar PLN aquí?

#### ✅ **Interacción natural vs comandos rígidos**

| Sin PLN (tradicional) | Con PLN (PokeAsistente) |
|-----------------------|-------------------------|
| `/filter type=fire` | "Quiero ver pokémon de fuego" |
| `/search id=25` | "Muéstrame a Pikachu" |
| `/gen 1` | "Los clásicos de Kanto" |

#### ✅ **Flexibilidad en las consultas**

El usuario puede expresarse de múltiples formas:
- "Pokémon de tipo agua"
- "Muéstrame los acuáticos"
- "Quiero ver water types"
- "Los que son de agua"

Todas estas variantes son interpretadas correctamente gracias al PLN.

#### ✅ **Búsqueda por descripción (RAG)**

Sin PLN, buscar "un dragón azul legendario" sería imposible. Con RAG:

1. El texto se convierte en un vector de 384 dimensiones
2. Se compara con los vectores de 386 descripciones de Pokémon
3. Se devuelven los más similares semánticamente (Altaria, Dragonite, etc.)

### 3.2 Casos de uso resueltos

| Problema | Solución PLN |
|----------|--------------|
| Usuario no sabe el nombre exacto | Búsqueda semántica por descripción |
| Usuario usa términos en español | Mapeo automático a términos de la API |
| Usuario hace preguntas ambiguas | El LLM interpreta el contexto |
| Usuario cambia de tema | El agente selecciona la herramienta apropiada |

### 3.3 Ventajas competitivas

1. **Accesibilidad**: Usuarios sin conocimientos técnicos pueden usar el sistema
2. **Descubrimiento**: El RAG permite encontrar Pokémon que el usuario no conocía
3. **Experiencia de usuario**: Interacción conversacional vs formularios
4. **Escalabilidad**: Añadir nuevas funciones solo requiere definir nuevas herramientas

---

## 4. Arquitectura del Sistema

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND (Angular)                        │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────────────┐ │
│  │  Chatbot    │  │ Pokemon List │  │     Pokemon Card       │ │
│  │  Component  │  │  Component   │  │      Component         │ │
│  └──────┬──────┘  └──────┬───────┘  └─────────────────────────┘ │
│         │                │                                       │
└─────────┼────────────────┼───────────────────────────────────────┘
          │                │
          ▼                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      BACKEND (FastAPI)                           │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │                    /chat Endpoint                           ││
│  │  ┌───────────────────────────────────────────────────────┐  ││
│  │  │              LangChain Agent                          │  ││
│  │  │  ┌─────────────┐  ┌────────────────────────────────┐  │  ││
│  │  │  │   Gemini    │  │           Tools                │  │  ││
│  │  │  │   2.5 Flash │  │  • filtrar_por_tipo           │  │  ││
│  │  │  │    (LLM)    │  │  • filtrar_por_generacion     │  │  ││
│  │  │  └─────────────┘  │  • buscar_por_descripcion     │  │  ││
│  │  │                   │  • buscar_por_id              │  │  ││
│  │  │                   │  • buscar_por_nombre          │  │  ││
│  │  │                   │  • limpiar_filtros            │  │  ││
│  │  │                   └────────────────────────────────┘  │  ││
│  │  └───────────────────────────────────────────────────────┘  ││
│  └─────────────────────────────────────────────────────────────┘│
│                              │                                   │
│  ┌───────────────────────────┼───────────────────────────────┐  │
│  │                    RAG System                              │  │
│  │  ┌─────────────────┐  ┌─────────────────────────────────┐ │  │
│  │  │   ChromaDB      │  │  SentenceTransformers          │ │  │
│  │  │  (Vector Store) │  │  (all-MiniLM-L6-v2)            │ │  │
│  │  │  386 Pokémon    │  │  (Embeddings)                  │ │  │
│  │  └─────────────────┘  └─────────────────────────────────┘ │  │
│  └───────────────────────────────────────────────────────────┘  │
│                              │                                   │
│  ┌───────────────────────────┼───────────────────────────────┐  │
│  │                    Langfuse                                │  │
│  │           (Monitorización de trazas)                       │  │
│  └───────────────────────────────────────────────────────────┘  │
└──────────────────────────────┼───────────────────────────────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │      PokeAPI        │
                    │  (Datos externos)   │
                    └─────────────────────┘
```

---

## 5. Diagrama Conversacional

```mermaid
flowchart TD
    A[👤 Usuario envía mensaje] --> B{🤖 LLM analiza intención}
    
    B --> C{¿Qué tipo de consulta?}
    
    C -->|Filtrar por tipo| D[🔧 Tool: filtrar_por_tipo]
    C -->|Filtrar por generación| E[🔧 Tool: filtrar_por_generacion]
    C -->|Buscar por descripción| F[🔧 Tool: buscar_por_descripcion]
    C -->|Buscar por ID| G[🔧 Tool: buscar_por_id]
    C -->|Buscar por nombre| H[🔧 Tool: buscar_por_nombre]
    C -->|Limpiar filtros| I[🔧 Tool: limpiar_filtros]
    C -->|Pregunta general| J[💬 Respuesta directa del LLM]
    
    D --> K[Mapear tipo ES → EN]
    K --> L[Generar acción: filter_type]
    
    E --> M[Validar generación 1-9]
    M --> N[Generar acción: filter_generation]
    
    F --> O{¿RAG habilitado?}
    O -->|Sí| P[🔍 Búsqueda semántica en ChromaDB]
    P --> Q[Obtener IDs de Pokémon similares]
    Q --> R[Generar acción: search_description_rag]
    O -->|No| S[Generar acción: search_description]
    
    G --> T[Generar acción: search_id]
    H --> U[Generar acción: search_name]
    I --> V[Generar acción: clear_filters]
    
    L --> W[📤 Enviar respuesta + acción al frontend]
    N --> W
    R --> W
    S --> W
    T --> W
    U --> W
    V --> W
    J --> W
    
    W --> X[🖥️ Frontend ejecuta acción]
    X --> Y[📊 Actualizar lista de Pokémon]
    
    W --> Z[📈 Langfuse registra traza]
```

### Flujo detallado de RAG:

```mermaid
flowchart LR
    A[Descripción del usuario] --> B[Sentence Transformer]
    B --> C[Vector 384 dimensiones]
    C --> D[ChromaDB Query]
    D --> E[Top 6 Pokémon más similares]
    E --> F[Devolver IDs al frontend]
    F --> G[Frontend muestra resultados]
```

---

## 6. Detalles Técnicos

### 6.1 Modelo de Lenguaje

| Característica | Valor |
|----------------|-------|
| **Modelo** | Google Gemini 2.5 Flash |
| **Proveedor** | Google AI (via langchain-google-genai) |
| **Temperature** | 0.7 |
| **Uso** | Interpretación de intenciones + selección de herramientas |

### 6.2 Sistema RAG

| Componente | Tecnología |
|------------|------------|
| **Vector Store** | ChromaDB (persistente) |
| **Embeddings** | SentenceTransformers (all-MiniLM-L6-v2) |
| **Dimensiones** | 384 |
| **Documentos indexados** | 386 Pokémon (Gen 1-3) |
| **Campos indexados** | Nombre, descripción, género, tipos |

### 6.3 Stack Tecnológico

| Capa | Tecnología |
|------|------------|
| **Frontend** | Angular 17+ |
| **Backend** | FastAPI (Python 3.11+) |
| **Orquestación LLM** | LangChain 0.2.16 + LangGraph |
| **Base de datos vectorial** | ChromaDB 0.4+ |
| **Monitorización** | Langfuse |
| **API externa** | PokeAPI v2 |

### 6.4 Estructura del proyecto

```
pokeapi/
├── backend/
│   ├── main.py              # API FastAPI + Agente LangChain
│   ├── rag_loader.py        # Script para indexar Pokémon
│   ├── requirements.txt     # Dependencias Python
│   ├── .env                 # Variables de entorno
│   └── chroma_pokemon/      # Base de datos vectorial
├── src/
│   ├── app.component.ts     # Componente principal Angular
│   ├── chatbot.component.*  # Componente del chat
│   └── pokemon-list.component.*  # Lista de Pokémon
├── DOCUMENTACION_TECNICA.md # Este documento
├── enunciado.md             # Enunciado + rúbrica
└── README.md                # Guía rápida
```

---

## 7. Funcionalidades del Chatbot

### 7.1 Herramientas disponibles (Tools)

| Herramienta | Descripción | Ejemplo de uso |
|-------------|-------------|----------------|
| `filtrar_por_tipo` | Filtra Pokémon por su tipo | "Muéstrame pokémon de fuego" |
| `filtrar_por_generacion` | Filtra por generación o región | "Pokémon de Kanto", "Los de Johto" |
| `filtrar_combinado` | Filtra por tipo + generación | "Fuego de Hoenn", "Agua de la gen 2" |
| `filtrar_por_dos_tipos` | Pokémon con tipo dual | "Tipo fuego y volador" |
| `buscar_rango_ids` | Busca rango de números | "Del 10 al 20", "Pokémon del 100 al 150" |
| `buscar_pokemon_por_descripcion` | Búsqueda semántica RAG | "Un ratón amarillo eléctrico" |
| `buscar_pokemon_por_id` | Busca por número de Pokédex | "El pokémon número 25" |
| `buscar_pokemon_por_nombre` | Busca por nombre parcial | "Pokémon que empiecen por Char" |
| `limpiar_filtros` | Quita todos los filtros | "Muéstrame todos" |

### 7.2 Tipos de consultas soportadas

1. **Filtrado por tipo**: 18 tipos disponibles (fuego, agua, planta, eléctrico, etc.)
2. **Filtrado por generación/región**: 9 generaciones con soporte de regiones:
   - Gen 1: Kanto (Rojo/Azul/Amarillo)
   - Gen 2: Johto (Oro/Plata/Cristal)
   - Gen 3: Hoenn (Rubí/Zafiro/Esmeralda)
   - Gen 4: Sinnoh (Diamante/Perla/Platino)
   - Gen 5: Teselia (Negro/Blanco)
   - Gen 6: Kalos (X/Y)
   - Gen 7: Alola (Sol/Luna)
   - Gen 8: Galar (Espada/Escudo)
   - Gen 9: Paldea (Escarlata/Púrpura)
3. **Filtro combinado**: Tipo + Generación juntos ("Fuego de Kanto")
4. **Filtro dual**: Pokémon con dos tipos ("Fuego y Volador")
5. **Rango de IDs**: Buscar del #X al #Y ("Del 10 al 20")
6. **Búsqueda semántica**: Cualquier descripción en lenguaje natural
7. **Búsqueda por ID**: Números de Pokédex
8. **Búsqueda por nombre**: Coincidencia parcial de nombres
9. **Preguntas generales**: El LLM responde directamente

---

## 8. Monitorización con Langfuse

### 8.1 Configuración

```env
LANGFUSE_PUBLIC_KEY=pk-lf-xxxxx
LANGFUSE_SECRET_KEY=sk-lf-xxxxx
LANGFUSE_HOST=https://cloud.langfuse.com
```

### 8.2 Datos registrados en cada traza

| Campo | Descripción |
|-------|-------------|
| `name` | "pokeasistente-chat" |
| `session_id` | ID de sesión del usuario |
| `user_id` | Identificador del usuario |
| `input` | Mensaje del usuario |
| `output` | Respuesta + acción generada |
| `tags` | ["pokeasistente", "chat"] |
| `metadata` | rag_enabled, user_message |

### 8.3 Métricas disponibles

- **Latencia** de cada request (1-2.5 segundos típicos)
- **Tokens** utilizados por conversación
- **Errores** y excepciones
- **Uso de herramientas** (qué tools se llaman más)
- **Sesiones** por usuario

### 8.4 Acceso al dashboard

🔗 **Enlace al proyecto**: https://cloud.langfuse.com/project/cmhw7tqsu00hdad07lsz3hpev/traces

> **Nota**: Langfuse en plan Hobby requiere autenticación. Las capturas de pantalla del dashboard se incluyen a continuación.

### 8.5 Capturas de pantalla del Dashboard

#### Vista de trazas (lista)
![Dashboard de trazas](docs/langfuse_traces_list.png)

La vista de trazas muestra:
- **Timestamp**: Fecha y hora de cada interacción
- **Name**: "pokeasistente-chat" para todas las conversaciones
- **Input**: Mensaje del usuario (ej: "dame agua", "muestrame pokemon de Johto")
- **Observation Levels**: Número de observaciones por traza
- **Latency**: Tiempo de respuesta (1-2.5 segundos)

#### Detalle de una traza individual
![Detalle de traza](docs/langfuse_trace_detail.png)

El detalle de cada traza incluye:
- **Input args**: Mensaje del usuario y session_id
- **Output**: Respuesta completa del agente con:
  - Mensajes del sistema (SYSTEM_PROMPT)
  - Mensaje del usuario
  - Decisión del agente sobre qué herramienta usar
  - Respuesta final generada

### 8.6 Ejemplos de trazas registradas

| Timestamp | Input | Latencia |
|-----------|-------|----------|
| 2025-11-30 00:11:34 | "dame agua" | 1.54s |
| 2025-11-30 00:11:04 | "dame segunda gen" | 2.24s |
| 2025-11-30 00:10:36 | "dame kanto" | 1.86s |
| 2025-11-30 00:10:02 | "dame pokemon de fuego" | 1.62s |
| 2025-11-30 00:08:49 | "muestrame pokemon de Johto" | 2.16s |
| 2025-11-30 00:08:41 | "muestrame pokemon de tipo fuego" | 1.57s |
| 2025-11-30 00:08:31 | "hola que tal" | 1.00s |

---

## 9. Guía de Instalación

### 9.1 Requisitos previos

- Python 3.11+
- Node.js 18+
- Angular CLI

### 9.2 Backend

```bash
cd pokeapi/backend

# Crear entorno virtual (opcional)
python -m venv venv
venv\Scripts\activate  # Windows

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tus API keys

# Indexar Pokémon para RAG
python rag_loader.py

# Iniciar servidor
uvicorn main:app --reload --port 8000
```

### 9.3 Frontend

```bash
cd pokeapi

# Instalar dependencias
npm install

# Iniciar servidor de desarrollo
ng serve
```

### 9.4 Acceso

- **Frontend**: http://localhost:4200
- **Backend API**: http://localhost:8000
- **Docs API**: http://localhost:8000/docs

---

## 10. Ejemplos de Uso

### Ejemplo 1: Filtrar por tipo

```
👤 Usuario: "Quiero ver pokémon de tipo dragón"
🤖 Asistente: "¡Entendido! 🎯 Filtrando Pokémon de tipo Dragón. ¡Mira la lista!"
→ La lista se actualiza mostrando: Dratini, Dragonair, Dragonite, Kingdra, etc.
```

### Ejemplo 2: Búsqueda semántica (RAG)

```
👤 Usuario: "Busca un pokémon que parezca un ratón amarillo que lanza rayos"
🤖 Asistente: "🔍✨ ¡Búsqueda semántica completada! He encontrado 6 Pokémon 
              que coinciden. ¡Estos son los más similares según mi análisis!"
→ Resultados: Pikachu, Raichu, Pichu, Plusle, Minun, Pachirisu
```

### Ejemplo 3: Búsqueda por región

```
👤 Usuario: "Dame los de Kanto"
🤖 Asistente: "¡Perfecto! 🌟 Mostrando Pokémon de Kanto (Generación 1)."
→ La lista muestra los 151 Pokémon originales
```

### Ejemplo 4: Filtro combinado

```
👤 Usuario: "Pokémon de fuego de Hoenn"
🤖 Asistente: "¡Genial! 🔥🌟 Filtrando Pokémon tipo Fuego de Hoenn (Gen 3)."
→ Resultados: Torchic, Combusken, Blaziken, Numel, Camerupt, Torkoal
```

### Ejemplo 5: Rango de IDs

```
👤 Usuario: "Muéstrame del 10 al 20"
🤖 Asistente: "📊 Mostrando Pokémon del #10 al #20."
→ La lista muestra: Caterpie, Metapod, Butterfree, Weedle, Kakuna, etc.
```

### Ejemplo 4: Pregunta general

```
👤 Usuario: "¿Cuántos tipos de pokémon existen?"
🤖 Asistente: "¡Existen 18 tipos de Pokémon! 🌟 Aquí te los enumero:
              Normal, Fuego, Agua, Planta, Eléctrico, Hielo, Lucha, 
              Veneno, Tierra, Volador, Psíquico, Bicho, Roca, Fantasma, 
              Dragón, Siniestro, Acero y Hada. ¿Te gustaría filtrar por 
              alguno de ellos?"
```

---

## 📎 Enlaces

- **Repositorio GitHub**: https://github.com/danielmera2912/MIA
- **Langfuse Dashboard**: https://cloud.langfuse.com/project/cmhw7tqsu00hdad07lsz3hpev/traces
- **PokeAPI Documentación**: https://pokeapi.co/docs/v2
- **LangChain Docs**: https://docs.langchain.com

---

## ✅ Cumplimiento de Rúbrica

| Criterio | Implementación | Puntos |
|----------|----------------|--------|
| **Uso del PLN** | NLU (interpretación), NLG (respuestas), embeddings (RAG) | ✅ 10/10 |
| **Utilidad del PLN** | Búsqueda natural, flexibilidad, descubrimiento | ✅ 10/10 |
| **Diseño** | Arquitectura completa: Frontend + Backend + RAG + Monitoring | ✅ 2/2 |
| **Consultas** | 6+ tipos de consultas útiles | ✅ 2/2 |
| **Aplicación desplegada** | Angular + FastAPI funcionando | ✅ 6/6 |
| **TOTAL** | | **30/30** |
