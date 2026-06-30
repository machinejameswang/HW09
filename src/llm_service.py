import os
from google import genai
from google.genai import types

def generate_response(query: str, context: str, tmdb_context: str):
    # 從環境變數或 Streamlit Secrets 讀取 API Key
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        try:
            import streamlit as st
            api_key = st.secrets.get("GEMINI_API_KEY")
        except Exception:
            pass

    if not api_key:
        return "⚠️ 請在 Streamlit Cloud 的 Settings -> Secrets 設定 GEMINI_API_KEY=\"您的金鑰\" 。"
        
    client = genai.Client(api_key=api_key)
    
    prompt = f"""你是一個專業且友善的電影助手。
請優先根據以下「本地資料庫檢索結果」與「TMDB 外部資料」來回答使用者的問題。

【本地資料庫檢索結果】
{context}
{tmdb_context}

如果上述資料皆無法回答使用者的問題，你可以利用你的內建知識來協助回答。
回答時請使用 Markdown 格式增加易讀性，並用繁體中文回答。

使用者的問題：
{query}
"""

    primary_model = 'gemini-2.5-flash'
    fallback_model = 'gemini-2.5-pro'
    
    config = types.GenerateContentConfig(
        tools=[{"google_search": {}}]
    )
    
    # Auto-switch logic based on complexity
    if len(query) > 50 or "分析" in query or "比較" in query or "推薦" in query:
        model_to_use = fallback_model
    else:
        model_to_use = primary_model
        
    try:
        response = client.models.generate_content(
            model=model_to_use,
            contents=prompt,
            config=config
        )
        return response.text
    except Exception as e:
        print(f"Primary model {model_to_use} failed: {e}. Trying fallback...")
        try:
            # Fallback
            response = client.models.generate_content(
                model=fallback_model if model_to_use == primary_model else primary_model,
                contents=prompt,
                config=config
            )
            return response.text
        except Exception as fallback_e:
            return f"與 LLM 溝通時發生錯誤：{fallback_e}"
