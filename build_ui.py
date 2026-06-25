import json
import base64

with open("pdtvhd_channels.json", "r", encoding="utf-8") as f:
    channels_list = json.load(f)

# Encrypt URLs to prevent scraping
def obfuscate_url(url):
    if not url: return url
    key = "SPHDTV_SECURE"
    encrypted = "".join(chr(ord(c) ^ ord(key[i % len(key)])) for i, c in enumerate(url))
    return base64.b64encode(encrypted.encode('utf-8')).decode('utf-8')

for ch in channels_list:
    if ch.get('url'):
        ch['url'] = obfuscate_url(ch['url'])
        ch['isEncrypted'] = True

channels_js = "const ALL_CHANNELS = " + json.dumps(channels_list, indent=2, ensure_ascii=False) + ";"

new_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<title>SPHDTV · Cinematic Live TV</title>
<link rel="icon" type="image/png" href="favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/hls.js@latest"></script>
<style>
  :root {{
    --bg: #000000;
    --ui-bg: rgba(10, 15, 28, 0.85);
    --ui-bg-hover: rgba(15, 22, 40, 0.95);
    --border: rgba(255, 255, 255, 0.1);
    --accent: #00d4ff;
    --text: #ffffff;
    --muted: #8c9baf;
  }}

  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    font-family: 'Outfit', sans-serif;
    background: var(--bg);
    color: var(--text);
    overflow: hidden;
    width: 100vw;
    height: 100vh;
    /* Safe area support for notched phones */
    padding-top: env(safe-area-inset-top);
    padding-bottom: env(safe-area-inset-bottom);
    padding-left: env(safe-area-inset-left);
    padding-right: env(safe-area-inset-right);
  }}

  /* ── VIDEO CONTAINER ── */
  #video-container {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    z-index: 1;
    background: #000;
    display: flex;
    align-items: center;
    justify-content: center;
  }}

  #video-player {{
    width: 100%;
    height: 100%;
    object-fit: contain;
  }}

  .player-spinner {{
    position: absolute;
    width: 60px; height: 60px;
    border: 4px solid rgba(255,255,255,0.1);
    border-top-color: var(--accent);
    border-radius: 50%;
    animation: spin 1s linear infinite;
    display: none;
    z-index: 2;
  }}
  @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
  .player-spinner.show {{ display: block; }}

  .player-placeholder {{
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    z-index: 2;
    background: radial-gradient(circle at center, rgba(0, 212, 255, 0.05) 0%, #000 80%);
  }}
  .placeholder-logo {{
    font-size: 64px;
    font-weight: 800;
    letter-spacing: -2px;
    color: #fff;
    margin-bottom: 12px;
    animation: pulse-glow 3s ease-in-out infinite alternate;
  }}
  .placeholder-logo span {{ color: var(--accent); }}
  .placeholder-text {{
    color: var(--muted);
    font-size: 16px;
    font-weight: 400;
    letter-spacing: 1px;
    opacity: 0.7;
    text-align: center;
  }}
  @keyframes pulse-glow {{
    0% {{ text-shadow: 0 0 30px rgba(0, 212, 255, 0.2); transform: scale(1); }}
    100% {{ text-shadow: 0 0 60px rgba(0, 212, 255, 0.6); transform: scale(1.02); }}
  }}
  .player-placeholder.hidden {{ display: none; }}

  /* ── UI OVERLAY ── */
  #ui-layer {{
    position: absolute;
    inset: 0;
    z-index: 10;
    /* ALWAYS let clicks pass through the empty background to hit the video */
    pointer-events: none; 
    transition: opacity 0.4s ease-in-out;
  }}

  #ui-layer.active {{
    opacity: 1;
  }}

  #ui-layer.idle {{
    opacity: 0;
  }}

  /* Reactivate pointer events for the interactive menus */
  .top-bar, #playlist-sidebar {{
    pointer-events: auto;
  }}

  /* Top Bar */
  .top-bar {{
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 80px;
    padding: 0 40px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: linear-gradient(to bottom, rgba(0,0,0,0.9) 0%, transparent 100%);
  }}

  .logo {{
    font-size: 26px;
    font-weight: 800;
    letter-spacing: -0.5px;
    text-shadow: 0 2px 10px rgba(0,0,0,0.8);
  }}
  .logo span {{ color: var(--accent); }}

  .now-playing-info {{
    text-align: center;
    text-shadow: 0 2px 10px rgba(0,0,0,0.8);
    flex: 1;
    margin: 0 10px;
    min-width: 0; /* allows truncation */
  }}
  .now-playing-title {{ 
    font-size: 20px; 
    font-weight: 700; 
    white-space: nowrap; 
    overflow: hidden; 
    text-overflow: ellipsis;
  }}
  .now-playing-cat {{ 
    font-size: 13px; 
    color: var(--accent); 
    font-weight: 600; 
    text-transform: uppercase; 
    letter-spacing: 1px; 
  }}

  .top-controls {{
    display: flex;
    gap: 12px;
  }}

  .cc-btn, .toggle-playlist-btn {{
    background: rgba(255,255,255,0.1);
    border: 1px solid rgba(255,255,255,0.2);
    color: #fff;
    padding: 10px 20px;
    border-radius: 8px;
    font-family: inherit;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.2s;
    backdrop-filter: blur(5px);
    white-space: nowrap;
  }}
  .cc-btn:hover, .toggle-playlist-btn:hover {{
    background: rgba(255,255,255,0.2);
    border-color: #fff;
  }}
  
  .cc-btn {{
    font-weight: 800;
    padding: 10px 16px;
  }}
  .cc-btn.active {{
    background: var(--accent);
    border-color: var(--accent);
  }}
  .cc-btn.hidden {{
    display: none;
  }}

  /* Sidebar Playlist */
  #playlist-sidebar {{
    position: absolute;
    top: 0; right: 0; bottom: 0;
    width: 400px;
    max-width: 100vw;
    background: var(--ui-bg);
    backdrop-filter: blur(20px);
    border-left: 1px solid var(--border);
    transform: translateX(100%);
    transition: transform 0.4s cubic-bezier(0.2, 1, 0.3, 1);
    display: flex;
    flex-direction: column;
    box-shadow: -10px 0 30px rgba(0,0,0,0.5);
  }}

  #playlist-sidebar.open {{
    transform: translateX(0);
  }}

  .sidebar-header {{
    padding: 24px;
    border-bottom: 1px solid var(--border);
  }}

  .search-input {{
    width: 100%;
    background: rgba(0,0,0,0.4);
    border: 1px solid var(--border);
    color: #fff;
    padding: 14px 16px;
    border-radius: 8px;
    font-family: inherit;
    font-size: 15px;
    outline: none;
    transition: border-color 0.2s;
  }}
  .search-input:focus {{ border-color: var(--accent); }}

  .cat-tabs {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    padding: 16px 24px;
    border-bottom: 1px solid var(--border);
  }}

  .cat-tab {{
    background: transparent;
    border: 1px solid var(--border);
    color: var(--muted);
    padding: 8px 14px;
    border-radius: 20px;
    font-family: inherit;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
    transition: all 0.2s;
  }}
  .cat-tab:hover {{ background: rgba(255,255,255,0.05); color: #fff; }}
  .cat-tab.active {{ background: var(--accent); border-color: var(--accent); color: #000; }}

  .channels-list {{
    flex: 1;
    overflow-y: auto;
    padding: 16px;
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 12px;
    align-content: start;
  }}
  .channels-list::-webkit-scrollbar {{ width: 6px; }}
  .channels-list::-webkit-scrollbar-track {{ background: transparent; }}
  .channels-list::-webkit-scrollbar-thumb {{ background: rgba(255,255,255,0.2); border-radius: 3px; }}

  .ch-item {{
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    gap: 10px;
    padding: 16px 12px;
    border-radius: 12px;
    background: rgba(0,0,0,0.3);
    border: 1px solid rgba(255,255,255,0.05);
    cursor: pointer;
    transition: all 0.25s cubic-bezier(0.2, 1, 0.3, 1);
  }}
  .ch-item:hover {{ 
    background: rgba(255,255,255,0.05); 
    transform: translateY(-4px); 
    box-shadow: 0 10px 25px rgba(0,0,0,0.5); 
    border-color: rgba(255,255,255,0.15);
  }}
  .ch-item.active {{ 
    background: rgba(0, 212, 255, 0.1); 
    border-color: var(--accent); 
    box-shadow: 0 0 0 2px rgba(0, 212, 255, 0.3);
    transform: translateY(-2px);
  }}

  .ch-item-logo {{
    width: 56px;
    height: 56px;
    background: rgba(255,255,255,0.05);
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 8px;
    margin-bottom: 4px;
    box-shadow: inset 0 2px 10px rgba(0,0,0,0.2);
  }}
  .ch-item-logo img {{ max-width: 100%; max-height: 100%; object-fit: contain; filter: drop-shadow(0 2px 4px rgba(0,0,0,0.3)); }}

  .ch-item-info {{ width: 100%; }}
  .ch-item-name {{ font-size: 13px; font-weight: 700; color: #fff; line-height: 1.3; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; }}
  .ch-item-cat {{ font-size: 11px; color: var(--muted); margin-top: 6px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; }}
  .ch-item.active .ch-item-name {{ color: var(--accent); }}

  /* ── MOBILE FIRST MEDIA QUERIES ── */
  @media (max-width: 768px) {{
    .top-bar {{
      padding: 0 16px;
      height: 60px;
    }}
    .logo {{ font-size: 20px; }}
    .now-playing-title {{ font-size: 16px; }}
    .now-playing-cat {{ font-size: 10px; }}
    .toggle-playlist-btn {{
      padding: 8px 12px;
      font-size: 12px;
    }}
    
    /* Turn Sidebar into a Bottom Drawer */
    #playlist-sidebar {{
      top: auto;
      left: 0;
      width: 100vw;
      height: 75vh;
      border-left: none;
      border-top: 1px solid var(--border);
      transform: translateY(100%);
      box-shadow: 0 -10px 30px rgba(0,0,0,0.5);
      border-top-left-radius: 20px;
      border-top-right-radius: 20px;
    }}
    #playlist-sidebar.open {{
      transform: translateY(0);
    }}
    .placeholder-logo {{
      font-size: 42px;
    }}
    .placeholder-text {{
      font-size: 13px;
      padding: 0 30px;
    }}
  }}

</style>
</head>
<body>

  <!-- VIDEO PLAYER -->
  <div id="video-container">
    <div class="player-placeholder" id="placeholder">
      <div class="placeholder-logo">SPHD<span>TV</span></div>
      <div class="placeholder-text">Select a channel from the playlist to begin watching</div>
    </div>
    <div class="player-spinner" id="spinner"></div>
    <video id="video-player" controls autoplay playsinline></video>
  </div>

  <!-- UI OVERLAY -->
  <div id="ui-layer" class="active">
    
    <!-- Top Bar -->
    <nav class="top-bar">
      <div class="logo">SPHD<span>TV</span></div>
      
      <div class="now-playing-info">
        <div class="now-playing-title" id="now-title">Select a channel</div>
        <div class="now-playing-cat" id="now-cat"></div>
      </div>
      
      <div class="top-controls">
        <button class="cc-btn hidden" id="cc-btn" onclick="toggleCC()">CC</button>
        <button class="toggle-playlist-btn" onclick="togglePlaylist()">☰ Playlist</button>
      </div>
    </nav>

    <!-- Sidebar Playlist -->
    <aside id="playlist-sidebar" class="open">
      <div class="sidebar-header">
        <input type="text" class="search-input" id="search" placeholder="Search channels..." autocomplete="off">
      </div>
      
      <div class="cat-tabs" id="cat-tabs">
        <!-- Tabs generated by JS -->
      </div>
      
      <div class="channels-list" id="channels-list">
        <!-- Channels generated by JS -->
      </div>
    </aside>

  </div>

<script>
(function() {{
{channels_js}

const CAT_LABELS = {{
  khmer: 'Cambodian', sports: 'Sports', news: 'News',
  movies: 'Movies', chinese: 'Chinese', korean: 'Korean',
  vietnamese: 'Vietnamese', kids: 'Kids', music: 'Music',
  worldcup: 'World Cup 🏆'
}};

let hls = null;
let activeUrl = null;
let currentCat = 'all';
let searchQuery = '';

window.addEventListener('DOMContentLoaded', async () => {{
  // Keyword-based category assignment for original data
  ALL_CHANNELS.forEach(ch => {{
    if (!ch.cat) {{
      const lower = ch.name.toLowerCase();
      if (lower.includes('sport') || lower.includes('bein') || lower.includes('wwe') || lower.includes('golf') || lower.includes('tennis')) ch.cat = 'sports';
      else if (lower.includes('news') || lower.includes('cnn') || lower.includes('bbc') || lower.includes('bloomberg')) ch.cat = 'news';
      else if (lower.includes('movie') || lower.includes('film') || lower.includes('cinema') || lower.includes('hbo') || lower.includes('axn') || lower.includes('fox')) ch.cat = 'movies';
      else if (lower.includes('kid') || lower.includes('cartoon') || lower.includes('disney') || lower.includes('nick')) ch.cat = 'kids';
      else if (lower.includes('music') || lower.includes('mtv')) ch.cat = 'music';
      else if (lower.includes('cctv') || lower.includes('china')) ch.cat = 'chinese';
      else if (lower.includes('kpop') || lower.includes('sbs') || lower.includes('kbs') || lower.includes('mbc')) ch.cat = 'korean';
      else if (lower.includes('vtv') || lower.includes('viet')) ch.cat = 'vietnamese';
      else ch.cat = 'khmer'; 
    }}
  }});
  renderTabs();
  renderList();
  
  // Async fetch Yacine channels and FIFA Matches in background
  try {{
    const [beinRes, matchesRes] = await Promise.all([
      fetch('https://liveworldcup-production.up.railway.app/api/categories/4/channels'),
      fetch('https://liveworldcup-production.up.railway.app/api/matches/today')
    ]);
    
    const beinData = await beinRes.json();
    const yacineChannels = (beinData.data || [])
      .map(ch => ({{
        id: ch.id,
        name: ch.name || 'Unknown',
        url: ch.url || ch._stream_url || '',
        logo: ch.logo || 'https://upload.wikimedia.org/wikipedia/commons/1/1a/BeIN_Sports_Logo.svg',
        cat: 'worldcup',
        isYacine: true
      }})).filter(ch => ch.url || ch.id);
      
    const matchesData = await matchesRes.json();
    const fallbackId = '1424'; // beIN SPORTS 1
    
    let matchesList = matchesData.data || [];
    
    // Safety check: Fix FIFA API 'Live' bug by checking the actual date
    const now = new Date();
    // Filter out tournament bracket placeholders (e.g., C3, E1) because ESPN already provides the real matches separately!
    matchesList = matchesList.filter(m => {{
      const isPlaceholder = (team) => team && team.name && team.name.length <= 3 && /^[A-Z][0-9]$/i.test(team.name);
      return !isPlaceholder(m.team1) && !isPlaceholder(m.team2);
    }});

    matchesList = matchesList.map(m => {{
      if (m.status === 'in') {{
        const matchDate = new Date(m.date);
        if (matchDate > now) {{
          m.status = 'pre';
          m.clock = "Upcoming";
        }}
      }}
      
      // Rebuild the match name
      let scoreStr = m.score === 'None - None' ? '' : ` [${{m.score}}]`;
      m.name = `${{m.team1.name}} vs ${{m.team2.name}}${{scoreStr}}`;
      
      return m;
    }});
    
    // Sort matches: Live first, Upcoming next, Finished last
    matchesList.sort((a, b) => {{
        const order = {{ 'in': 1, 'pre': 2, 'post': 3 }};
        const statusA = order[a.status] || 4;
        const statusB = order[b.status] || 4;
        
        if (statusA !== statusB) return statusA - statusB;
        
        const timeA = new Date(a.date).getTime() || 0;
        const timeB = new Date(b.date).getTime() || 0;
        
        // If finished, show most recently finished first
        if (a.status === 'post') return timeB - timeA;
        // Otherwise, show soonest matches first
        return timeA - timeB;
    }});

    const matchChannels = matchesList.map(m => {{
      let statusText = m.clock || m.status;
      let displayName = `${{m.team1.name}} vs ${{m.team2.name}}`;
      
      if (m.status === 'in') displayName = `🔴 LIVE: ${{displayName}} [${{statusText}}]`;
      else if (m.status === 'pre') displayName = `📅 ${{displayName}} [${{new Date(m.date).toLocaleString([], {{weekday: 'short', month: 'short', day: 'numeric', hour: '2-digit', minute:'2-digit'}})}}]`;
      else displayName = `🏁 ${{displayName}} [${{m.score}}]`;

      return {{
        id: fallbackId,
        name: displayName,
        url: '',
        logo: m.team1.logo || 'https://a.espncdn.com/i/teamlogos/default-soccer.png',
        cat: 'worldcup',
        isYacine: true
      }};
    }});
      
    if (yacineChannels.length > 0 || matchChannels.length > 0) {{
      ALL_CHANNELS.push(...matchChannels, ...yacineChannels);
      renderTabs();
      renderList();
    }}
  }} catch (err) {{
    console.log("Yacine local server not running. Skipping World Cup channels.", err);
  }}

  // ─── AUTO HEALTH CHECK: hide dead channels ───
  checkChannelHealth();
  setInterval(checkChannelHealth, 300000); // re-check every 5 minutes
}});

const SERVER = 'https://liveworldcup-production.up.railway.app';
let deadChannelNames = new Set();

async function checkChannelHealth() {{
  try {{
    const res = await fetch(SERVER + '/api/channel-health');
    const data = await res.json();
    const workingNames = new Set(data.data || []);
    
    if (workingNames.size === 0) return; // server error, don't hide everything
    
    let removed = 0;
    for (let i = ALL_CHANNELS.length - 1; i >= 0; i--) {{
      const ch = ALL_CHANNELS[i];
      // Only check non-Yacine channels (Yacine streams are fetched on demand)
      if (!ch.isYacine && ch.url && !workingNames.has(ch.name)) {{
        deadChannelNames.add(ch.name);
        ALL_CHANNELS.splice(i, 1);
        removed++;
      }}
    }}
    if (removed > 0) {{
      console.log(`Health check: hidden ${{removed}} dead channels`);
      renderTabs();
      renderList();
    }}
  }} catch(e) {{
    console.log('Health check unavailable:', e);
  }}
}}

// Hide a single channel by name (called when playback fails)
function hideDeadChannel(channelName) {{
  if (!channelName || deadChannelNames.has(channelName)) return;
  deadChannelNames.add(channelName);
  for (let i = ALL_CHANNELS.length - 1; i >= 0; i--) {{
    if (ALL_CHANNELS[i].name === channelName) {{
      ALL_CHANNELS.splice(i, 1);
    }}
  }}
  renderTabs();
  renderList();
}}

// ─── UI IDLE FADE LOGIC ───
let idleTimeout = null;
const uiLayer = document.getElementById('ui-layer');

function resetIdleTimer() {{
  uiLayer.classList.remove('idle');
  uiLayer.classList.add('active');
  clearTimeout(idleTimeout);
  
  idleTimeout = setTimeout(() => {{
    if (activeUrl) {{
      uiLayer.classList.remove('active');
      uiLayer.classList.add('idle');
      document.getElementById('playlist-sidebar').classList.remove('open');
    }}
  }}, 3500);
}}

// Event listeners
window.addEventListener('mousemove', resetIdleTimer);
window.addEventListener('touchstart', resetIdleTimer);
window.addEventListener('keydown', resetIdleTimer);

window.addEventListener('click', (e) => {{
  // If click is outside the interactive UI elements (i.e. on the video player)
  if (!e.target.closest('.top-bar') && !e.target.closest('#playlist-sidebar')) {{
    // If the UI is currently awake, immediately hide it
    if (uiLayer.classList.contains('active')) {{
      uiLayer.classList.remove('active');
      uiLayer.classList.add('idle');
      document.getElementById('playlist-sidebar').classList.remove('open');
      clearTimeout(idleTimeout);
    }} else {{
      // If the UI is hidden, clicking the video wakes it up
      resetIdleTimer();
    }}
  }} else {{
    // Clicked on the UI itself, keep awake
    resetIdleTimer();
  }}
}});

// ─── PLAYLIST TOGGLE ───
function togglePlaylist() {{
  const sidebar = document.getElementById('playlist-sidebar');
  sidebar.classList.toggle('open');
  resetIdleTimer();
}}

// ─── RENDER TABS ───
function renderTabs() {{
  const tabsCont = document.getElementById('cat-tabs');
  let cats = new Set();
  ALL_CHANNELS.forEach(ch => cats.add(ch.cat));
  
  let html = `<button class="cat-tab ${{currentCat === 'all' ? 'active':''}}" onclick="setCat('all', event)">All</button>`;
  for(let c of cats) {{
    const label = CAT_LABELS[c] || c;
    html += `<button class="cat-tab ${{currentCat === c ? 'active':''}}" onclick="setCat('${{c}}', event)">${{label}}</button>`;
  }}
  tabsCont.innerHTML = html;
}}

function setCat(cat, e) {{
  if (e) e.stopPropagation();
  currentCat = cat;
  renderTabs();
  renderList();
}}

// ─── RENDER LIST ───
document.getElementById('search').addEventListener('input', (e) => {{
  searchQuery = e.target.value.toLowerCase();
  renderList();
}});

function renderList() {{
  const listCont = document.getElementById('channels-list');
  let filtered = ALL_CHANNELS;
  
  if (currentCat !== 'all') {{
    filtered = filtered.filter(ch => ch.cat === currentCat);
  }}
  
  if (searchQuery) {{
    filtered = filtered.filter(ch => 
      ch.name.toLowerCase().includes(searchQuery) || 
      (CAT_LABELS[ch.cat]||'').toLowerCase().includes(searchQuery)
    );
  }}
  
  if (filtered.length === 0) {{
    listCont.innerHTML = '<div style="color:var(--muted); text-align:center; padding: 20px;">No channels found.</div>';
    return;
  }}
  
  listCont.innerHTML = filtered.map(ch => {{
    const isActive = ch.url === activeUrl;
    const catName = CAT_LABELS[ch.cat] || ch.cat;
    const idStr = btoa(unescape(encodeURIComponent(ch.url))).replace(/[/+=]/g, '');
    
    return `
      <div class="ch-item card-${{idStr}} ${{isActive ? 'active' : ''}}" onclick="playChannel('${{encodeURIComponent(JSON.stringify(ch))}}')">
        <div class="ch-item-logo">
          <img src="${{ch.logo}}" loading="lazy" onerror="this.src='data:image/svg+xml,<svg xmlns=\\'http://www.w3.org/2000/svg\\' viewBox=\\'0 0 40 40\\'><rect fill=\\'transparent\\' width=\\'40\\' height=\\'40\\' rx=\\'6\\'/><text y=\\'26\\' x=\\'20\\' text-anchor=\\'middle\\' fill=\\'%238c9baf\\' font-size=\\'18\\'>📺</text></svg>'">
        </div>
        <div class="ch-item-info">
          <div class="ch-item-name">${{ch.name}}</div>
          <div class="ch-item-cat">${{catName}}</div>
        </div>
      </div>
    `;
  }}).join('');
}}

// ─── PLAYBACK ───
function decryptUrl(encoded) {{
  if (!encoded) return encoded;
  try {{
    const key = "SPHDTV_SECURE";
    const decoded = atob(encoded);
    let result = "";
    for (let i = 0; i < decoded.length; i++) {{
      result += String.fromCharCode(decoded.charCodeAt(i) ^ key.charCodeAt(i % key.length));
    }}
    return result;
  }} catch(e) {{
    return encoded;
  }}
}}

async function playChannel(chJsonStr) {{
  const ch = JSON.parse(decodeURIComponent(chJsonStr));
  
  if (ch.isEncrypted && ch.url) {{
    ch.url = decryptUrl(ch.url);
  }}
  if (ch.isYacine) {{
    try {{
      const res = await fetch(`https://liveworldcup-production.up.railway.app/api/channel/${{ch.id}}`);
      const data = await res.json();
      if (data.data && data.data.length > 0) {{
        ch.url = data.data[0].url;
      }} else {{
        alert("Stream currently unavailable.");
        document.getElementById('now-title').textContent = "Select a channel";
        return;
      }}
    }} catch(e) {{
      alert("Failed to fetch stream.");
      document.getElementById('now-title').textContent = "Select a channel";
      return;
    }}
  }}
  
  activeUrl = ch.url;
  
  document.getElementById('placeholder').classList.add('hidden');
  document.getElementById('now-title').textContent = ch.name;
  document.getElementById('now-cat').textContent = CAT_LABELS[ch.cat] || ch.cat;
  document.title = `${{ch.name}} · SPHDTV`;
  
  document.querySelectorAll('.ch-item').forEach(el => el.classList.remove('active'));
  const idStr = btoa(unescape(encodeURIComponent(activeUrl))).replace(/[/+=]/g, '');
  document.querySelectorAll(`.card-${{idStr}}`).forEach(el => el.classList.add('active'));
  
  document.getElementById('playlist-sidebar').classList.remove('open');
  resetIdleTimer();
  
  const video = document.getElementById('video-player');
  const ccBtn = document.getElementById('cc-btn');
  ccBtn.classList.add('hidden');
  ccBtn.classList.remove('active');
  document.getElementById('spinner').classList.add('show');
  
  // Listen for late-arriving embedded CEA-608 captions
  if (video.textTracks) {{
    video.textTracks.onaddtrack = function() {{
      if (video.textTracks.length > 0) {{
        ccBtn.classList.remove('hidden');
      }}
    }};
  }}
  
  if (hls) {{ hls.destroy(); hls = null; }}
  
  let finalUrl = ch.url;
  if (ch.isYacine) {{
    finalUrl = `https://liveworldcup-production.up.railway.app/proxy/stream?url=${{encodeURIComponent(ch.url)}}`;
  }}
  
  if (Hls.isSupported()) {{
    hls = new Hls({{ 
      enableWorker: true,
      lowLatencyMode: true,
      maxBufferLength: 15,
      maxMaxBufferLength: 30,
      liveSyncDurationCount: 3
    }});
    hls.loadSource(finalUrl);
    hls.attachMedia(video);
    hls.on(Hls.Events.MANIFEST_PARSED, () => {{
      document.getElementById('spinner').classList.remove('show');
      video.play().catch(() => {{}});
    }});
    hls.on(Hls.Events.ERROR, (event, data) => {{
      if (data.fatal) {{
        document.getElementById('spinner').classList.remove('show');
        console.error('HLS error', data);
        // Auto-hide this dead channel from the list
        hideDeadChannel(ch.name);
        document.getElementById('now-title').textContent = 'Stream unavailable';
        document.getElementById('now-cat').textContent = '';
      }}
    }});
    hls.on(Hls.Events.SUBTITLE_TRACKS_UPDATED, function() {{
      if (hls.subtitleTracks && hls.subtitleTracks.length > 0) {{
        ccBtn.classList.remove('hidden');
        hls.subtitleTrack = -1; // default off
        ccBtn.classList.remove('active');
      }}
    }});
  }} else if (video.canPlayType('application/vnd.apple.mpegurl')) {{
    video.src = finalUrl;
    video.addEventListener('loadedmetadata', () => {{
      document.getElementById('spinner').classList.remove('show');
      if (video.textTracks && video.textTracks.length > 0) {{
        ccBtn.classList.remove('hidden');
        video.textTracks[0].mode = 'hidden';
      }}
    }}, {{ once: true }});
    video.play().catch(() => {{}});
  }} else {{
    document.getElementById('spinner').classList.remove('show');
  }}
}}

// ─── TOGGLE CC ───
function toggleCC() {{
  const btn = document.getElementById('cc-btn');
  const video = document.getElementById('video-player');
  resetIdleTimer();
  
  if (hls) {{
    if (hls.subtitleTracks && hls.subtitleTracks.length > 0) {{
      if (hls.subtitleTrack === -1) {{
        hls.subtitleTrack = 0; // enable first track
        btn.classList.add('active');
      }} else {{
        hls.subtitleTrack = -1; // disable
        btn.classList.remove('active');
      }}
    }}
  }} else if (video.textTracks && video.textTracks.length > 0) {{
    const track = video.textTracks[0];
    if (track.mode === 'showing') {{
      track.mode = 'hidden';
      btn.classList.remove('active');
    }} else {{
      track.mode = 'showing';
      btn.classList.add('active');
    }}
  }}
}}

// Init
renderTabs();
renderList();
resetIdleTimer();

// Expose functions
window.toggleCC = toggleCC;
window.togglePlaylist = togglePlaylist;
window.setCat = setCat;
window.playChannel = playChannel;

}})(); // END OF IIFE

// ─── ANTI-THEFT SHIELD ───
document.addEventListener('contextmenu', event => event.preventDefault());
document.addEventListener('keydown', (e) => {{
    if (e.key === 'F12' || 
       (e.ctrlKey && e.shiftKey && (e.key === 'I' || e.key === 'J' || e.key === 'C')) || 
       (e.ctrlKey && e.key === 'U')) {{
        e.preventDefault();
        return false;
    }}
}});
setInterval(function() {{
    (function() {{ return false; }}['constructor']('debugger')['call']());
}}, 500);

</script>
</body>
</html>
"""

with open("index.html", "w", encoding="utf-8") as f:
    f.write(new_html)

print("Immersive UI Redesign with Mobile First update complete!")
