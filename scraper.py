import re
import json
import os
import urllib.request

URL = "https://www.pdtvhd.com"

# Always save output files next to this script (World Cup workspace)
WORKSPACE = os.path.dirname(os.path.abspath(__file__))

def fetch_html(url):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            )
        }
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_channels(html):
    """Extract channels by directly matching each { n:..., u:..., l:... } object."""
    # Find the channels array block
    match = re.search(r"const\s+channels\s*=\s*\[(.*?)\];", html, re.DOTALL)
    if not match:
        raise ValueError("Could not find 'channels' array in page source.")

    raw = match.group(1)

    # Remove JS block comments /* ... */
    raw = re.sub(r"/\*.*?\*/", "", raw, flags=re.DOTALL)

    # Match each field individually using a quoted-string pattern
    # Handles:  "value"  or  'value'
    str_pat = r"""(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)')"""

    channels = []
    # Find every { ... } object block
    for obj in re.finditer(r"\{([^}]*)\}", raw, re.DOTALL):
        body = obj.group(1)
        def get_field(key):
            m = re.search(
                rf"""\b{key}\s*:\s*{str_pat}""", body
            )
            if m:
                return m.group(1) if m.group(1) is not None else m.group(2)
            return ""

        n = get_field("n")
        u = get_field("u")
        l = get_field("l")

        if u:  # only keep entries that have a stream URL
            channels.append({"n": n, "u": u, "l": l})

    return channels


def save_m3u(channels, filepath=None):
    if filepath is None:
        filepath = os.path.join(WORKSPACE, "pdtvhd_channels.m3u")
    """Save channels as an M3U playlist file."""
    lines = ["#EXTM3U\n"]
    for ch in channels:
        name = ch.get("n", "").strip()
        url  = ch.get("u", "").strip()
        logo = ch.get("l", "").strip()
        if url:
            lines.append(f'#EXTINF:-1 tvg-logo="{logo}",{name}\n')
            lines.append(f"{url}\n")
    with open(filepath, "w", encoding="utf-8") as f:
        f.writelines(lines)
    print(f"  Saved M3U playlist → {filepath}")


def save_json(channels, filepath=None):
    if filepath is None:
        filepath = os.path.join(WORKSPACE, "pdtvhd_channels.json")
    """Save channels as a clean JSON file."""
    clean = [
        {"name": ch.get("n", "").strip(),
         "url":  ch.get("u", "").strip(),
         "logo": ch.get("l", "").strip()}
        for ch in channels
    ]
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(clean, f, ensure_ascii=False, indent=2)
    print(f"  Saved JSON data    → {filepath}")


def main():
    print(f"Fetching {URL} ...")
    html = fetch_html(URL)
    print("  Page fetched OK.")

    channels = parse_channels(html)
    print(f"  Found {len(channels)} channels.\n")

    # Print table to console
    print(f"{'#':<4} {'Name':<25} {'Stream URL'}")
    print("-" * 90)
    for i, ch in enumerate(channels, 1):
        name = ch.get("n", "").strip()
        url  = ch.get("u", "").strip()
        # Safe print for Windows consoles that don't support all Unicode chars
        line = f"{i:<4} {name:<25} {url}"
        print(line.encode("utf-8", errors="replace").decode("utf-8", errors="replace"))

    print()
    save_json(channels)
    save_m3u(channels)
    print("\nDone!")


if __name__ == "__main__":
    main()
