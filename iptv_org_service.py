import urllib.request
import json
import os

CACHE_FILE = "iptv_cache.json"

def get_iptv_org_channels():
    # Load from cache if available
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print("Cache read error:", e)

    print("Fetching iptv-org channels list (this may take a moment)...")
    try:
        # Fetch channels
        req = urllib.request.Request("https://iptv-org.github.io/api/channels.json", headers={'User-Agent': 'Mozilla/5.0'})
        channels_raw = json.loads(urllib.request.urlopen(req, timeout=15).read())
        
        # Fetch streams
        req2 = urllib.request.Request("https://iptv-org.github.io/api/streams.json", headers={'User-Agent': 'Mozilla/5.0'})
        streams_raw = json.loads(urllib.request.urlopen(req2, timeout=15).read())
    except Exception as e:
        print("Failed to fetch iptv-org:", e)
        return {"data": []}

    # Map stream URL by channel ID
    stream_map = {}
    for s in streams_raw:
        if s.get("channel") and s.get("url"):
            # Only keep the first stream for simplicity
            if s["channel"] not in stream_map:
                stream_map[s["channel"]] = s["url"]

    filtered_channels = []
    sports_keywords = ["bein", "espn", "fox sport", "sky sport", "arena sport", "tnt sport", "bt sport", "super sport", "cbs sport", "nbc sport", "nba", "nfl", "mlb", "tennis channel", "willow", "stadium"]
    
    for c in channels_raw:
        ch_id = c.get("id")
        if not ch_id or ch_id not in stream_map:
            continue
            
        country = c.get("country", "")
        categories = c.get("categories", [])
        name = c.get("name", "")
        name_lower = name.lower()
        
        is_sports_channel = any(kw in name_lower for kw in sports_keywords)
        
        # Must be from major English-speaking country OR Cambodia (KH) OR be a matching sports channel
        if not is_sports_channel and country not in ["US", "GB", "CA", "AU", "NZ", "IE", "UK", "KH"]:
            continue
            
        # Prioritize movies, entertainment, sports, news, documentary, general
        valid_cats = ["movies", "entertainment", "sports", "news", "documentary", "general", "music"]
        if not is_sports_channel and country != "KH" and not any(x in categories for x in valid_cats) and len(categories) > 0:
            continue

        # Set priority: sports channels get priority 1 to appear at the top
        priority = 1 if is_sports_channel else 0

        # Create Yacine compatible format
        filtered_channels.append({
            "id": f"iptv_{ch_id}",
            "name": name,
            "logo": c.get("logo", ""),
            "is_hide": 0,
            "priority": priority,
            "_stream_url": stream_map[ch_id] # We keep this internal field to serve later
        })

    # Sort by priority first (highest priority at the top), then alphabetically by name
    filtered_channels.sort(key=lambda x: (-x["priority"], x["name"]))
    
    result = {"data": filtered_channels}
    
    # Cache it to disk
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False)
        
    return result

def get_iptv_stream(iptv_id):
    channels = get_iptv_org_channels().get("data", [])
    for c in channels:
        if c["id"] == iptv_id:
            return {
                "data": [{
                    "name": "1",
                    "url": c["_stream_url"],
                    "url_type": 1,
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                    "referer": ""
                }]
            }
    return {"data": []}
