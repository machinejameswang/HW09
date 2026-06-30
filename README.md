# HW11 — 電影資料網頁爬蟲與多格式表格整合輸出

本專案為 **HW11** 開發任務，針對電影資訊網站 `https://ssr1.scrape.center/page/1` 進行網頁資料抓取，將取得的電影資料進行清洗與結構化，並整合成多種格式的表格輸出（包含 CSV、SQLite、Excel 活頁簿，以及動態生成的 Markdown 說明文件）。

---

## 📊 熱門電影資料表 (已嵌入原始海報)

| 編號 | 電影海報 | 電影名稱 | 評分 | 類型 | 國家地區 / 片長 | 上映日期 |
| :---: | :---: | :--- | :---: | :--- | :--- | :---: |
| 1 | <img src="posters/1.jpg" width="80" alt="霸王别姬"> | **霸王别姬**<br>Farewell My Concubine | ⭐ 9.5 | 剧情, 爱情 | 中国内地、中国香港 / 171 分鐘 | 1993-07-26 |
| 2 | <img src="posters/2.jpg" width="80" alt="这个杀手不太冷"> | **这个杀手不太冷**<br>Léon | ⭐ 9.5 | 剧情, 动作, 犯罪 | 法国 / 110 分鐘 | 1994-09-14 |
| 3 | <img src="posters/3.jpg" width="80" alt="肖申克的救赎"> | **肖申克的救赎**<br>The Shawshank Redemption | ⭐ 9.5 | 剧情, 犯罪 | 美国 / 142 分鐘 | 1994-09-10 |
| 4 | <img src="posters/4.jpg" width="80" alt="泰坦尼克号"> | **泰坦尼克号**<br>Titanic | ⭐ 9.5 | 剧情, 爱情, 灾难 | 美国 / 194 分鐘 | 1998-04-03 |
| 5 | <img src="posters/5.jpg" width="80" alt="罗马假日"> | **罗马假日**<br>Roman Holiday | ⭐ 9.5 | 剧情, 喜剧, 爱情 | 美国 / 118 分鐘 | 1953-08-20 |
| 6 | <img src="posters/6.jpg" width="80" alt="唐伯虎点秋香"> | **唐伯虎点秋香**<br>Flirting Scholar | ⭐ 9.5 | 喜剧, 爱情, 古装 | 中国香港 / 102 分鐘 | 1993-07-01 |
| 7 | <img src="posters/7.jpg" width="80" alt="乱世佳人"> | **乱世佳人**<br>Gone with the Wind | ⭐ 9.5 | 剧情, 爱情, 历史, 战争 | 美国 / 238 分鐘 | 1939-12-15 |
| 8 | <img src="posters/8.jpg" width="80" alt="喜剧之王"> | **喜剧之王**<br>The King of Comedy | ⭐ 9.5 | 剧情, 喜剧, 爱情 | 中国香港 / 85 分鐘 | 1999-02-13 |
| 9 | <img src="posters/9.jpg" width="80" alt="楚门的世界"> | **楚门的世界**<br>The Truman Show | ⭐ 9.0 | 剧情, 科幻 | 美国 / 103 分鐘 | 未知 |
| 10 | <img src="posters/10.jpg" width="80" alt="狮子王"> | **狮子王**<br>The Lion King | ⭐ 9.0 | 动画, 歌舞, 冒险 | 美国 / 89 分鐘 | 1995-07-15 |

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
