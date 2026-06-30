import os
import sys
import re
import shutil
import sqlite3
import urllib3
import requests
import pandas as pd
from bs4 import BeautifulSoup

# 匯入 openpyxl 相關模組用於生成美觀的 Excel
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.drawing.image import Image as OpenpyxlImage
from openpyxl.utils import get_column_letter

# 停用 SSL 憑證過期產生的安全警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 確保在 Windows 終端機能正確輸出 UTF-8 編碼字元，避免亂碼
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

def main():
    url = "https://ssr1.scrape.center/page/1"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }
    
    # 建立永久的海報儲存資料夾 (覆蓋舊檔)
    posters_dir = "posters"
    if os.path.exists(posters_dir):
        try:
            shutil.rmtree(posters_dir)
        except Exception as e:
            print(f"清空舊海報資料夾失敗: {e}")
    os.makedirs(posters_dir, exist_ok=True)
    
    print(f"正在發送 GET 請求至: {url} ...")
    try:
        response = requests.get(url, headers=headers, verify=False, timeout=10)
        if response.status_code == 200:
            print(f"請求成功！狀態碼: {response.status_code}\n")
            movies_data = parse_movies(response.text)
            
            if movies_data:
                # 下載原始海報圖片
                print("正在下載原始電影海報 JPG...")
                for movie in movies_data:
                    local_img_path = download_original_poster(
                        movie["編號"], 
                        movie["海報網址"], 
                        posters_dir, 
                        headers
                    )
                    movie["本地海報路徑"] = local_img_path
                
                # 建立 Pandas DataFrame (排除不必要的內部欄位)
                df = pd.DataFrame([{k: v for k, v in m.items() if k not in ["海報網址", "本地海報路徑"]} for m in movies_data])
                
                # 1. 輸出至終端機
                print("\n【電影資料表格 (DataFrame)】")
                pd.set_option('display.max_columns', None)
                pd.set_option('display.width', 1000)
                print(df.to_string(index=False))
                print("\n" + "="*80 + "\n")
                
                # 2. 儲存為 CSV 檔案
                csv_path = "movies.csv"
                df.to_csv(csv_path, index=False, encoding='utf-8-sig')
                print(f"已成功將資料匯出至 CSV 檔案: {csv_path}")
                
                # 3. 儲存為 SQLite 資料庫 Table (寫入 movies.db、SQLITE3.db、movies.sqlite3 等多個名稱)
                save_to_sqlite(df, "movies.db")
                save_to_sqlite(df, "SQLITE3.db")
                save_to_sqlite(df, "movies.sqlite3")
                
                # 4. 建立/更新 Markdown 檔案 (.md)，嵌入下載的本地海報圖片
                readme_path = "README.md"
                generate_readme_md(movies_data, readme_path)
                
                # 5. 建立 Excel 檔案 (.xlsx / XLS)，並將海報縮放嵌入
                excel_path = "movies.xlsx"
                try:
                    create_beautiful_excel(movies_data, excel_path)
                except PermissionError:
                    pass  # create_beautiful_excel 內部已會列印防鎖定警告，此處不予中斷，以確保前面資料已寫入 db/csv/md
                
        else:
            print(f"請求失敗，狀態碼: {response.status_code}")
            
    except Exception as e:
        print(f"發生錯誤: {e}")

def parse_movies(html_content):
    soup = BeautifulSoup(html_content, 'html.parser')
    movie_cards = soup.select('.el-card.item')
    
    if not movie_cards:
        print("未找到任何電影卡片。")
        return []
        
    movies_list = []
    
    for idx, card in enumerate(movie_cards, 1):
        # 1. 提取標題並切分為中文和英文
        title_el = card.select_one('.name h2')
        full_title = title_el.text.strip() if title_el else "未知"
        
        if " - " in full_title:
            title_cn, title_en = full_title.split(" - ", 1)
        else:
            title_cn = full_title
            title_en = ""
            
        # 2. 提取電影類型
        cat_els = card.select('.categories button span')
        categories = ", ".join([cat.text.strip() for cat in cat_els]) if cat_els else "無"
        
        # 3. 提取地區與片長
        info_divs = card.select('.info')
        region = "未知"
        duration_minutes = None
        release_date = "未知"
        
        for div in info_divs:
            text = div.text.strip()
            if "上映" in text:
                release_date = text.replace(" 上映", "").strip()
            elif "/" in text:
                parts = text.split("/")
                if len(parts) == 2:
                    region = parts[0].strip()
                    duration_str = parts[1].strip()
                    match = re.search(r'(\d+)', duration_str)
                    if match:
                        duration_minutes = int(match.group(1))
                else:
                    region = text.strip()
        
        # 4. 提取評分
        score_el = card.select_one('.score')
        try:
            score = float(score_el.text.strip()) if score_el else 0.0
        except ValueError:
            score = 0.0
            
        # 5. 提取海報 URL
        img_el = card.select_one('img.cover')
        poster_url = img_el['src'] if img_el and img_el.has_attr('src') else ""
            
        movies_list.append({
            "編號": idx,
            "海報網址": poster_url,
            "中文名稱": title_cn.strip(),
            "英文名稱": title_en.strip(),
            "評分": score,
            "類型": categories,
            "國家地區": region,
            "片長(分鐘)": duration_minutes,
            "上映日期": release_date
        })
        
    return movies_list

def download_original_poster(idx, url, posters_dir, headers):
    if not url:
        return None
    
    try:
        local_path = os.path.join(posters_dir, f"{idx}.jpg")
        
        # 下載原始海報圖片 (保留完整高解析度)
        img_res = requests.get(url, headers=headers, verify=False, timeout=10)
        if img_res.status_code == 200:
            with open(local_path, 'wb') as f:
                f.write(img_res.content)
            return local_path
    except Exception as e:
        print(f"下載編號 {idx} 的海報失敗: {e}")
        
    return None

def create_beautiful_excel(movies_data, excel_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "精選熱門電影"
    
    # 啟用格線顯示
    ws.views.sheetView[0].showGridLines = True
    
    # 定義欄位與標頭
    headers = ["編號", "電影海報", "中文名稱", "英文名稱", "評分", "類型", "國家地區", "片長(分鐘)", "上映日期"]
    ws.append(headers)
    
    # 樣式定義 (深 slate 靛藍標頭 + 白色字體)
    header_fill = PatternFill(start_color="2F3542", end_color="2F3542", fill_type="solid")
    header_font = Font(name="Microsoft JhengHei", size=11, bold=True, color="FFFFFF")
    
    # 內容字型與格線樣式
    body_font = Font(name="Microsoft JhengHei", size=10)
    thin_border = Border(
        left=Side(style='thin', color='DFDFDF'),
        right=Side(style='thin', color='DFDFDF'),
        top=Side(style='thin', color='DFDFDF'),
        bottom=Side(style='thin', color='DFDFDF')
    )
    
    # 置中對齊
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
    
    # 設定標頭樣式
    for col_num in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
    
    # 填充電影資料
    for m in movies_data:
        row_values = [
            m["編號"],
            "",  # 留空給海報圖片插入
            m["中文名稱"],
            m["英文名稱"],
            m["評分"],
            m["類型"],
            m["國家地區"],
            m["片長(分鐘)"],
            m["上映日期"]
        ]
        ws.append(row_values)
        
        curr_row = ws.max_row
        
        # 設定此行的列高，高度以 pt 為單位，與 115 像素海報完美匹配 (1 pt ≒ 1.33 px，故設定 95 pt)
        ws.row_dimensions[curr_row].height = 95
        
        # 寫入儲存格樣式
        for col_num in range(1, len(row_values) + 1):
            cell = ws.cell(row=curr_row, column=col_num)
            cell.font = body_font
            cell.border = thin_border
            
            # 對齊方式
            if col_num in [3, 4]:  # 名稱靠左對齊
                cell.alignment = left_align
            else:
                cell.alignment = center_align
        
        # 插入海報圖片至 B 欄，並用 openpyxl 控制其在 Excel 中顯示的寬高
        local_path = m.get("本地海報路徑")
        if local_path and os.path.exists(local_path):
            try:
                img = OpenpyxlImage(local_path)
                
                # 計算等比例縮放後的寬度 (固定高度為 115 像素)
                target_height = 115
                original_width = img.width
                original_height = img.height
                
                if original_height > 0:
                    width_percent = target_height / float(original_height)
                    target_width = int(float(original_width) * width_percent)
                else:
                    target_width = 80
                
                # 直接設定 openpyxl 影像屬性 (不影響原始磁碟檔案)
                img.width = target_width
                img.height = target_height
                
                # 設定在儲存格內的位移，使其置中放置
                img.anchor = f"B{curr_row}"
                ws.add_image(img)
            except Exception as e:
                print(f"插入海報到 Excel 儲存格失敗: {e}")
                
    # 設定海報 B 欄的欄寬 (設為 16 寬度，適合放置圖片)
    ws.column_dimensions['B'].width = 16
    
    # 自動調適其他欄位的寬度 (除 B 欄外)
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        if col_letter == 'B':
            continue
            
        max_len = 0
        for cell in col:
            val = str(cell.value or '')
            # 中文字元計算為 2 個長度
            val_len = sum(2 if ord(char) > 127 else 1 for char in val)
            if val_len > max_len:
                max_len = val_len
        # 設定合適的欄寬 (最大長度 + 緩衝區)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 10)
        
    # 儲存 Excel 檔案
    try:
        wb.save(excel_path)
        print(f"已成功將資料與原始海報整合，匯出至 Excel 檔案: {excel_path}")
    except PermissionError:
        print(f"\n【重要警告】無法寫入 '{excel_path}'。")
        print("這是因為該 Excel 檔案目前正被其他程式（例如 Microsoft Excel）開啟並鎖定。")
        print("請先關閉 Excel 中的該檔案，然後重新執行本程式。\n")
        raise

def generate_readme_md(movies_data, readme_path):
    markdown_content = """# HW11 — 電影資料網頁爬蟲與多格式表格整合輸出

本專案為 **HW11** 開發任務，針對電影資訊網站 `https://ssr1.scrape.center/page/1` 進行網頁資料抓取，將取得的電影資料進行清洗與結構化，並整合成多種格式的表格輸出（包含 CSV、SQLite、Excel 活頁簿，以及動態生成的 Markdown 說明文件）。

---

## 📊 熱門電影資料表 (已嵌入原始海報)

| 編號 | 電影海報 | 電影名稱 | 評分 | 類型 | 國家地區 / 片長 | 上映日期 |
| :---: | :---: | :--- | :---: | :--- | :--- | :---: |
"""
    
    for m in movies_data:
        # 使用 HTML <img> 標籤以便在 Markdown 表格中將海報固定寬度呈現，外觀更加精美齊整
        poster_html = f'<img src="posters/{m["編號"]}.jpg" width="80" alt="{m["中文名稱"]}">'
        title_md = f"**{m['中文名稱']}**<br>{m['英文名稱']}"
        score_md = f"⭐ {m['評分']}"
        region_duration_md = f"{m['國家地區']} / {m['片長(分鐘)']} 分鐘" if m['片長(分鐘)'] else f"{m['國家地區']}"
        
        row_str = f"| {m['編號']} | {poster_html} | {title_md} | {score_md} | {m['類型']} | {region_duration_md} | {m['上映日期']} |\n"
        markdown_content += row_str
        
    markdown_content += """
---

## 📁 檔案清單

```
HW11/
├── scrape_a.py        # 爬蟲與整合輸出核心 Python 腳本
├── app.py             # FastAPI 後端伺服器 (本次新增)
├── templates/
│   └── index.html     # 高科技玻璃擬物化前端看板網頁 (本次新增)
├── movies.xlsx        # 整合電影海報圖像的精美 Excel 活頁簿 (由腳本自動生成)
├── movies.csv         # 結構化 CSV 電影資料檔 (由腳本自動生成)
├── movies.db          # SQLite3 資料庫檔案 (由腳本自動生成)
├── SQLITE3.db         # SQLite3 資料庫檔案 (由腳本自動生成)
├── movies.sqlite3     # SQLite3 資料庫檔案 (由腳本自動生成)
├── posters/           # 儲存所有電影原始海報 JPG 檔案的資料夾 (由腳本自動生成)
└── README.md          # 本說明文件 (由腳本動態生成)
```

---

## 🛠️ 環境配置與執行步驟

### 1. 安裝依賴套件
在 Python 虛擬環境中執行以下指令以安裝所需套件（包含爬蟲、資料處理及 FastAPI 伺服器）：
```bash
pip install requests beautifulsoup4 pandas pillow openpyxl fastapi uvicorn
```

### 2. 執行爬蟲腳本
抓取最新電影資料並生成各種報表與資料庫：
```bash
python scrape_a.py
```

### 3. 啟動 FastAPI 服務並檢視網頁看板
在專案目錄下啟動後端伺服器：
```bash
python app.py
```
啟動後，請打開瀏覽器造訪：[http://127.0.0.1:8000](http://127.0.0.1:8000)

*   **後端資料 API 端點**：[http://127.0.0.1:8000/api/movies](http://127.0.0.1:8000/api/movies)
*   **前端即時搜尋看板**：提供動態搜尋、卡片即時過濾、最受歡迎與平均評分動態計算、以及個別電影 JSON 規格檢視功能。

---

*Powered by Antigravity 2.0 OpenCode Standard.*
"""
    with open(readme_path, 'w', encoding='utf-8') as f:
        f.write(markdown_content)
    print(f"已成功將資料與原始海報整合，生成/更新 Markdown 說明文件: {readme_path}")

def save_to_sqlite(df, db_path):
    try:
        conn = sqlite3.connect(db_path)
        # 將 DataFrame 寫入 SQLite table 'movies'，若已存在則覆寫
        df.to_sql('movies', conn, if_exists='replace', index=False)
        conn.close()
        print(f"已成功將資料寫入 SQLite 資料庫表 (Table: movies) 檔案: {db_path}")
    except Exception as e:
        print(f"寫入 SQLite 資料庫時發生錯誤: {e}")

if __name__ == "__main__":
    main()