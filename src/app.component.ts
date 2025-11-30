import { Component, ViewChild } from '@angular/core';
import { ChatbotComponent, FilterAction } from './chatbot.component';
import { PokemonListComponent } from './pokemon-list.component';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [PokemonListComponent, ChatbotComponent],
  template: `
    <div class="app-container">
      <app-pokemon-list #pokemonList></app-pokemon-list>
      <app-chatbot (filterAction)="onFilterAction($event)"></app-chatbot>
    </div>
  `,
  styles: [`
    .app-container {
      min-height: 100vh;
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
  `]
})
export class AppComponent {
  title = 'pokeapi';
  
  @ViewChild('pokemonList') pokemonList!: PokemonListComponent;

  onFilterAction(action: FilterAction): void {
    if (!this.pokemonList) return;
    
    switch (action.type) {
      case 'filter_type':
        if (action.params.type) {
          this.pokemonList.filterByType(action.params.type);
        }
        break;
      case 'filter_generation':
        if (action.params.generation) {
          this.pokemonList.filterByGeneration(action.params.generation);
        }
        break;
      case 'clear_filters':
        this.pokemonList.clearFilters();
        break;
      case 'search_description':
        if (action.params.query) {
          this.pokemonList.searchByDescription(action.params.query);
        }
        break;
      case 'search_description_rag':
        // Búsqueda semántica con RAG - recibe IDs específicos del backend
        if (action.params.query && action.params.pokemon_ids) {
          this.pokemonList.searchByDescriptionRAG(action.params.query, action.params.pokemon_ids);
        }
        break;
      case 'search_id':
        if (action.params.id) {
          this.pokemonList.searchById(action.params.id);
        }
        break;
      case 'search_name':
        if (action.params.name) {
          this.pokemonList.searchByName(action.params.name);
        }
        break;
      // ============================================================================
      // NUEVAS ACCIONES: Filtro combinado, rango de IDs y dual tipo
      // ============================================================================
      case 'filter_combined':
        // Filtro combinado: tipo + generación
        if (action.params.type || action.params.generation) {
          this.pokemonList.filterCombined(
            action.params.type || '', 
            action.params.generation || 0
          );
        }
        break;
      case 'range_ids':
        // Rango de IDs: del X al Y
        if (action.params.id_start && action.params.id_end) {
          this.pokemonList.searchByRange(action.params.id_start, action.params.id_end);
        }
        break;
      case 'dual_type':
        // Filtro dual: dos tipos a la vez
        if (action.params.type1 && action.params.type2) {
          this.pokemonList.filterByDualType(action.params.type1, action.params.type2);
        }
        break;
    }
  }
}
