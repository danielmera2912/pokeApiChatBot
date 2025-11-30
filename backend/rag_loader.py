"""
Script para cargar las descripciones de Pokémon desde PokeAPI y crear el índice RAG con ChromaDB.
Este script se ejecuta una vez para preparar la base de datos vectorial.
"""
import asyncio
import json
import os
from typing import Optional

# ChromaDB para base de datos vectorial
import chromadb
import httpx
from chromadb.utils import embedding_functions

# Configuración
POKEAPI_BASE = "https://pokeapi.co/api/v2"
CHROMA_PATH = "./chroma_pokemon"
CACHE_FILE = "./pokemon_cache.json"
MAX_POKEMON = 386  # Hasta generación 3 para empezar (puedes aumentar)


class PokemonRAGLoader:
    """Carga datos de Pokémon desde PokeAPI y crea un índice RAG."""
    
    def __init__(self):
        # Inicializar ChromaDB con embeddings de SentenceTransformer
        self.client = chromadb.PersistentClient(path=CHROMA_PATH)
        self.embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"  # Modelo ligero y efectivo
        )
        
        # Crear o recuperar la colección
        try:
            self.collection = self.client.get_collection(
                name="pokemon_descriptions",
                embedding_function=self.embedding_fn
            )
            print(f"✅ Colección existente encontrada con {self.collection.count()} Pokémon")
        except:
            self.collection = self.client.create_collection(
                name="pokemon_descriptions",
                embedding_function=self.embedding_fn
            )
            print("📦 Nueva colección creada")
    
    async def fetch_pokemon_species(self, pokemon_id: int, client: httpx.AsyncClient) -> Optional[dict]:
        """Obtiene la información de especie de un Pokémon (incluye descripciones)."""
        try:
            # Primero obtenemos datos básicos del Pokémon
            poke_resp = await client.get(f"{POKEAPI_BASE}/pokemon/{pokemon_id}")
            if poke_resp.status_code != 200:
                return None
            poke_data = poke_resp.json()
            
            # Luego obtenemos la información de especie (tiene las descripciones)
            species_resp = await client.get(f"{POKEAPI_BASE}/pokemon-species/{pokemon_id}")
            if species_resp.status_code != 200:
                return None
            species_data = species_resp.json()
            
            # Extraer descripción en español (o inglés como fallback)
            description = ""
            for entry in species_data.get("flavor_text_entries", []):
                if entry["language"]["name"] == "es":
                    description = entry["flavor_text"].replace("\n", " ").replace("\f", " ")
                    break
            
            if not description:
                for entry in species_data.get("flavor_text_entries", []):
                    if entry["language"]["name"] == "en":
                        description = entry["flavor_text"].replace("\n", " ").replace("\f", " ")
                        break
            
            # Extraer tipos
            types = [t["type"]["name"] for t in poke_data.get("types", [])]
            
            # Extraer género (categoría)
            genus = ""
            for g in species_data.get("genera", []):
                if g["language"]["name"] == "es":
                    genus = g["genus"]
                    break
                elif g["language"]["name"] == "en" and not genus:
                    genus = g["genus"]
            
            # Determinar generación
            gen_url = species_data.get("generation", {}).get("url", "")
            generation = int(gen_url.split("/")[-2]) if gen_url else 1
            
            return {
                "id": pokemon_id,
                "name": poke_data["name"],
                "types": types,
                "genus": genus,
                "description": description,
                "generation": generation,
                "height": poke_data.get("height", 0),
                "weight": poke_data.get("weight", 0),
            }
        except Exception as e:
            print(f"❌ Error obteniendo Pokémon {pokemon_id}: {e}")
            return None
    
    async def load_all_pokemon(self, max_id: int = MAX_POKEMON, use_cache: bool = True):
        """Carga todos los Pokémon hasta max_id desde la PokeAPI o caché."""
        pokemon_list = []
        
        # Intentar cargar desde caché
        if use_cache and os.path.exists(CACHE_FILE):
            print("📂 Cargando desde caché...")
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                cached_data = json.load(f)
                if len(cached_data) >= max_id:
                    pokemon_list = cached_data[:max_id]
                    print(f"✅ {len(pokemon_list)} Pokémon cargados desde caché")
                    return pokemon_list
        
        # Si no hay caché, descargar de PokeAPI
        print(f"🌐 Descargando {max_id} Pokémon desde PokeAPI...")
        print("   (Esto puede tardar unos minutos la primera vez)")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Procesar en lotes para no sobrecargar la API
            batch_size = 20
            for start in range(1, max_id + 1, batch_size):
                end = min(start + batch_size, max_id + 1)
                tasks = [self.fetch_pokemon_species(i, client) for i in range(start, end)]
                results = await asyncio.gather(*tasks)
                
                for result in results:
                    if result:
                        pokemon_list.append(result)
                
                progress = min(end - 1, max_id)
                print(f"   Progreso: {progress}/{max_id} ({(progress/max_id)*100:.1f}%)")
                
                # Pequeña pausa para no sobrecargar la API
                await asyncio.sleep(0.5)
        
        # Guardar en caché
        print("💾 Guardando en caché...")
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(pokemon_list, f, ensure_ascii=False, indent=2)
        
        print(f"✅ {len(pokemon_list)} Pokémon descargados y guardados")
        return pokemon_list
    
    def index_pokemon(self, pokemon_list: list):
        """Indexa los Pokémon en ChromaDB para búsqueda semántica."""
        print("🔧 Indexando Pokémon en ChromaDB...")
        
        # Verificar si ya están indexados
        if self.collection.count() >= len(pokemon_list):
            print(f"ℹ️  Ya hay {self.collection.count()} Pokémon indexados")
            return
        
        # Limpiar colección si hay datos parciales
        if self.collection.count() > 0:
            print("🗑️  Limpiando índice existente...")
            # Obtener todos los IDs y eliminarlos
            existing = self.collection.get()
            if existing["ids"]:
                self.collection.delete(ids=existing["ids"])
        
        # Indexar cada Pokémon
        ids = []
        documents = []
        metadatas = []
        
        for poke in pokemon_list:
            # Crear documento enriquecido para mejor búsqueda semántica
            doc_text = f"{poke['name']}. {poke['genus']}. {poke['description']}. Tipos: {', '.join(poke['types'])}."
            
            ids.append(f"pokemon_{poke['id']}")
            documents.append(doc_text)
            metadatas.append({
                "id": poke["id"],
                "name": poke["name"],
                "types": ",".join(poke["types"]),
                "generation": poke["generation"],
                "genus": poke["genus"],
                "description": poke["description"]
            })
        
        # Insertar en lotes
        batch_size = 100
        for i in range(0, len(ids), batch_size):
            end = min(i + batch_size, len(ids))
            self.collection.add(
                ids=ids[i:end],
                documents=documents[i:end],
                metadatas=metadatas[i:end]
            )
            print(f"   Indexados: {end}/{len(ids)}")
        
        print(f"✅ {len(ids)} Pokémon indexados correctamente")
    
    def search(self, query: str, n_results: int = 6) -> list:
        """Busca Pokémon por similitud semántica."""
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results
        )
        
        pokemon_results = []
        for i, (doc, meta, dist) in enumerate(zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        )):
            pokemon_results.append({
                "id": meta["id"],
                "name": meta["name"],
                "types": meta["types"].split(","),
                "genus": meta["genus"],
                "description": meta["description"],
                "generation": meta["generation"],
                "similarity": round(1 - dist, 3)  # Convertir distancia a similitud
            })
        
        return pokemon_results
    
    def get_stats(self) -> dict:
        """Obtiene estadísticas del índice."""
        return {
            "total_indexed": self.collection.count(),
            "collection_name": self.collection.name,
            "chroma_path": CHROMA_PATH
        }


async def main():
    """Función principal para cargar y indexar Pokémon."""
    print("=" * 50)
    print("🔴 POKÉMON RAG LOADER 🔴")
    print("=" * 50)
    print()
    
    loader = PokemonRAGLoader()
    
    # Cargar Pokémon
    pokemon_list = await loader.load_all_pokemon(max_id=MAX_POKEMON)
    
    # Indexar en ChromaDB
    loader.index_pokemon(pokemon_list)
    
    # Mostrar estadísticas
    stats = loader.get_stats()
    print()
    print("=" * 50)
    print("📊 ESTADÍSTICAS DEL ÍNDICE")
    print("=" * 50)
    print(f"   Total indexados: {stats['total_indexed']}")
    print(f"   Colección: {stats['collection_name']}")
    print(f"   Ruta: {stats['chroma_path']}")
    print()
    
    # Hacer una búsqueda de prueba
    print("🔍 BÚSQUEDA DE PRUEBA: 'ratón amarillo eléctrico'")
    print("-" * 50)
    results = loader.search("ratón amarillo eléctrico", n_results=3)
    for r in results:
        print(f"   #{r['id']} {r['name'].capitalize()} ({', '.join(r['types'])}) - Similitud: {r['similarity']}")
    print()
    
    print("✅ RAG listo para usar!")


if __name__ == "__main__":
    asyncio.run(main())
