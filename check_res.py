import urllib.request
import re
import json

with open("index.html", "r", encoding="utf-8") as f:
    html = f.read()
    
# Extract the first channel's URL from the ALL_CHANNELS json-like array
match = re.search(r'url:\s*[\'"](.*?\.m3u8.*?)[\'"]', html)
if match:
    url = match.group(1)
    print("Fetching URL:", url)
    
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req) as response:
            content = response.read().decode('utf-8')
            print("--- M3U8 Content ---")
            print(content)
            
            # See if we can find RESOLUTION tags
            if "RESOLUTION=" in content:
                print("--- Found Resolutions ---")
                res_matches = re.findall(r'RESOLUTION=(\d+x\d+)', content)
                for r in res_matches:
                    print(r)
            else:
                print("No adaptive resolution variants found. This might be a single-quality stream.")
    except Exception as e:
        print("Error fetching:", e)
else:
    print("No URL found in index.html")
