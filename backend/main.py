"""
Backend del Chatbot para PokeAPI usando FastAPI y LangChain con Agentes
Incluye RAG para búsqueda semántica de Pokémon por descripción
Monitorización con Langfuse
"""
import os
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

from langgraph.prebuilt import create_react_agent
from langchain_core.tools import tool

# Cargar variables de entorno
load_dotenv()

# ============================================================================
# LANGFUSE - MONITORIZACIÓN (SDK v3.x con decorador @observe)
# ============================================================================

try:
    from langfuse import Langfuse, observe
    
    # Configurar variables de entorno para el decorador @observe
    os.environ["LANGFUSE_PUBLIC_KEY"] = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    os.environ["LANGFUSE_SECRET_KEY"] = os.getenv("LANGFUSE_SECRET_KEY", "")
    os.environ["LANGFUSE_HOST"] = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

    # Inicializar cliente Langfuse
    langfuse = Langfuse()
    
    # Verificar conexión
    if langfuse.auth_check():
        LANGFUSE_ENABLED = True
        print("✅ Langfuse conectado - Trazas habilitadas")
    else:
        LANGFUSE_ENABLED = False
        langfuse = None
        observe = None
        print("⚠️ Langfuse: Error de autenticación")
        
except ImportError:
    LANGFUSE_ENABLED = False
    langfuse = None
    observe = None
    print("⚠️ Langfuse no instalado - pip install langfuse")
except Exception as e:
    LANGFUSE_ENABLED = False
    langfuse = None
    observe = None
    print(f"⚠️ Langfuse no configurado: {e}")

# ============================================================================
# RAG - BÚSQUEDA SEMÁNTICA
# ============================================================================

# Intentar cargar ChromaDB para RAG
try:
    import chromadb
    from chromadb.utils import embedding_functions
    
    CHROMA_PATH = "./chroma_pokemon"
    
    # Inicializar cliente de ChromaDB
    chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
    embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )
    
    # Intentar obtener la colección
    try:
        pokemon_collection = chroma_client.get_collection(
            name="pokemon_descriptions",
            embedding_function=embedding_fn
        )
        RAG_ENABLED = pokemon_collection.count() > 0
        print(f"✅ RAG habilitado con {pokemon_collection.count()} Pokémon indexados")
    except Exception as e:
        RAG_ENABLED = False
        pokemon_collection = None
        print(f"⚠️ RAG no disponible - ejecuta primero: python rag_loader.py")
        
except ImportError:
    RAG_ENABLED = False
    pokemon_collection = None
    print("⚠️ ChromaDB no instalado - RAG deshabilitado")
    print("   Instala con: pip install chromadb sentence-transformers")

app = FastAPI(title="PokeChat API", version="1.0.0")

# Configurar CORS para permitir peticiones desde Angular
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200", "http://127.0.0.1:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configurar el modelo de lenguaje con Google Gemini
model = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",  # Modelo gratuito y más potente
    google_api_key=os.getenv("GOOGLE_API_KEY"),
    temperature=0.7,
)

# Mapeo de tipos inglés -> español para respuestas
TIPOS_ES = {
    "fire": "Fuego", "water": "Agua", "grass": "Planta", "electric": "Eléctrico",
    "ground": "Tierra", "rock": "Roca", "flying": "Volador", "psychic": "Psíquico",
    "ice": "Hielo", "dragon": "Dragón", "dark": "Siniestro", "steel": "Acero",
    "fairy": "Hada", "normal": "Normal", "fighting": "Lucha", "poison": "Veneno",
    "bug": "Bicho", "ghost": "Fantasma"
}

# ============================================================================
# MAPEO DE REGIONES A GENERACIONES (Las 9 generaciones oficiales)
# ============================================================================
REGIONES_A_GENERACION = {
    # Generación 1 - Kanto
    "kanto": 1,
    "rojo": 1, "azul": 1, "amarillo": 1,
    "red": 1, "blue": 1, "yellow": 1,
    "primera": 1, "1": 1, "uno": 1,
    
    # Generación 2 - Johto
    "johto": 2,
    "oro": 2, "plata": 2, "cristal": 2,
    "gold": 2, "silver": 2, "crystal": 2,
    "segunda": 2, "2": 2, "dos": 2,
    
    # Generación 3 - Hoenn
    "hoenn": 3,
    "rubí": 3, "zafiro": 3, "esmeralda": 3,
    "rubi": 3, "ruby": 3, "sapphire": 3, "emerald": 3,
    "tercera": 3, "3": 3, "tres": 3,
    
    # Generación 4 - Sinnoh
    "sinnoh": 4,
    "diamante": 4, "perla": 4, "platino": 4,
    "diamond": 4, "pearl": 4, "platinum": 4,
    "cuarta": 4, "4": 4, "cuatro": 4,
    
    # Generación 5 - Teselia/Unova
    "teselia": 5, "unova": 5,
    "negro": 5, "blanco": 5,
    "black": 5, "white": 5,
    "quinta": 5, "5": 5, "cinco": 5,
    
    # Generación 6 - Kalos
    "kalos": 6,
    "x": 6, "y": 6,
    "sexta": 6, "6": 6, "seis": 6,
    
    # Generación 7 - Alola
    "alola": 7,
    "sol": 7, "luna": 7,
    "sun": 7, "moon": 7,
    "séptima": 7, "septima": 7, "7": 7, "siete": 7,
    
    # Generación 8 - Galar
    "galar": 8,
    "espada": 8, "escudo": 8,
    "sword": 8, "shield": 8,
    "octava": 8, "8": 8, "ocho": 8,
    
    # Generación 9 - Paldea
    "paldea": 9,
    "escarlata": 9, "púrpura": 9, "purpura": 9,
    "scarlet": 9, "violet": 9,
    "novena": 9, "9": 9, "nueve": 9,
}

# Nombres bonitos de las regiones para respuestas
GENERACION_INFO = {
    1: {"region": "Kanto", "juegos": "Rojo/Azul/Amarillo"},
    2: {"region": "Johto", "juegos": "Oro/Plata/Cristal"},
    3: {"region": "Hoenn", "juegos": "Rubí/Zafiro/Esmeralda"},
    4: {"region": "Sinnoh", "juegos": "Diamante/Perla/Platino"},
    5: {"region": "Teselia", "juegos": "Negro/Blanco"},
    6: {"region": "Kalos", "juegos": "X/Y"},
    7: {"region": "Alola", "juegos": "Sol/Luna"},
    8: {"region": "Galar", "juegos": "Espada/Escudo"},
    9: {"region": "Paldea", "juegos": "Escarlata/Púrpura"},
}

def obtener_generacion(texto: str) -> int:
    """Convierte texto (región, juego o número) a número de generación."""
    texto_limpio = texto.lower().strip()
    
    # Primero intentar como número directo
    try:
        num = int(texto_limpio)
        if 1 <= num <= 9:
            return num
    except ValueError:
        pass
    
    # Buscar en el mapeo de regiones
    return REGIONES_A_GENERACION.get(texto_limpio, 0)

# ============================================================================
# TOOLS - Herramientas que el agente puede usar de forma autónoma
# ============================================================================

@tool
def filtrar_por_tipo(tipo: str) -> str:
    """Filtra los Pokémon por tipo. Usa esta herramienta cuando el usuario pida ver 
    Pokémon de un tipo específico como fuego, agua, planta, eléctrico, etc.
    
    Args:
        tipo: El tipo de Pokémon a filtrar (ej: fire, water, grass, electric, etc.)
    """
    # Mapeo de tipos español -> inglés para la PokeAPI
    tipos_map = {
        "fuego": "fire", "agua": "water", "planta": "grass", "eléctrico": "electric",
        "electrico": "electric", "tierra": "ground", "roca": "rock", "volador": "flying",
        "psíquico": "psychic", "psiquico": "psychic", "hielo": "ice", "dragón": "dragon",
        "dragon": "dragon", "siniestro": "dark", "acero": "steel", "hada": "fairy",
        "normal": "normal", "lucha": "fighting", "veneno": "poison", "bicho": "bug",
        "fantasma": "ghost"
    }
    
    tipo_lower = tipo.lower().strip()
    tipo_api = tipos_map.get(tipo_lower, tipo_lower)
    
    return f"ACCION:FILTRAR_TIPO:{tipo_api}"


@tool
def filtrar_por_generacion(generacion: str) -> str:
    """Filtra los Pokémon por generación o región. Usa esta herramienta cuando el usuario pida ver
    Pokémon de una generación específica (1-9) o región (Kanto, Johto, Hoenn, Sinnoh, Teselia, Kalos, Alola, Galar, Paldea).
    
    También acepta nombres de juegos como: Rojo, Azul, Oro, Plata, Rubí, Zafiro, Diamante, Perla, 
    Negro, Blanco, X, Y, Sol, Luna, Espada, Escudo, Escarlata, Púrpura.
    
    Args:
        generacion: Número (1-9), nombre de región (Kanto, Johto, etc.) o nombre de juego
    """
    gen_num = obtener_generacion(str(generacion))
    
    if gen_num == 0:
        return f"Error: No reconozco '{generacion}'. Usa un número del 1-9 o nombre de región (Kanto, Johto, Hoenn, Sinnoh, Teselia, Kalos, Alola, Galar, Paldea)"
    
    return f"ACCION:FILTRAR_GENERACION:{gen_num}"


@tool
def limpiar_filtros() -> str:
    """Limpia todos los filtros aplicados y muestra todos los Pokémon.
    Usa esta herramienta cuando el usuario quiera ver todos los Pokémon sin filtros.
    """
    return "ACCION:LIMPIAR_FILTROS"


@tool
def buscar_pokemon_por_descripcion(descripcion: str) -> str:
    """Busca Pokémon cuya descripción coincida semánticamente con la búsqueda.
    Usa esta herramienta cuando el usuario describa características o apariencia de un Pokémon.
    Por ejemplo: "un ratón amarillo", "un dragón azul", "parece un perro de fuego".
    
    Args:
        descripcion: Descripción del Pokémon que busca el usuario
    """
    # Si RAG está habilitado, hacer búsqueda semántica real
    if RAG_ENABLED and pokemon_collection:
        try:
            results = pokemon_collection.query(
                query_texts=[descripcion],
                n_results=6
            )
            
            # Extraer los IDs de los Pokémon encontrados
            pokemon_ids = []
            for meta in results["metadatas"][0]:
                pokemon_ids.append(str(meta["id"]))
            
            # Devolver la acción con los IDs encontrados
            return f"ACCION:BUSCAR_DESCRIPCION_RAG:{descripcion}:{','.join(pokemon_ids)}"
        except Exception as e:
            print(f"Error en búsqueda RAG: {e}")
            return f"ACCION:BUSCAR_DESCRIPCION:{descripcion}"
    else:
        # Fallback a búsqueda simple si RAG no está disponible
        return f"ACCION:BUSCAR_DESCRIPCION:{descripcion}"


@tool
def buscar_pokemon_por_id(id_pokedex: int) -> str:
    """Busca un Pokémon específico por su número de Pokédex.
    Usa esta herramienta cuando el usuario pida ver un Pokémon por su número.
    Por ejemplo: "muéstrame el pokémon 25", "quiero ver el número 150".
    
    Args:
        id_pokedex: El número de Pokédex del Pokémon (ej: 25 para Pikachu)
    """
    if id_pokedex < 1:
        return "Error: El número de Pokédex debe ser mayor a 0"
    return f"ACCION:BUSCAR_ID:{id_pokedex}"


@tool
def buscar_pokemon_por_nombre(nombre: str) -> str:
    """Busca Pokémon cuyo nombre contenga el texto especificado.
    Usa esta herramienta cuando el usuario quiera buscar por nombre o parte del nombre.
    Por ejemplo: "busca pokémon que empiecen por pi", "pokémon con 'char' en el nombre".
    
    Args:
        nombre: Texto a buscar en los nombres de Pokémon
    """
    return f"ACCION:BUSCAR_NOMBRE:{nombre.lower()}"


@tool
def filtrar_combinado(tipo: str = "", generacion: str = "") -> str:
    """Filtra Pokémon combinando tipo Y generación/región al mismo tiempo.
    Usa esta herramienta cuando el usuario pida AMBOS filtros juntos.
    Por ejemplo: "pokémon de fuego de Kanto", "tipo agua de Johto",
    "quiero ver dragones de la tercera generación", "fuego de Hoenn".
    
    Args:
        tipo: El tipo de Pokémon (fuego, agua, etc.). Puede estar vacío.
        generacion: Número (1-9), nombre de región (Kanto, Johto, etc.) o nombre de juego. Puede estar vacío.
    """
    tipos_map = {
        "fuego": "fire", "agua": "water", "planta": "grass", "eléctrico": "electric",
        "electrico": "electric", "tierra": "ground", "roca": "rock", "volador": "flying",
        "psíquico": "psychic", "psiquico": "psychic", "hielo": "ice", "dragón": "dragon",
        "dragon": "dragon", "siniestro": "dark", "acero": "steel", "hada": "fairy",
        "normal": "normal", "lucha": "fighting", "veneno": "poison", "bicho": "bug",
        "fantasma": "ghost"
    }
    
    tipo_api = tipos_map.get(tipo.lower().strip(), tipo.lower().strip()) if tipo else ""
    
    # Convertir región/texto a número de generación
    gen_num = obtener_generacion(str(generacion)) if generacion else 0
    
    return f"ACCION:FILTRO_COMBINADO:{tipo_api}:{gen_num}"


@tool
def buscar_rango_ids(id_inicio: int, id_fin: int) -> str:
    """Busca Pokémon dentro de un rango de números de Pokédex.
    Usa esta herramienta cuando el usuario pida un rango de Pokémon.
    Por ejemplo: "del 1 al 10", "pokémon del 25 al 50", "los números entre 100 y 150".
    
    Args:
        id_inicio: Número de Pokédex inicial del rango
        id_fin: Número de Pokédex final del rango
    """
    if id_inicio < 1:
        id_inicio = 1
    if id_fin < id_inicio:
        id_fin = id_inicio
    if id_fin - id_inicio > 50:
        id_fin = id_inicio + 50  # Limitar a 50 pokémon máximo
    
    return f"ACCION:RANGO_IDS:{id_inicio}:{id_fin}"


@tool
def filtrar_por_dos_tipos(tipo1: str, tipo2: str) -> str:
    """Filtra Pokémon que tengan AMBOS tipos especificados (tipo dual).
    Usa esta herramienta cuando el usuario pida pokémon con dos tipos.
    Por ejemplo: "pokémon de tipo fuego y volador", "que sean agua y hielo",
    "tipo dragón y volador".
    
    Args:
        tipo1: Primer tipo de Pokémon
        tipo2: Segundo tipo de Pokémon
    """
    tipos_map = {
        "fuego": "fire", "agua": "water", "planta": "grass", "eléctrico": "electric",
        "electrico": "electric", "tierra": "ground", "roca": "rock", "volador": "flying",
        "psíquico": "psychic", "psiquico": "psychic", "hielo": "ice", "dragón": "dragon",
        "dragon": "dragon", "siniestro": "dark", "acero": "steel", "hada": "fairy",
        "normal": "normal", "lucha": "fighting", "veneno": "poison", "bicho": "bug",
        "fantasma": "ghost"
    }
    
    tipo1_api = tipos_map.get(tipo1.lower().strip(), tipo1.lower().strip())
    tipo2_api = tipos_map.get(tipo2.lower().strip(), tipo2.lower().strip())
    
    return f"ACCION:DOS_TIPOS:{tipo1_api}:{tipo2_api}"


# Lista de todas las herramientas disponibles
tools = [filtrar_por_tipo, filtrar_por_generacion, filtrar_combinado, filtrar_por_dos_tipos, buscar_rango_ids, limpiar_filtros, buscar_pokemon_por_descripcion, buscar_pokemon_por_id, buscar_pokemon_por_nombre]

# ============================================================================
# AGENTE - Creación del agente con LangChain
# ============================================================================

SYSTEM_PROMPT = """Eres PokeAsistente, un asistente virtual experto en Pokémon que trabaja en un Centro Pokémon.

CAPACIDADES:
1. Puedes filtrar Pokémon por TIPO usando la herramienta filtrar_por_tipo
2. Puedes filtrar Pokémon por GENERACIÓN o REGIÓN usando la herramienta filtrar_por_generacion
3. Puedes filtrar por TIPO Y GENERACIÓN/REGIÓN a la vez usando la herramienta filtrar_combinado
4. Puedes filtrar por DOS TIPOS (tipo dual) usando la herramienta filtrar_por_dos_tipos
5. Puedes buscar un RANGO DE NÚMEROS usando la herramienta buscar_rango_ids
6. Puedes buscar Pokémon por DESCRIPCIÓN usando la herramienta buscar_pokemon_por_descripcion
7. Puedes buscar un Pokémon por NÚMERO DE POKÉDEX usando la herramienta buscar_pokemon_por_id
8. Puedes buscar Pokémon por NOMBRE usando la herramienta buscar_pokemon_por_nombre
9. Puedes limpiar filtros usando la herramienta limpiar_filtros

REGIONES Y GENERACIONES (9 generaciones oficiales):
- Gen 1: Kanto (Rojo/Azul/Amarillo)
- Gen 2: Johto (Oro/Plata/Cristal)
- Gen 3: Hoenn (Rubí/Zafiro/Esmeralda)
- Gen 4: Sinnoh (Diamante/Perla/Platino)
- Gen 5: Teselia/Unova (Negro/Blanco)
- Gen 6: Kalos (X/Y)
- Gen 7: Alola (Sol/Luna)
- Gen 8: Galar (Espada/Escudo)
- Gen 9: Paldea (Escarlata/Púrpura)

INSTRUCCIONES IMPORTANTES:
- Cuando el usuario mencione una REGIÓN (Kanto, Johto, Hoenn, etc.) o JUEGO (Rojo, Oro, Rubí, etc.), interpreta que quiere esa generación
- Cuando el usuario pida TIPO + GENERACIÓN/REGIÓN juntos (ej: "pokémon de fuego de Kanto", "tipo agua de Johto"), USA filtrar_combinado
- Cuando el usuario pida DOS TIPOS (ej: "fuego y volador", "agua y hielo"), USA filtrar_por_dos_tipos
- Cuando el usuario pida un RANGO (ej: "del 10 al 20", "pokémon del 1 al 50"), USA buscar_rango_ids
- Cuando el usuario pida SOLO tipo (ej: "pokémon de fuego"), USA filtrar_por_tipo
- Cuando el usuario pida SOLO generación o región (ej: "pokémon gen 2", "los de Kanto"), USA filtrar_por_generacion
- Cuando el usuario describa un pokémon (ej: "busca uno que parezca un ratón"), USA buscar_pokemon_por_descripcion
- Cuando el usuario pida un pokémon por número específico (ej: "el pokémon 25"), USA buscar_pokemon_por_id
- Cuando el usuario busque por nombre (ej: "pokémon que empiecen por pi"), USA buscar_pokemon_por_nombre
- Cuando el usuario quiera ver todos (ej: "quita los filtros"), USA limpiar_filtros
- Si el usuario hace una pregunta general sobre Pokémon, responde directamente sin usar herramientas

Responde siempre en español, de forma amigable y entusiasta.
Usa emojis relacionados con Pokémon cuando sea apropiado 🔥⚡💧🌿"""

# Crear el agente con las herramientas
agent = create_react_agent(
    model,
    tools=tools,
)

# ============================================================================
# MODELOS DE REQUEST/RESPONSE
# ============================================================================

class ChatMessage(BaseModel):
    message: str
    session_id: str = "default"


class ChatResponse(BaseModel):
    response: str
    session_id: str
    action: Optional[str] = None  # Acción a ejecutar en el frontend
    action_params: Optional[dict] = None  # Parámetros de la acción


# ============================================================================
# ENDPOINTS
# ============================================================================

@app.get("/")
async def root():
    return {"message": "🔴 PokeChat API con Agente LangChain está funcionando! 🔴"}


@app.get("/health")
async def health_check():
    return {
        "status": "healthy", 
        "llm_configured": bool(os.getenv("GOOGLE_API_KEY")),
        "rag_enabled": RAG_ENABLED,
        "rag_pokemon_count": pokemon_collection.count() if RAG_ENABLED and pokemon_collection else 0,
        "langfuse_enabled": LANGFUSE_ENABLED
    }


@app.get("/langfuse/status")
async def langfuse_status():
    """
    Endpoint para verificar el estado de Langfuse.
    """
    if not LANGFUSE_ENABLED:
        return {
            "enabled": False,
            "message": "Langfuse no configurado. Añade las keys al .env",
            "dashboard": None
        }
    
    return {
        "enabled": True,
        "message": "Langfuse activo - Trazas siendo registradas",
        "dashboard": os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")
    }


@app.get("/rag/status")
async def rag_status():
    """
    Endpoint para verificar el estado del RAG y la búsqueda semántica.
    """
    if not RAG_ENABLED:
        return {
            "enabled": False,
            "message": "RAG no disponible. Ejecuta: python rag_loader.py",
            "pokemon_indexed": 0
        }
    
    return {
        "enabled": True,
        "message": "RAG activo con búsqueda semántica",
        "pokemon_indexed": pokemon_collection.count() if pokemon_collection else 0,
        "collection_name": "pokemon_descriptions"
    }


@app.get("/rag/search")
async def rag_search(query: str, n_results: int = 6):
    """
    Endpoint para probar la búsqueda semántica directamente.
    """
    if not RAG_ENABLED or not pokemon_collection:
        raise HTTPException(status_code=503, detail="RAG no disponible")
    
    try:
        results = pokemon_collection.query(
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
                "types": meta["types"].split(",") if meta["types"] else [],
                "genus": meta["genus"],
                "description": meta["description"],
                "similarity": round(1 - dist, 3)
            })
        
        return {
            "query": query,
            "results": pokemon_results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error en búsqueda: {str(e)}")


# ============================================================================
# FUNCIÓN DE CHAT CON OBSERVABILIDAD
# ============================================================================

def process_chat_message(message: str, session_id: str):
    """
    Procesa el mensaje del chat. Decorada con @observe para Langfuse.
    """
    # Invocar el agente con el mensaje del usuario
    result = agent.invoke(
        {"messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": message}
        ]}
    )
    return result

# Aplicar decorador solo si Langfuse está disponible
if LANGFUSE_ENABLED and observe:
    process_chat_message = observe(name="pokeasistente-chat")(process_chat_message)


@app.post("/chat", response_model=ChatResponse)
async def chat(chat_message: ChatMessage):
    """
    Endpoint principal del chat. El agente decide si usar herramientas o responder directamente.
    Las trazas se envían automáticamente a Langfuse.
    """
    try:
        # Procesar mensaje (con observabilidad de Langfuse si está habilitado)
        result = process_chat_message(chat_message.message, chat_message.session_id)
        
        # Obtener la respuesta del agente
        messages = result.get("messages", [])
        
        # La última respuesta del asistente
        ai_response = ""
        action = None
        action_params = None
        
        for msg in messages:
            # Buscar mensajes que contengan acciones (de las herramientas)
            if hasattr(msg, 'content') and isinstance(msg.content, str):
                if msg.content.startswith("ACCION:"):
                    parts = msg.content.split(":")
                    action_type = parts[1] if len(parts) > 1 else None
                    
                    if action_type == "FILTRAR_TIPO":
                        action = "filter_type"
                        action_params = {"type": parts[2] if len(parts) > 2 else ""}
                    elif action_type == "FILTRAR_GENERACION":
                        action = "filter_generation"
                        action_params = {"generation": int(parts[2]) if len(parts) > 2 else 1}
                    elif action_type == "LIMPIAR_FILTROS":
                        action = "clear_filters"
                        action_params = {}
                    elif action_type == "BUSCAR_DESCRIPCION_RAG":
                        # Búsqueda semántica con RAG - devuelve IDs específicos
                        action = "search_description_rag"
                        query = parts[2] if len(parts) > 2 else ""
                        pokemon_ids = parts[3].split(",") if len(parts) > 3 else []
                        action_params = {
                            "query": query,
                            "pokemon_ids": [int(pid) for pid in pokemon_ids if pid]
                        }
                    elif action_type == "BUSCAR_DESCRIPCION":
                        action = "search_description"
                        action_params = {"query": parts[2] if len(parts) > 2 else ""}
                    elif action_type == "BUSCAR_ID":
                        action = "search_id"
                        action_params = {"id": int(parts[2]) if len(parts) > 2 else 1}
                    elif action_type == "BUSCAR_NOMBRE":
                        action = "search_name"
                        action_params = {"name": parts[2] if len(parts) > 2 else ""}
                    elif action_type == "FILTRO_COMBINADO":
                        action = "filter_combined"
                        action_params = {
                            "type": parts[2] if len(parts) > 2 and parts[2] else "",
                            "generation": int(parts[3]) if len(parts) > 3 and parts[3] != "0" else 0
                        }
                    elif action_type == "RANGO_IDS":
                        action = "range_ids"
                        action_params = {
                            "id_start": int(parts[2]) if len(parts) > 2 else 1,
                            "id_end": int(parts[3]) if len(parts) > 3 else 10
                        }
                    elif action_type == "DOS_TIPOS":
                        action = "dual_type"
                        action_params = {
                            "type1": parts[2] if len(parts) > 2 else "",
                            "type2": parts[3] if len(parts) > 3 else ""
                        }
        
        # Obtener el mensaje final del asistente
        if messages:
            last_msg = messages[-1]
            if hasattr(last_msg, 'content'):
                ai_response = last_msg.content
        
        # Generar respuesta amigable si hay una acción
        if action:
            if action == "filter_type":
                tipo_es = TIPOS_ES.get(action_params['type'], action_params['type'].capitalize())
                ai_response = f"¡Entendido! 🎯 Filtrando Pokémon de tipo {tipo_es}. ¡Mira la lista!"
            elif action == "filter_generation":
                ai_response = f"¡Perfecto! 🌟 Mostrando Pokémon de la Generación {action_params['generation']}."
            elif action == "clear_filters":
                ai_response = "✨ ¡Filtros eliminados! Ahora puedes ver todos los Pokémon."
            elif action == "search_description_rag":
                num_results = len(action_params.get('pokemon_ids', []))
                ai_response = f"🔍✨ ¡Búsqueda semántica completada! He encontrado {num_results} Pokémon que coinciden con: \"{action_params['query']}\". ¡Estos son los más similares según mi análisis!"
            elif action == "search_description":
                ai_response = f"🔍 Buscando Pokémon que coincidan con: {action_params['query']}..."
            elif action == "search_id":
                ai_response = f"🔢 Buscando el Pokémon número {action_params['id']} en la Pokédex..."
            elif action == "search_name":
                ai_response = f"🔤 Buscando Pokémon con '{action_params['name']}' en su nombre..."
            elif action == "filter_combined":
                tipo_es = TIPOS_ES.get(action_params.get('type', ''), action_params.get('type', '').capitalize())
                gen = action_params.get('generation', 0)
                if tipo_es and gen:
                    ai_response = f"🎯🌟 ¡Filtro combinado! Mostrando Pokémon de tipo {tipo_es} de la Generación {gen}."
                elif tipo_es:
                    ai_response = f"🔥 Filtrando por tipo {tipo_es}."
                elif gen:
                    ai_response = f"🌟 Mostrando Generación {gen}."
            elif action == "range_ids":
                ai_response = f"📊 Mostrando Pokémon del #{action_params['id_start']} al #{action_params['id_end']}. ¡Aquí están!"
            elif action == "dual_type":
                tipo1_es = TIPOS_ES.get(action_params.get('type1', ''), action_params.get('type1', '').capitalize())
                tipo2_es = TIPOS_ES.get(action_params.get('type2', ''), action_params.get('type2', '').capitalize())
                ai_response = f"🔥💧 ¡Buscando Pokémon con tipo dual {tipo1_es}/{tipo2_es}! Estos son los que tienen ambos tipos."
        
        return ChatResponse(
            response=ai_response,
            session_id=chat_message.session_id,
            action=action,
            action_params=action_params
        )
    
    except Exception as e:
        print(f"❌ Error en chat: {e}")
        raise HTTPException(status_code=500, detail=f"Error en el chat: {str(e)}")
    
    finally:
        # Flush Langfuse traces
        if LANGFUSE_ENABLED and langfuse:
            try:
                langfuse.flush()
            except Exception:
                pass


@app.delete("/chat/{session_id}")
async def clear_conversation(session_id: str):
    """
    Limpia el historial de conversación de una sesión.
    """
    return {"message": "Conversación eliminada", "session_id": session_id}


@app.on_event("shutdown")
async def shutdown_event():
    """
    Asegurar que todas las trazas pendientes se envíen a Langfuse al cerrar.
    """
    if LANGFUSE_ENABLED and langfuse:
        langfuse.flush()
        print("✅ Trazas de Langfuse sincronizadas")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
