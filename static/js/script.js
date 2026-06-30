let allMovies = [];

    // 當頁面載入時，發送 API 請求獲取電影資料
    document.addEventListener("DOMContentLoaded", () => {
      fetchMovies();
      
      // 綁定搜尋輸入監聽器
      document.getElementById("searchInput").addEventListener("input", filterMovies);
      
      // 關閉 Modal
      document.getElementById("closeModal").addEventListener("click", toggleModal);
      document.getElementById("modalOverlay").addEventListener("click", (e) => {
        if(e.target === document.getElementById("modalOverlay")) toggleModal();
      });

      // 聊天視窗控制
      const chatTrigger = document.getElementById("chatTrigger");
      const chatWindow = document.getElementById("chatWindow");
      const chatCloseBtn = document.getElementById("chatCloseBtn");
      const chatInput = document.getElementById("chatInput");
      const chatSendBtn = document.getElementById("chatSendBtn");

      chatTrigger.addEventListener("click", () => {
        chatWindow.classList.toggle("active");
        if(chatWindow.classList.contains("active")) {
          chatInput.focus();
        }
      });

      chatCloseBtn.addEventListener("click", () => {
        chatWindow.classList.remove("active");
      });

      chatSendBtn.addEventListener("click", sendChatMessage);
      chatInput.addEventListener("keypress", (e) => {
        if(e.key === "Enter") {
          sendChatMessage();
        }
      });
    });

    // 請求電影 API
    function fetchMovies() {
      fetch("/api/movies")
        .then(response => response.json())
        .then(data => {
          allMovies = data;
          calculateStats(allMovies);
          renderMovies(allMovies);
        })
        .catch(err => {
          console.error("無法取得電影資料:", err);
          document.getElementById("moviesGrid").innerHTML = `
            <div class="empty-state">❌ 無法連線至 API 獲取資料，請確認後端是否正常運作。</div>
          `;
        });
    }

    // 計算並呈現統計數據
    function calculateStats(movies) {
      if (movies.length === 0) return;
      
      document.getElementById("statCount").innerText = `${movies.length} 部`;
      
      const scores = movies.map(m => m.評分).filter(s => s != null);
      const avg = scores.reduce((sum, s) => sum + s, 0) / scores.length;
      document.getElementById("statAvg").innerText = `${avg.toFixed(1)} ★`;
      
      // 找出評分最高的電影
      let topMovie = movies[0];
      for (let m of movies) {
        if (m.評分 > topMovie.評分) {
          topMovie = m;
        }
      }
      document.getElementById("statTop").innerText = topMovie.中文名稱;
    }

    // 渲染電影卡片
    function renderMovies(movies) {
      const grid = document.getElementById("moviesGrid");
      grid.innerHTML = "";
      
      if (movies.length === 0) {
        grid.innerHTML = `<div class="empty-state">🔍 沒有找到符合條件的電影。</div>`;
        return;
      }
      
      movies.forEach(m => {
        // 分割標籤
        const genres = m.類型 ? m.類型.split(", ") : [];
        const genreHTML = genres.map(g => `<span class="genre-tag">${g}</span>`).join("");
        
        // 組合片長和國家
        const durationText = m["片長(分鐘)"] ? `${m["片長(分鐘)"]} 分鐘` : "未知";
        const regionText = m["國家地區"] || "未知";
        
        const card = document.createElement("div");
        card.className = "movie-card";
        card.innerHTML = `
          <div class="movie-poster-wrapper">
            <span class="movie-badge">${m.編號}</span>
            <img src="/posters/${m.編號}.jpg" alt="${m.中文名稱}" onerror="this.src='https://placehold.co/140x220/1e222b/ffffff?text=Poster'">
          </div>
          <div class="movie-info">
            <div class="movie-header">
              <h2 class="movie-title-cn" title="${m.中文名稱}">${m.中文名稱}</h2>
              <div class="movie-title-en" title="${m.英文名稱}">${m.英文名稱}</div>
              
              <div class="rating-row">
                <span class="star-icon">★</span>
                <span class="movie-score">${m.評分.toFixed(1)}</span>
              </div>
              
              <div class="movie-genres">
                ${genreHTML}
              </div>
            </div>
            
            <div class="movie-details">
              <div class="detail-item">
                <span>📍</span>
                <span>${regionText} / ${durationText}</span>
              </div>
              <div class="detail-item">
                <span>📅</span>
                <span>${m.上映日期 || "未知"} 上映</span>
              </div>
            </div>
            
            <button class="json-btn" onclick='showJson(${JSON.stringify(m).replace(/'/g, "&apos;")})'>
              <span>{ }</span>
              <span>檢視 JSON</span>
            </button>
          </div>
        `;
        grid.appendChild(card);
      });
    }

    // 搜尋過濾功能
    function filterMovies() {
      const query = document.getElementById("searchInput").value.toLowerCase().trim();
      const filtered = allMovies.filter(m => {
        const titleCn = m.中文名稱 ? m.中文名稱.toLowerCase() : "";
        const titleEn = m.英文名稱 ? m.英文名稱.toLowerCase() : "";
        const type = m.類型 ? m.類型.toLowerCase() : "";
        return titleCn.includes(query) || titleEn.includes(query) || type.includes(query);
      });
      renderMovies(filtered);
    }

    // 顯示 JSON Modal
    function showJson(movie) {
      document.getElementById("jsonDisplay").textContent = JSON.stringify(movie, null, 2);
      document.getElementById("modalTitle").innerText = `${movie.中文名稱} - API 回傳內容`;
      toggleModal();
    }

    function toggleModal() {
      document.getElementById("modalOverlay").classList.toggle("active");
    }

    // 傳送聊天訊息與處理回覆
    function sendChatMessage() {
      const chatInput = document.getElementById("chatInput");
      const text = chatInput.value.trim();
      if (!text) return;

      chatInput.value = "";
      
      // 1. 新增使用者訊息
      appendMessage("user", text);

      // 2. 新增打字中狀態
      const typingId = appendTypingIndicator();

      // 3. 向 API 發送請求
      fetch("/api/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({ message: text })
      })
      .then(res => res.json())
      .then(data => {
        removeTypingIndicator(typingId);
        // 將 markdown 的粗體轉化為 HTML <strong>
        const replyHTML = formatBotReply(data.reply);
        appendMessage("bot", replyHTML, true);
      })
      .catch(err => {
        removeTypingIndicator(typingId);
        console.error("Chat API 請求失敗:", err);
        appendMessage("bot", "⚠️ 抱歉，暫時無法取得服務回覆，請檢查後端連線。");
      });
    }

    function appendMessage(sender, content, isHTML = false) {
      const chatMessages = document.getElementById("chatMessages");
      const msgDiv = document.createElement("div");
      msgDiv.className = `message ${sender}`;
      
      if (isHTML) {
        msgDiv.innerHTML = content;
      } else {
        msgDiv.textContent = content;
      }
      
      chatMessages.appendChild(msgDiv);
      chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function appendTypingIndicator() {
      const chatMessages = document.getElementById("chatMessages");
      const id = "typing-" + Date.now();
      const indicatorDiv = document.createElement("div");
      indicatorDiv.className = "message bot";
      indicatorDiv.id = id;
      indicatorDiv.innerHTML = `
        <div class="typing-indicator">
          <div class="typing-dot"></div>
          <div class="typing-dot"></div>
          <div class="typing-dot"></div>
        </div>
      `;
      chatMessages.appendChild(indicatorDiv);
      chatMessages.scrollTop = chatMessages.scrollHeight;
      return id;
    }

    function removeTypingIndicator(id) {
      const el = document.getElementById(id);
      if (el) el.remove();
    }

    // 格式化 Bot 的 Markdown 風格回覆成 HTML
    function formatBotReply(text) {
      // 處理 **粗體** 轉換為 <strong>
      let formatted = text.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
      return formatted;
    }