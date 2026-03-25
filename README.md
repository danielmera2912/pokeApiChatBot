# 🔴 PokéChat - Pokédex Inteligente con IA

Aplicación Angular + FastAPI con un chatbot inteligente que usa **LangChain**, **Google Gemini** y **RAG** para explorar Pokémon mediante lenguaje natural.

## 🎬 Demo

[![Ver demostración en YouTube](https://img.youtube.com/vi/7WjrpbDd09s/maxresdefault.jpg)](https://www.youtube.com/watch?v=7WjrpbDd09s&t=5s)

## 🚀 Lanzamiento Rápido (día a día)

Necesitas **2 terminales**:

### Terminal 1 - Backend
```powershell
cd pokeapi/backend
py -m uvicorn main:app --reload --port 8001
```

### Terminal 2 - Frontend
```powershell
cd pokeapi
npm start
```

📍 Abre http://localhost:4200

---

## 🛠️ Primera Instalación (setup inicial)

### 1. Instalar dependencias del Frontend
```powershell
cd pokeapi
npm install
```

### 2. Instalar dependencias del Backend
```powershell
cd pokeapi/backend
pip install -r requirements.txt
```

### 3. Configurar API Key de Google
Crea el archivo `backend/.env`:
```env
GOOGLE_API_KEY=tu_api_key_de_google_aqui
```
> Obtén tu key en: https://makersuite.google.com/app/apikey

### 4. Indexar Pokémon para RAG (solo una vez)
```powershell
cd pokeapi/backend
py rag_loader.py
```
> ⏱️ Tarda ~2-3 minutos. Indexa 386 Pokémon para búsqueda semántica.

### 5. ¡Listo! Lanza el proyecto
Sigue las instrucciones de "Lanzamiento Rápido" arriba.

---

## 🌐 URLs

| Servicio | URL |
|----------|-----|
| **Frontend** | http://localhost:4200 |
| **Backend API** | http://localhost:8001 |
| **Documentación API** | http://localhost:8001/docs |

---

## 💬 Qué puede hacer el Chatbot

| Comando | Ejemplo |
|---------|---------|
| 🔥 **Por tipo** | "Pokémon de fuego" |
| 🌍 **Por región** | "Dame los de Kanto", "Pokémon de Johto" |
| 🎯 **Combinado** | "Fuego de Hoenn", "Agua de la gen 2" |
| 🔥💧 **Dos tipos** | "Tipo fuego y volador" |
| 📊 **Rango IDs** | "Del 10 al 20", "Pokémon del 100 al 150" |
| 🔢 **Por número** | "El pokémon 25" |
| 🔤 **Por nombre** | "Busca pikachu" |
| 🔍 **Por descripción** | "Uno que parezca un ratón" |
| ✨ **Limpiar** | "Quita los filtros" |

### Regiones soportadas (9 generaciones)
- **Gen 1**: Kanto (Rojo/Azul)
- **Gen 2**: Johto (Oro/Plata)
- **Gen 3**: Hoenn (Rubí/Zafiro)
- **Gen 4**: Sinnoh (Diamante/Perla)
- **Gen 5**: Teselia (Negro/Blanco)
- **Gen 6**: Kalos (X/Y)
- **Gen 7**: Alola (Sol/Luna)
- **Gen 8**: Galar (Espada/Escudo)
- **Gen 9**: Paldea (Escarlata/Púrpura)

---

## 📁 Estructura del Proyecto

```
pokeapi/
├── src/                          # Frontend Angular
│   ├── app.component.ts          # Componente raíz
│   ├── chatbot.component.ts      # Chatbot con IA
│   ├── pokemon-list.component.ts # Lista de Pokémon
│   └── styles.css                # Estilos globales
├── backend/                      # Backend Python
│   ├── main.py                   # API FastAPI + Agente LangChain
│   ├── rag_loader.py             # Indexador RAG con ChromaDB
│   ├── requirements.txt          # Dependencias Python
│   ├── .env                      # Variables de entorno (no commitear)
│   └── chroma_pokemon/           # Base vectorial (se genera con rag_loader)
├── package.json                  # Dependencias Node
└── README.md                     # Este archivo
```

---

## 🎨 Tecnologías

### Frontend
- Angular 18 (Standalone Components)
- TypeScript
- CSS3 con diseño responsive

### Backend
- FastAPI + Uvicorn
- LangChain + LangGraph
- Google Gemini 2.5 Flash
- ChromaDB (base vectorial para RAG)
- Sentence Transformers (embeddings)

### APIs
- PokéAPI (datos de Pokémon)
- Google AI (modelo de lenguaje)

---

## ⚠️ Solución de Problemas

### Puerto ocupado
Si el puerto 8001 está ocupado:
```powershell
py -m uvicorn main:app --reload --port 8002
```
Y cambia `apiUrl` en `chatbot.component.ts` a `http://localhost:8002`

### Error de ChromaDB / RAG
```powershell
cd backend
py rag_loader.py
```

### Error de dependencias Python
```powershell
pip install langchain==0.2.16 langchain-google-genai==1.0.10 langgraph chromadb sentence-transformers
```
