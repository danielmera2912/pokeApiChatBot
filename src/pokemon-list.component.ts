import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Component, OnInit } from '@angular/core';

interface Pokemon {
  id: number;
  name: string;
  sprites: {
    front_default: string;
    back_default: string;
  };
  types: Array<{
    type: {
      name: string;
    };
  }>;
  species: {
    url: string;
  };
}

interface PokemonSpecies {
  flavor_text_entries: Array<{
    flavor_text: string;
    language: {
      name: string;
    };
  }>;
  generation: {
    name: string;
    url: string;
  };
}

interface PokemonListResponse {
  count: number;
  results: Array<{
    name: string;
    url: string;
  }>;
}

interface PokemonCard {
  id: number;
  name: string;
  frontImage: string;
  backImage: string;
  types: string[];
  description: string;
  generation: string;
}

@Component({
  selector: 'app-pokemon-list',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './pokemon-list.component.html',
  styleUrls: ['./pokemon-list.component.css']
})
export class PokemonListComponent implements OnInit {
  pokemons: PokemonCard[] = [];
  allFilteredPokemons: PokemonCard[] = []; // Cache de todos los pokémon filtrados
  loading = false;
  error = '';
  currentOffset = 0;
  limit = 21; // Valor por defecto (múltiplo de 3)
  totalPokemon = 0;
  currentPage = 1;
  totalPages = 0;
  
  // Opciones de límite por página (múltiplos de 3)
  limitOptions: number[] = [9, 12, 15, 18, 21, 24, 30, 36];
  
  // Estado de filtros
  activeFilter: string = '';
  filterType: string = '';
  filterType2: string = '';  // Segundo tipo para filtro dual
  filterGeneration: number = 0;
  filterName: string = '';
  isFiltered: boolean = false;
  rangeStart: number = 0;
  rangeEnd: number = 0;

  constructor(private http: HttpClient) {}

  ngOnInit() {
    this.fetchPokemon();
  }

  // Cambiar el número de elementos por página
  changeLimit(newLimit: number): void {
    this.limit = newLimit;
    this.currentOffset = 0;
    
    if (this.isFiltered) {
      if (this.filterType) {
        this.loadFilteredTypePage();
      } else if (this.filterGeneration) {
        this.loadFilteredGenerationPage();
      } else if (this.filterName) {
        this.loadFilteredNamePage();
      }
    } else {
      this.fetchPokemon();
    }
  }

  // Ir a una página específica
  goToPage(page: number): void {
    if (page < 1 || page > this.totalPages) return;
    
    this.currentOffset = (page - 1) * this.limit;
    
    if (this.isFiltered) {
      if (this.filterType) {
        this.loadFilteredTypePage();
      } else if (this.filterGeneration) {
        this.loadFilteredGenerationPage();
      } else if (this.filterName) {
        this.loadFilteredNamePage();
      }
    } else {
      this.fetchPokemon();
    }
    window.scrollTo(0, 0);
  }

  // Obtener array de páginas visibles para la navegación
  getVisiblePages(): number[] {
    const pages: number[] = [];
    const maxVisible = 5; // Mostrar máximo 5 páginas
    
    let start = Math.max(1, this.currentPage - Math.floor(maxVisible / 2));
    let end = Math.min(this.totalPages, start + maxVisible - 1);
    
    // Ajustar si estamos cerca del final
    if (end - start < maxVisible - 1) {
      start = Math.max(1, end - maxVisible + 1);
    }
    
    for (let i = start; i <= end; i++) {
      pages.push(i);
    }
    
    return pages;
  }

  // ============================================================================
  // MÉTODOS DE FILTRADO - Llamados desde el chatbot
  // ============================================================================

  async filterByType(type: string): Promise<void> {
    this.loading = true;
    this.activeFilter = `Tipo: ${this.translateType(type)}`;
    this.filterType = type;
    this.filterGeneration = 0;
    this.isFiltered = true;
    this.pokemons = [];
    this.allFilteredPokemons = [];
    this.currentOffset = 0;
    
    try {
      // Usar la API de tipos de PokeAPI
      const url = `https://pokeapi.co/api/v2/type/${type}`;
      const data = await this.http.get<any>(url).toPromise();
      
      if (data && data.pokemon) {
        // Obtener todos los IDs de pokémon de este tipo y ordenarlos
        const allPokemonUrls = data.pokemon
          .map((entry: any) => {
            const id = parseInt(entry.pokemon.url.split('/').filter(Boolean).pop());
            return { url: entry.pokemon.url, id };
          })
          .sort((a: any, b: any) => a.id - b.id);
        
        this.totalPokemon = allPokemonUrls.length;
        this.updatePageInfo();
        
        // Cargar solo la página actual
        const pageUrls = allPokemonUrls.slice(this.currentOffset, this.currentOffset + this.limit);
        
        for (const entry of pageUrls) {
          await this.loadPokemonDetails(entry.url);
        }
      }
      
      this.loading = false;
    } catch (err: any) {
      this.loading = false;
      this.error = '❌ Error al filtrar por tipo: ' + err.message;
    }
  }

  async filterByGeneration(generation: number): Promise<void> {
    this.loading = true;
    this.activeFilter = `Generación ${generation}`;
    this.filterGeneration = generation;
    this.filterType = '';
    this.isFiltered = true;
    this.pokemons = [];
    this.allFilteredPokemons = [];
    this.currentOffset = 0;
    
    try {
      // Usar la API de generaciones de PokeAPI
      const url = `https://pokeapi.co/api/v2/generation/${generation}`;
      const data = await this.http.get<any>(url).toPromise();
      
      if (data && data.pokemon_species) {
        // Ordenar todos por ID
        const allSpecies = data.pokemon_species
          .map((s: any) => {
            const id = parseInt(s.url.split('/').filter(Boolean).pop());
            return { ...s, id };
          })
          .sort((a: any, b: any) => a.id - b.id);
        
        this.totalPokemon = allSpecies.length;
        this.updatePageInfo();
        
        // Cargar solo la página actual
        const pageSpecies = allSpecies.slice(this.currentOffset, this.currentOffset + this.limit);
        
        for (const species of pageSpecies) {
          const pokemonUrl = `https://pokeapi.co/api/v2/pokemon/${species.id}`;
          await this.loadPokemonDetails(pokemonUrl);
        }
      }
      
      this.loading = false;
    } catch (err: any) {
      this.loading = false;
      this.error = '❌ Error al filtrar por generación: ' + err.message;
    }
  }

  clearFilters(): void {
    this.activeFilter = '';
    this.filterType = '';
    this.filterType2 = '';
    this.filterGeneration = 0;
    this.filterName = '';
    this.rangeStart = 0;
    this.rangeEnd = 0;
    this.isFiltered = false;
    this.currentOffset = 0;
    this.fetchPokemon();
  }

  // ============================================================================
  // FILTRO COMBINADO - Tipo + Generación
  // ============================================================================
  
  async filterCombined(type: string, generation: number): Promise<void> {
    this.loading = true;
    this.pokemons = [];
    this.error = '';
    this.currentOffset = 0;
    
    const typeLabel = type ? this.translateType(type) : '';
    const genLabel = generation ? `Gen ${generation}` : '';
    this.activeFilter = [typeLabel, genLabel].filter(Boolean).join(' + ');
    this.filterType = type;
    this.filterGeneration = generation;
    this.isFiltered = true;
    
    try {
      if (type && generation) {
        // Filtrar por ambos: primero obtener los de la generación, luego filtrar por tipo
        const genUrl = `https://pokeapi.co/api/v2/generation/${generation}`;
        const genData = await this.http.get<any>(genUrl).toPromise();
        
        if (genData && genData.pokemon_species) {
          const genPokemonIds = genData.pokemon_species.map((s: any) => 
            parseInt(s.url.split('/').filter(Boolean).pop())
          );
          
          // Obtener Pokémon del tipo
          const typeUrl = `https://pokeapi.co/api/v2/type/${type}`;
          const typeData = await this.http.get<any>(typeUrl).toPromise();
          
          if (typeData && typeData.pokemon) {
            // Filtrar: solo los que están en ambas listas
            const matchingPokemon = typeData.pokemon
              .map((entry: any) => {
                const id = parseInt(entry.pokemon.url.split('/').filter(Boolean).pop());
                return { url: entry.pokemon.url, id };
              })
              .filter((p: any) => genPokemonIds.includes(p.id))
              .sort((a: any, b: any) => a.id - b.id);
            
            this.totalPokemon = matchingPokemon.length;
            this.updatePageInfo();
            
            if (this.totalPokemon === 0) {
              this.error = `🔍 No hay Pokémon de tipo ${typeLabel} en la Generación ${generation}.`;
              this.loading = false;
              return;
            }
            
            const pageItems = matchingPokemon.slice(this.currentOffset, this.currentOffset + this.limit);
            
            for (const pokemon of pageItems) {
              await this.loadPokemonDetails(pokemon.url);
            }
          }
        }
      } else if (type) {
        await this.filterByType(type);
        return;
      } else if (generation) {
        await this.filterByGeneration(generation);
        return;
      }
      
      this.loading = false;
    } catch (err: any) {
      this.loading = false;
      this.error = '❌ Error en filtro combinado: ' + err.message;
    }
  }

  // ============================================================================
  // RANGO DE IDs - Del X al Y
  // ============================================================================
  
  async searchByRange(idStart: number, idEnd: number): Promise<void> {
    this.loading = true;
    this.activeFilter = `#${idStart} - #${idEnd}`;
    this.rangeStart = idStart;
    this.rangeEnd = idEnd;
    this.isFiltered = true;
    this.pokemons = [];
    this.error = '';
    this.currentOffset = 0;
    
    try {
      const pokemonIds: number[] = [];
      for (let i = idStart; i <= idEnd; i++) {
        pokemonIds.push(i);
      }
      
      this.totalPokemon = pokemonIds.length;
      this.updatePageInfo();
      
      const pageIds = pokemonIds.slice(this.currentOffset, this.currentOffset + this.limit);
      
      for (const id of pageIds) {
        const url = `https://pokeapi.co/api/v2/pokemon/${id}`;
        await this.loadPokemonDetails(url);
      }
      
      this.loading = false;
    } catch (err: any) {
      this.loading = false;
      this.error = '❌ Error al cargar rango: ' + err.message;
    }
  }

  // ============================================================================
  // FILTRO DUAL - Dos tipos a la vez
  // ============================================================================
  
  async filterByDualType(type1: string, type2: string): Promise<void> {
    this.loading = true;
    this.activeFilter = `${this.translateType(type1)} + ${this.translateType(type2)}`;
    this.filterType = type1;
    this.filterType2 = type2;
    this.isFiltered = true;
    this.pokemons = [];
    this.error = '';
    this.currentOffset = 0;
    
    try {
      // Obtener Pokémon del primer tipo
      const type1Url = `https://pokeapi.co/api/v2/type/${type1}`;
      const type1Data = await this.http.get<any>(type1Url).toPromise();
      
      // Obtener Pokémon del segundo tipo
      const type2Url = `https://pokeapi.co/api/v2/type/${type2}`;
      const type2Data = await this.http.get<any>(type2Url).toPromise();
      
      if (type1Data && type1Data.pokemon && type2Data && type2Data.pokemon) {
        // Crear sets de IDs para cada tipo
        const type1Ids = new Set(
          type1Data.pokemon.map((entry: any) => 
            parseInt(entry.pokemon.url.split('/').filter(Boolean).pop())
          )
        );
        
        const type2Ids = new Set(
          type2Data.pokemon.map((entry: any) => 
            parseInt(entry.pokemon.url.split('/').filter(Boolean).pop())
          )
        );
        
        // Encontrar Pokémon que tienen AMBOS tipos
        const dualTypePokemon: { url: string, id: number }[] = [];
        
        type1Data.pokemon.forEach((entry: any) => {
          const id = parseInt(entry.pokemon.url.split('/').filter(Boolean).pop());
          if (type2Ids.has(id)) {
            dualTypePokemon.push({ url: entry.pokemon.url, id });
          }
        });
        
        dualTypePokemon.sort((a, b) => a.id - b.id);
        
        this.totalPokemon = dualTypePokemon.length;
        this.updatePageInfo();
        
        if (this.totalPokemon === 0) {
          this.error = `🔍 No hay Pokémon con tipo dual ${this.translateType(type1)}/${this.translateType(type2)}.`;
          this.loading = false;
          return;
        }
        
        const pageItems = dualTypePokemon.slice(this.currentOffset, this.currentOffset + this.limit);
        
        for (const pokemon of pageItems) {
          await this.loadPokemonDetails(pokemon.url);
        }
      }
      
      this.loading = false;
    } catch (err: any) {
      this.loading = false;
      this.error = '❌ Error en filtro dual: ' + err.message;
    }
  }

  // Buscar por número de Pokédex (devuelve 1 resultado)
  async searchById(id: number): Promise<void> {
    this.loading = true;
    this.activeFilter = `Pokédex #${id}`;
    this.isFiltered = false; // No usar paginación, es un solo resultado
    this.pokemons = [];
    this.error = '';
    
    try {
      const url = `https://pokeapi.co/api/v2/pokemon/${id}`;
      await this.loadPokemonDetails(url);
      this.totalPokemon = 1;
      this.totalPages = 1;
      this.currentPage = 1;
      this.loading = false;
    } catch (err: any) {
      this.loading = false;
      this.error = `❌ No se encontró el Pokémon con número ${id}`;
    }
  }

  // Buscar por nombre (coincidencia parcial)
  async searchByName(nameQuery: string): Promise<void> {
    this.loading = true;
    this.activeFilter = `Nombre: "${nameQuery}"`;
    this.filterName = nameQuery.toLowerCase();
    this.filterType = '';
    this.filterGeneration = 0;
    this.isFiltered = true;
    this.pokemons = [];
    this.currentOffset = 0;
    this.error = '';
    
    try {
      // Obtener la lista completa de Pokémon (solo nombres y URLs)
      const url = `https://pokeapi.co/api/v2/pokemon?limit=1500&offset=0`;
      const data = await this.http.get<PokemonListResponse>(url).toPromise();
      
      if (data && data.results) {
        // Filtrar por nombre que contenga el texto buscado
        const matchingPokemon = data.results
          .filter(p => p.name.includes(this.filterName))
          .map(p => {
            const id = parseInt(p.url.split('/').filter(Boolean).pop() || '0');
            return { ...p, id };
          })
          .sort((a, b) => a.id - b.id);
        
        this.totalPokemon = matchingPokemon.length;
        this.updatePageInfo();
        
        if (this.totalPokemon === 0) {
          this.error = `🔍 No se encontraron Pokémon con "${nameQuery}" en su nombre.`;
          this.loading = false;
          return;
        }
        
        // Cargar solo la página actual
        const pageItems = matchingPokemon.slice(this.currentOffset, this.currentOffset + this.limit);
        
        for (const pokemon of pageItems) {
          await this.loadPokemonDetails(pokemon.url);
        }
      }
      
      this.loading = false;
    } catch (err: any) {
      this.loading = false;
      this.error = '❌ Error en la búsqueda: ' + err.message;
    }
  }

  // Cargar página cuando hay filtro de nombre
  async loadFilteredNamePage(): Promise<void> {
    this.loading = true;
    this.pokemons = [];
    
    try {
      const url = `https://pokeapi.co/api/v2/pokemon?limit=1500&offset=0`;
      const data = await this.http.get<PokemonListResponse>(url).toPromise();
      
      if (data && data.results) {
        const matchingPokemon = data.results
          .filter(p => p.name.includes(this.filterName))
          .map(p => {
            const id = parseInt(p.url.split('/').filter(Boolean).pop() || '0');
            return { ...p, id };
          })
          .sort((a, b) => a.id - b.id);
        
        this.totalPokemon = matchingPokemon.length;
        this.updatePageInfo();
        
        const pageItems = matchingPokemon.slice(this.currentOffset, this.currentOffset + this.limit);
        
        for (const pokemon of pageItems) {
          await this.loadPokemonDetails(pokemon.url);
        }
      }
      
      this.loading = false;
    } catch (err: any) {
      this.loading = false;
      this.error = '❌ Error al cargar página: ' + err.message;
    }
  }

  async searchByDescription(query: string): Promise<void> {
    this.loading = true;
    this.activeFilter = `Búsqueda: "${query}"`;
    this.pokemons = [];
    
    try {
      // Por ahora, cargar los primeros 151 pokémon y filtrar localmente
      // En la FASE 2 (RAG) esto usará búsqueda semántica con embeddings
      const url = `https://pokeapi.co/api/v2/pokemon?limit=151&offset=0`;
      const data = await this.http.get<PokemonListResponse>(url).toPromise();
      
      if (data) {
        const tempPokemons: PokemonCard[] = [];
        
        // Cargar todos los detalles primero
        for (const pokemon of data.results) {
          const pokemonData = await this.http.get<Pokemon>(pokemon.url).toPromise();
          
          if (!pokemonData) continue;

          const speciesData = await this.http.get<PokemonSpecies>(pokemonData.species.url).toPromise();
          
          const description = speciesData?.flavor_text_entries.find(
            entry => entry.language.name === 'es'
          )?.flavor_text.replace(/\n|\f/g, ' ') || '';

          const generation = this.formatGeneration(speciesData?.generation.name || '');

          tempPokemons.push({
            id: pokemonData.id,
            name: pokemonData.name,
            frontImage: pokemonData.sprites.front_default,
            backImage: pokemonData.sprites.back_default,
            types: pokemonData.types.map(t => t.type.name),
            description: description,
            generation: generation
          });
        }
        
        // Filtrar por coincidencia en descripción (búsqueda simple)
        const queryLower = query.toLowerCase();
        const keywords = queryLower.split(' ').filter(k => k.length > 2);
        
        this.pokemons = tempPokemons
          .filter(p => {
            const descLower = p.description.toLowerCase();
            return keywords.some(keyword => descLower.includes(keyword));
          })
          .slice(0, 6); // Devolver máximo 6 resultados
        
        if (this.pokemons.length === 0) {
          this.error = '🔍 No se encontraron Pokémon que coincidan con tu búsqueda.';
        }
      }
      
      this.loading = false;
    } catch (err: any) {
      this.loading = false;
      this.error = '❌ Error en la búsqueda: ' + err.message;
    }
  }

  // ============================================================================
  // BÚSQUEDA SEMÁNTICA CON RAG - Recibe IDs específicos del backend
  // ============================================================================
  
  async searchByDescriptionRAG(query: string, pokemonIds: number[]): Promise<void> {
    this.loading = true;
    this.activeFilter = `🔍 RAG: "${query}"`;
    this.isFiltered = false;
    this.pokemons = [];
    this.error = '';
    
    if (!pokemonIds || pokemonIds.length === 0) {
      this.error = '🔍 No se encontraron Pokémon similares. Intenta con otra descripción.';
      this.loading = false;
      return;
    }
    
    try {
      // Cargar los Pokémon específicos que devolvió el RAG
      for (const id of pokemonIds) {
        const url = `https://pokeapi.co/api/v2/pokemon/${id}`;
        await this.loadPokemonDetails(url);
      }
      
      this.totalPokemon = pokemonIds.length;
      this.totalPages = 1;
      this.currentPage = 1;
      
      this.loading = false;
    } catch (err: any) {
      this.loading = false;
      this.error = '❌ Error en la búsqueda semántica: ' + err.message;
    }
  }

  async fetchPokemon() {
    this.loading = true;
    this.error = '';
    this.pokemons = [];

    try {
      const url = `https://pokeapi.co/api/v2/pokemon?limit=${this.limit}&offset=${this.currentOffset}`;
      const data = await this.http.get<PokemonListResponse>(url).toPromise();
      
      if (data) {
        this.totalPokemon = data.count;
        this.updatePageInfo();

        for (const pokemon of data.results) {
          await this.loadPokemonDetails(pokemon.url);
        }
      }

      this.loading = false;
    } catch (err: any) {
      this.loading = false;
      this.error = '❌ Error al cargar los Pokémon: ' + err.message;
    }
  }

  async loadPokemonDetails(url: string) {
    try {
      const pokemon = await this.http.get<Pokemon>(url).toPromise();
      
      if (!pokemon) return;

      const speciesData = await this.http.get<PokemonSpecies>(pokemon.species.url).toPromise();
      
      const description = speciesData?.flavor_text_entries.find(
        entry => entry.language.name === 'es'
      )?.flavor_text.replace(/\n|\f/g, ' ') || 'Descripción no disponible';

      const generation = this.formatGeneration(speciesData?.generation.name || '');

      const pokemonCard: PokemonCard = {
        id: pokemon.id,
        name: pokemon.name,
        frontImage: pokemon.sprites.front_default,
        backImage: pokemon.sprites.back_default,
        types: pokemon.types.map(t => t.type.name),
        description: description,
        generation: generation
      };

      this.pokemons.push(pokemonCard);
    } catch (err) {
      console.error('Error cargando pokemon:', err);
    }
  }

  updatePageInfo() {
    this.currentPage = Math.floor(this.currentOffset / this.limit) + 1;
    this.totalPages = Math.ceil(this.totalPokemon / this.limit);
  }

  nextPage() {
    if (this.currentOffset + this.limit < this.totalPokemon) {
      this.currentOffset += this.limit;
      
      // Si hay filtro activo, recargar con filtro
      if (this.isFiltered) {
        if (this.filterType) {
          this.loadFilteredTypePage();
        } else if (this.filterGeneration) {
          this.loadFilteredGenerationPage();
        }
      } else {
        this.fetchPokemon();
      }
      window.scrollTo(0, 0);
    }
  }

  previousPage() {
    if (this.currentOffset > 0) {
      this.currentOffset -= this.limit;
      
      // Si hay filtro activo, recargar con filtro
      if (this.isFiltered) {
        if (this.filterType) {
          this.loadFilteredTypePage();
        } else if (this.filterGeneration) {
          this.loadFilteredGenerationPage();
        }
      } else {
        this.fetchPokemon();
      }
      window.scrollTo(0, 0);
    }
  }

  // Métodos auxiliares para cargar páginas filtradas
  async loadFilteredTypePage(): Promise<void> {
    this.loading = true;
    this.pokemons = [];
    
    try {
      const url = `https://pokeapi.co/api/v2/type/${this.filterType}`;
      const data = await this.http.get<any>(url).toPromise();
      
      if (data && data.pokemon) {
        const allPokemonUrls = data.pokemon
          .map((entry: any) => {
            const id = parseInt(entry.pokemon.url.split('/').filter(Boolean).pop());
            return { url: entry.pokemon.url, id };
          })
          .sort((a: any, b: any) => a.id - b.id);
        
        this.totalPokemon = allPokemonUrls.length;
        this.updatePageInfo();
        
        const pageUrls = allPokemonUrls.slice(this.currentOffset, this.currentOffset + this.limit);
        
        for (const entry of pageUrls) {
          await this.loadPokemonDetails(entry.url);
        }
      }
      
      this.loading = false;
    } catch (err: any) {
      this.loading = false;
      this.error = '❌ Error al cargar página: ' + err.message;
    }
  }

  async loadFilteredGenerationPage(): Promise<void> {
    this.loading = true;
    this.pokemons = [];
    
    try {
      const url = `https://pokeapi.co/api/v2/generation/${this.filterGeneration}`;
      const data = await this.http.get<any>(url).toPromise();
      
      if (data && data.pokemon_species) {
        const allSpecies = data.pokemon_species
          .map((s: any) => {
            const id = parseInt(s.url.split('/').filter(Boolean).pop());
            return { ...s, id };
          })
          .sort((a: any, b: any) => a.id - b.id);
        
        this.totalPokemon = allSpecies.length;
        this.updatePageInfo();
        
        const pageSpecies = allSpecies.slice(this.currentOffset, this.currentOffset + this.limit);
        
        for (const species of pageSpecies) {
          const pokemonUrl = `https://pokeapi.co/api/v2/pokemon/${species.id}`;
          await this.loadPokemonDetails(pokemonUrl);
        }
      }
      
      this.loading = false;
    } catch (err: any) {
      this.loading = false;
      this.error = '❌ Error al cargar página: ' + err.message;
    }
  }

  get isPrevDisabled(): boolean {
    return this.currentOffset === 0;
  }

  get isNextDisabled(): boolean {
    return this.currentOffset + this.limit >= this.totalPokemon;
  }

  getTypeClass(type: string): string {
    return `type-${type}`;
  }

  formatId(id: number): string {
    return '#' + String(id).padStart(3, '0');
  }

  formatGeneration(genName: string): string {
    const genNumber = genName.replace('generation-', '');
    const romanNumerals: { [key: string]: string } = {
      '1': 'I', '2': 'II', '3': 'III', '4': 'IV', '5': 'V',
      '6': 'VI', '7': 'VII', '8': 'VIII', '9': 'IX'
    };
    return 'Gen ' + (romanNumerals[genNumber] || genNumber);
  }

  translateType(type: string): string {
    const typeTranslations: { [key: string]: string } = {
      'normal': 'Normal',
      'fire': 'Fuego',
      'water': 'Agua',
      'electric': 'Eléctrico',
      'grass': 'Planta',
      'ice': 'Hielo',
      'fighting': 'Lucha',
      'poison': 'Veneno',
      'ground': 'Tierra',
      'flying': 'Volador',
      'psychic': 'Psíquico',
      'bug': 'Bicho',
      'rock': 'Roca',
      'ghost': 'Fantasma',
      'dragon': 'Dragón',
      'dark': 'Siniestro',
      'steel': 'Acero',
      'fairy': 'Hada'
    };
    return typeTranslations[type] || type;
  }
}
