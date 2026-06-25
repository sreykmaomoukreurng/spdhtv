"""
Check all channel links — decrypt and test HTTP reachability.
"""
import json
import base64
import urllib.request
import urllib.error
import concurrent.futures
import sys
import io

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# XOR decrypt (same logic as build_ui.py / index.html)
def decrypt_url(encoded):
    if not encoded:
        return encoded
    try:
        key = "SPHDTV_SECURE"
        decoded = base64.b64decode(encoded).decode('utf-8', errors='replace')
        result = ""
        for i, c in enumerate(decoded):
            result += chr(ord(c) ^ ord(key[i % len(key)]))
        return result
    except Exception as e:
        return f"DECRYPT_ERROR: {e}"

# Load channel data
with open("pdtvhd_channels.json", "r", encoding="utf-8") as f:
    channels = json.load(f)

# Test a single URL
def test_url(name, url):
    if not url:
        return (name, url, "EMPTY_URL", None)
    
    try:
        req = urllib.request.Request(url)
        req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36")
        req.add_header("Referer", "https://x.com/")
        with urllib.request.urlopen(req, timeout=10) as resp:
            status = resp.status
            ct = resp.headers.get("Content-Type", "unknown")
            data = resp.read(512)
            return (name, url, "OK", f"HTTP {status}, Content-Type: {ct}, got {len(data)} bytes")
    except urllib.error.HTTPError as e:
        return (name, url, "HTTP_ERROR", f"HTTP {e.code}: {e.reason}")
    except urllib.error.URLError as e:
        return (name, url, "URL_ERROR", str(e.reason))
    except Exception as e:
        return (name, url, "ERROR", str(e))

print("=" * 100)
print("SPHDTV Channel Link Checker")
print("=" * 100)

movie_keywords = ['movie', 'film', 'cinema', 'hbo', 'axn', 'fox news', 'netflix kh', 'a24', 'dth film', 'rock action', 'rock entertainment', 'cinesony', 'atvclassic', 'star movie', 'comedy', 'sastra', 'chinese film', 'chinese drama', 'korean drama', 'khmer dub']

print(f"\nTotal channels in pdtvhd_channels.json: {len(channels)}\n")

# Test ALL URLs concurrently
test_items = [(ch.get("name", "").strip(), ch.get("url", "").strip()) for ch in channels]

print("Testing all channel URLs (this may take a moment)...\n")

with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
    futures = {executor.submit(test_url, name, url): (name, url) for name, url in test_items}
    results = []
    for future in concurrent.futures.as_completed(futures):
        results.append(future.result())

# Sort by name
results.sort(key=lambda x: x[0])

# Categorize
ok_results = [(n, u, s, d) for n, u, s, d in results if s == "OK"]
fail_results = [(n, u, s, d) for n, u, s, d in results if s not in ("OK", "EMPTY_URL")]
empty_results = [(n, u, s, d) for n, u, s, d in results if s == "EMPTY_URL"]

# Print WORKING channels
print("=" * 100)
print(f"WORKING CHANNELS ({len(ok_results)})")
print("=" * 100)
for name, url, status, detail in ok_results:
    print(f"  [OK] {name:<30} {detail}")

# Print BROKEN channels
print("\n" + "=" * 100)
print(f"BROKEN CHANNELS ({len(fail_results)})")
print("=" * 100)
for name, url, status, detail in fail_results:
    print(f"  [FAIL] {name:<30} {status}: {detail}")
    print(f"         URL: {url[:100]}")

# Print EMPTY channels
if empty_results:
    print(f"\n  EMPTY URL channels: {len(empty_results)}")

# Summary
print("\n" + "=" * 100)
print(f"SUMMARY: {len(ok_results)} working | {len(fail_results)} broken | {len(empty_results)} empty | {len(results)} total")
print("=" * 100)

# Movie-specific breakdown
print("\n" + "=" * 100)
print("MOVIE/ENTERTAINMENT CHANNELS DETAIL")
print("=" * 100)

for name, url, status, detail in results:
    lower = name.lower()
    if any(kw in lower for kw in movie_keywords):
        prefix = "[OK]  " if status == "OK" else "[FAIL]"
        print(f"\n  {prefix} {name}")
        print(f"         Status: {status}")
        print(f"         Detail: {detail}")
        print(f"         URL: {url[:120]}")

# Group broken channels by domain to identify patterns
print("\n" + "=" * 100)
print("BROKEN CHANNELS GROUPED BY DOMAIN")
print("=" * 100)

from urllib.parse import urlparse
domain_fails = {}
for name, url, status, detail in fail_results:
    try:
        domain = urlparse(url).netloc
    except:
        domain = "unknown"
    if domain not in domain_fails:
        domain_fails[domain] = []
    domain_fails[domain].append((name, status, detail))

for domain, fails in sorted(domain_fails.items(), key=lambda x: -len(x[1])):
    print(f"\n  {domain} ({len(fails)} broken):")
    for name, status, detail in fails:
        print(f"    - {name}: {detail}")
