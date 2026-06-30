import streamlit as st
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from src.rag_engine import load_data, search_local_movies, get_context_string
from src.tmdb_api import search_tmdb_movie
from src.llm_service import generate_response

st.set_page_config(page_title="HW11 Movie Dashboard", page_icon="🎬", layout="wide")

st.title("🎬 熱門電影資料看板 (Streamlit 版)")
st.markdown("基於 Streamlit 開發，動態呈現 HW11 爬取的精選電影資料與 Gemini 聊天機器人")

# Load data
@st.cache_data
def get_movies():
    return load_data()

movies = get_movies()

# Stats
st.subheader("📊 數據統計")
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("資料總數", f"{len(movies)} 部")
with col2:
    if movies:
        scores = [m.get('評分', 0) or 0 for m in movies]
        avg_score = sum(scores) / len(scores) if scores else 0
        st.metric("平均評分", f"{avg_score:.1f} ★")
with col3:
    if movies:
        top_movie = max(movies, key=lambda x: x.get('評分', 0) or 0)
        st.metric("最受歡迎電影", top_movie.get('中文名稱', 'N/A'))

# Search
search_query = st.text_input("🔍 搜尋電影名稱或類型...", "")
if search_query:
    q = search_query.lower()
    filtered_movies = [m for m in movies if q in str(m.get('中文名稱','')).lower() or q in str(m.get('英文名稱','')).lower() or q in str(m.get('類型','')).lower()]
else:
    filtered_movies = movies

# Movies Grid
st.subheader("🎥 電影清單")
if not filtered_movies:
    st.info("沒有找到符合條件的電影。")
else:
    # 4 columns grid
    cols = st.columns(4)
    for i, m in enumerate(filtered_movies):
        with cols[i % 4]:
            poster_path = os.path.join(BASE_DIR, "posters", f"{m.get('編號', '')}.jpg")
            if os.path.exists(poster_path):
                st.image(poster_path, use_container_width=True)
            else:
                st.image("https://placehold.co/140x220/1e222b/ffffff?text=Poster", use_container_width=True)
            
            st.markdown(f"**{m.get('中文名稱', '未知')}**")
            st.caption(f"{m.get('英文名稱', '')}")
            st.write(f"★ {m.get('評分', 'N/A')}")
            
            with st.expander("詳情"):
                st.write(f"**類型:** {m.get('類型', 'N/A')}")
                st.write(f"**片長:** {m.get('片長(分鐘)', 'N/A')} 分鐘")
                st.write(f"**地區:** {m.get('國家地區', 'N/A')}")
                st.write(f"**上映:** {m.get('上映日期', 'N/A')}")
                st.json(m)
                
st.divider()

# Chatbot
st.subheader("💬 電影 AI 助手 (Gemini)")

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "👋 您好！我是您的電影 AI 助手。您可以問我關於本看板的電影資訊！"}
    ]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("請輸入您的問題..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
        
    with st.chat_message("assistant"):
        with st.spinner("AI 思考中..."):
            local_movies = search_local_movies(prompt, top_k=10)
            local_context = get_context_string(local_movies)
            tmdb_context = search_tmdb_movie(prompt)
            reply = generate_response(prompt, local_context, tmdb_context)
            st.markdown(reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})
