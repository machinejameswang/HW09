import pandas as pd
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "SQLITE3.db")
CSV_PATH = os.path.join(BASE_DIR, "data", "movies.csv")
EXCEL_PATH = os.path.join(BASE_DIR, "data", "movies.xlsx")

def load_data():
    all_movies = []
    
    # Load SQLite
    if os.path.exists(DB_PATH):
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM movies")
            sqlite_movies = [dict(row) for row in cursor.fetchall()]
            all_movies.extend(sqlite_movies)
            conn.close()
        except Exception as e:
            print(f"SQLite load error: {e}")
            
    # Load CSV
    if os.path.exists(CSV_PATH):
        try:
            df_csv = pd.read_csv(CSV_PATH)
            all_movies.extend(df_csv.to_dict('records'))
        except Exception as e:
            print(f"CSV load error: {e}")
            
    # Load Excel
    if os.path.exists(EXCEL_PATH):
        try:
            df_excel = pd.read_excel(EXCEL_PATH)
            all_movies.extend(df_excel.to_dict('records'))
        except Exception as e:
            print(f"Excel load error: {e}")
            
    # Deduplicate
    seen = set()
    unique_movies = []
    for m in all_movies:
        name = str(m.get('中文名稱') or m.get('title') or m.get('英文名稱') or '').strip()
        if name and name not in seen:
            seen.add(name)
            unique_movies.append(m)
            
    return unique_movies

def search_local_movies(query: str, top_k: int = 10):
    movies = load_data()
    # Simple RAG simulation
    if len(movies) <= 15:
        return movies
        
    query_lower = query.lower()
    scored_movies = []
    for m in movies:
        score = 0
        text_content = str(m).lower()
        for word in query_lower.split():
            if word in text_content:
                score += 1
        scored_movies.append((score, m))
        
    scored_movies.sort(key=lambda x: x[0], reverse=True)
    return [m for score, m in scored_movies if score > 0][:top_k]

def get_context_string(movies):
    context = ""
    for m in movies:
        title_zh = m.get('中文名稱', '')
        title_en = m.get('英文名稱', '')
        rating = m.get('評分', 'N/A')
        genres = m.get('類型', '')
        runtime = m.get('片長(分鐘)', '')
        country = m.get('國家地區', '')
        date = m.get('上映日期', '')
        context += f"- {title_zh} ({title_en}), 評分:{rating}, 類型:{genres}, 片長:{runtime}分鐘, 國家:{country}, 上映:{date}\n"
    return context
