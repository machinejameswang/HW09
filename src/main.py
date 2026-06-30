import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn
import sys
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from src.rag_engine import load_data, search_local_movies, get_context_string
from src.tmdb_api import search_tmdb_movie
from src.llm_service import generate_response

load_dotenv()

app = FastAPI(
    title="HW11 Movie Dashboard & Chatbot API",
    description="FastAPI backend to serve movies data and provide a smart local query chatbot.",
    version="2.0.0"
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTERS_DIR = os.path.join(BASE_DIR, "posters")
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATE_PATH = os.path.join(BASE_DIR, "templates", "index.html")

if os.path.exists(POSTERS_DIR):
    app.mount("/posters", StaticFiles(directory=POSTERS_DIR), name="posters")

if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

class ChatRequest(BaseModel):
    message: str

@app.get("/", response_class=HTMLResponse)
async def read_index():
    if not os.path.exists(TEMPLATE_PATH):
        return HTMLResponse(
            content="<h1>404 Not Found</h1><p>未找到前端範本網頁檔案，請檢查 templates/index.html 是否存在。</p>",
            status_code=404
        )
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        html_content = f.read()
    return HTMLResponse(content=html_content, status_code=200)

@app.get("/api/movies")
async def read_movies():
    try:
        movies = load_data()
        return movies
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"伺服器內部錯誤: {e}")

@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    query = request.message.strip()
    
    # 1. Local RAG
    local_movies = search_local_movies(query, top_k=10)
    local_context = get_context_string(local_movies)
    
    # 2. TMDB API Integration
    tmdb_context = search_tmdb_movie(query)
    
    # 3. LLM Generation
    reply = generate_response(query, local_context, tmdb_context)
    
    return {"reply": reply}

if __name__ == "__main__":
    uvicorn.run("src.main:app", host="127.0.0.1", port=8000, reload=True)
