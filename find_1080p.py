import urllib.request
import re
import json
import subprocess
import concurrent.futures
import sys

def check_channel(ch):
    name = ch.get('name', 'Unknown')
    url = ch.get('url', '')
    if not url:
        return name, None
        
    try:
        # Fetch M3U8
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            content = response.read().decode('utf-8')
            
        # If it's a master playlist, look for 1080
        if "RESOLUTION=" in content:
            if "1080" in content:
                return name, "Master Playlist (1080p available)"
            else:
                return name, "Master Playlist (No 1080p)"
                
        # Otherwise, extract the first .ts chunk URL
        ts_match = re.search(r'^(.*?\.ts.*?)$', content, re.MULTILINE)
        if not ts_match:
            return name, "No TS chunk found"
            
        ts_file = ts_match.group(1).strip()
        # Resolve relative URL if necessary
        if not ts_file.startswith('http'):
            base_url = url.rsplit('/', 1)[0]
            ts_url = f"{base_url}/{ts_file}"
        else:
            ts_url = ts_file
            
        # Probe using ffprobe
        cmd = [
            'ffprobe', '-v', 'error', 
            '-select_streams', 'v:0', 
            '-show_entries', 'stream=width,height', 
            '-of', 'csv=s=x:p=0', 
            ts_url
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        res = result.stdout.strip()
        if res:
            return name, res
        else:
            return name, "Unknown resolution"
            
    except Exception as e:
        return name, f"Error: {str(e)}"

# Extract channels
with open("index.html", "r", encoding="utf-8") as f:
    html = f.read()
    
# Extract all channel objects using regex to rebuild JSON
match = re.search(r'const ALL_CHANNELS = (\[.*?\]);', html, re.DOTALL)
if not match:
    print("Could not find ALL_CHANNELS array")
    sys.exit(1)

js_array = match.group(1)
# Convert JS object syntax to JSON
js_array = re.sub(r'(name|logo|url|cat):\s*', r'"\1": ', js_array)
js_array = js_array.replace("'", '"')
try:
    channels = json.loads(js_array)
except Exception as e:
    print("Error parsing channels:", e)
    sys.exit(1)

print(f"Checking {len(channels)} channels for 1080p streams. This will take a few seconds...")

hd_channels = []
with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
    future_to_ch = {executor.submit(check_channel, ch): ch for ch in channels}
    for future in concurrent.futures.as_completed(future_to_ch):
        name, res = future.result()
        if res and "1080" in res:
            print(f"[1080p] {name} -> {res}")
            hd_channels.append(name)
        elif res and "720" in res:
            pass # print(f"  [720p] {name} -> {res}")
        else:
            pass # print(f"  [Other] {name} -> {res}")

print("-" * 30)
print(f"Total 1080p channels found: {len(hd_channels)}")
if hd_channels:
    print(", ".join(hd_channels))
