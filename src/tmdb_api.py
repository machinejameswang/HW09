import os
import requests

def search_tmdb_movie(query: str):
    api_key = os.getenv("TMDB_API_KEY")
    if not api_key:
        return ""
        
    url = f"https://api.themoviedb.org/3/search/movie?api_key={api_key}&query={query}&language=zh-TW&page=1"
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        results = data.get("results", [])
        
        if not results:
            return ""
            
        context = "\n【TMDB 外部資料參考】\n"
        for m in results[:3]: # Take top 3
            title = m.get("title", "")
            overview = m.get("overview", "")
            release_date = m.get("release_date", "")
            vote_average = m.get("vote_average", "")
            context += f"- {title} (上映: {release_date}, 評分: {vote_average}): {overview}\n"
        return context
    except Exception as e:
        print(f"TMDB API 錯誤: {e}")
        return ""
