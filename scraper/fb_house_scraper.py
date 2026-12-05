#!/usr/bin/env python3
"""
Local Facebook House Photo Scraper (Playwright)
-----------------------------------------------
Searches Facebook posts (or Google -> Facebook) for a house address or listing URL,
downloads high-res photos, and generates a local dark-mode gallery.html carousel.
"""

import argparse
import hashlib
import html
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote_plus, urlparse

import requests
from playwright.sync_api import sync_playwright

PROFILE_DIR = Path.home() / ".cache" / "rlp-fb-scraper" / "profile"


def extract_address(raw: str) -> str:
    raw = raw.strip()
    if not re.match(r"^https?://", raw, re.I):
        return raw

    u = urlparse(raw)
    host = u.netloc.lower()
    parts = [p for p in u.path.split("/") if p]

    if "royallepage.ca" in host and "property" in parts:
        idx = parts.index("property")
        if len(parts) >= idx + 4:
            city = parts[idx + 2].split("-")[0]
            street = parts[idx + 3].replace("-", " ")
            return f"{street}, {city}".title()

    if "remax-quebec.com" in host and parts:
        slug = parts[-2] if parts[-1] == "payload.js" else parts[-1]
        cleaned = re.sub(r"-\d{7,8}$", "", slug).replace("-", " ")
        return cleaned.title()

    if ("remax-direct.com" in host or "remaxvision.ca" in host) and len(parts) >= 4:
        for i, p in enumerate(parts):
            if "proprietes" in p and len(parts) >= i + 3:
                city = parts[i + 1].split("-")[0]
                street = parts[i + 2].replace("-", " ")
                return f"{street}, {city}".title()

    for p in parts:
        if re.match(r"^\d+[a-z]?-[a-z]", p, re.I):
            return re.sub(r"-\d{6,}$", "", p).replace("-", " ").title()

    return raw


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "_", text).strip("_").lower()
    return s[:60] or "house_photos"


def collect_fb_images(page, min_size: int = 350) -> list[str]:
    """Extract high-res scontent image URLs currently loaded in the DOM."""
    urls = page.evaluate(
        """(minSize) => {
            const imgs = Array.from(document.querySelectorAll('img'));
            const out = new Set();
            for (const img of imgs) {
                const src = img.currentSrc || img.src || '';
                if (!src.includes('fbcdn.net') && !src.includes('scontent')) continue;
                const w = img.naturalWidth || img.width || 0;
                const h = img.naturalHeight || img.height || 0;
                if (w >= minSize || h >= minSize) {
                    out.add(src);
                }
            }
            return Array.from(out);
        }""",
        min_size,
    )
    return urls


def search_facebook_direct(page, address: str, scrolls: int, min_size: int) -> list[str]:
    url = f"https://www.facebook.com/search/posts/?q={quote_plus(address)}"
    print(f"[*] Opening Facebook Posts search: {url}")
    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    time.sleep(3)

    found = set()
    for step in range(scrolls):
        found.update(collect_fb_images(page, min_size=min_size))
        print(f"    Scroll {step + 1}/{scrolls}: {len(found)} unique images so far")
        page.mouse.wheel(0, 2200)
        time.sleep(2.2)

    found.update(collect_fb_images(page, min_size=min_size))
    return sorted(found)


def search_google_then_fb(page, address: str, max_posts: int, min_size: int) -> list[str]:
    query = f'site:facebook.com "{address}"'
    g_url = f"https://www.google.com/search?q={quote_plus(query)}"
    print(f"[*] Opening Google search: {g_url}")
    page.goto(g_url, wait_until="domcontentloaded", timeout=30000)
    time.sleep(2.5)

    fb_links = page.evaluate(
        """() => {
            const links = Array.from(document.querySelectorAll('a[href]'))
                .map(a => a.href)
                .filter(h => h.includes('facebook.com/') && !h.includes('google.com'));
            return Array.from(new Set(links));
        }"""
    )
    print(f"[*] Found {len(fb_links)} Facebook URLs on Google (opening up to {max_posts})")

    found = set()
    for idx, link in enumerate(fb_links[:max_posts], 1):
        print(f"    [{idx}/{min(len(fb_links), max_posts)}] Visiting {link}")
        try:
            page.goto(link, wait_until="domcontentloaded", timeout=25000)
            time.sleep(2.5)
            found.update(collect_fb_images(page, min_size=min_size))
        except Exception as e:
            print(f"    [!] Skipped ({e})")

    return sorted(found)


def download_images(urls: list[str], out_dir: Path) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    saved = []
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Gecko/20100101 Firefox/130.0"})

    for i, url in enumerate(urls, 1):
        try:
            r = session.get(url, timeout=20)
            if r.status_code != 200 or len(r.content) < 5000:
                continue
            ext = ".jpg"
            ctype = r.headers.get("Content-Type", "").lower()
            if "png" in ctype:
                ext = ".png"
            elif "webp" in ctype:
                ext = ".webp"
            h = hashlib.sha1(r.content).hexdigest()[:10]
            fname = f"photo_{i:02d}_{h}{ext}"
            (out_dir / fname).write_bytes(r.content)
            saved.append(fname)
        except Exception as e:
            print(f"    [!] Failed to download image #{i}: {e}")

    return saved


def write_gallery_html(out_dir: Path, title: str, files: list[str]) -> Path:
    items_js = ", ".join(f'"{f}"' for f in files)
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)} — Scraped Photos</title>
  <style>
    body {{ margin: 0; background: #0f1115; color: #e6eaf2; font-family: system-ui, sans-serif; }}
    header {{ padding: 1rem 1.25rem; background: #181c24; border-bottom: 1px solid #2e3646; display: flex; justify-content: space-between; align-items: center; }}
    .stage {{ height: 70vh; background: #080a0d; display: flex; align-items: center; justify-content: center; position: relative; }}
    .stage img {{ max-width: 100%; max-height: 100%; object-fit: contain; }}
    .nav {{ position: absolute; top: 50%; transform: translateY(-50%); background: rgba(0,0,0,0.7); color: #fff; border: 1px solid #444; border-radius: 50%; width: 44px; height: 44px; font-size: 1.3rem; cursor: pointer; }}
    .prev {{ left: 16px; }} .next {{ right: 16px; }}
    .thumbs {{ display: flex; gap: 8px; padding: 12px; overflow-x: auto; background: #0f1115; }}
    .thumbs img {{ width: 96px; height: 68px; object-fit: cover; border-radius: 6px; cursor: pointer; opacity: 0.6; border: 2px solid transparent; }}
    .thumbs img.active {{ opacity: 1; border-color: #3b82f6; }}
  </style>
</head>
<body>
  <header><strong>{html.escape(title)}</strong><span id="counter"></span></header>
  <div class="stage">
    <button class="nav prev" onclick="step(-1)">&#8249;</button>
    <img id="main" />
    <button class="nav next" onclick="step(1)">&#8250;</button>
  </div>
  <div class="thumbs" id="thumbs"></div>
  <script>
    const files = [{items_js}];
    let idx = 0;
    const main = document.getElementById('main');
    const counter = document.getElementById('counter');
    const thumbs = document.getElementById('thumbs');
    files.forEach((f, i) => {{
      const img = document.createElement('img');
      img.src = f;
      img.onclick = () => show(i);
      thumbs.appendChild(img);
    }});
    function show(i) {{
      idx = (i + files.length) % files.length;
      main.src = files[idx];
      counter.textContent = `${{idx + 1}} / ${{files.length}}`;
      Array.from(thumbs.children).forEach((el, j) => el.classList.toggle('active', j === idx));
    }}
    function step(d) {{ show(idx + d); }}
    document.addEventListener('keydown', e => {{
      if (e.key === 'ArrowLeft') step(-1);
      if (e.key === 'ArrowRight') step(1);
    }});
    if (files.length) show(0);
  </script>
</body>
</html>
"""
    gallery_path = out_dir / "gallery.html"
    gallery_path.write_text(doc, encoding="utf-8")
    return gallery_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape house photos from Facebook posts using Playwright.")
    parser.add_argument("query", nargs="?", help="Street address or listing URL")
    parser.add_argument("--login", action="store_true", help="Open browser to log into Facebook once and save session")
    parser.add_argument("--google", action="store_true", help="Search Google for Facebook posts instead of FB direct search")
    parser.add_argument("--scrolls", type=int, default=5, help="Number of scrolls on FB search results (default: 5)")
    parser.add_argument("--max-posts", type=int, default=6, help="Max FB posts to visit in --google mode (default: 6)")
    parser.add_argument("--min-size", type=int, default=350, help="Min image width/height in px (default: 350)")
    parser.add_argument("--headless", action="store_true", help="Run headless (only works after --login)")
    parser.add_argument("--out", default="output", help="Output base directory (default: ./output)")
    args = parser.parse_args()

    PROFILE_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=args.headless and not args.login,
            viewport={"width": 1366, "height": 900},
        )
        page = context.pages[0] if context.pages else context.new_page()

        if args.login:
            print("[*] Opening Facebook. Log in normally, then press Enter here to save session and exit.")
            page.goto("https://www.facebook.com/", wait_until="domcontentloaded")
            input("Press Enter once logged in...")
            context.close()
            print(f"[+] Session saved to {PROFILE_DIR}")
            return

        if not args.query:
            parser.print_help()
            context.close()
            sys.exit(1)

        address = extract_address(args.query)
        print(f"[*] Target address: {address}")

        if args.google:
            urls = search_google_then_fb(page, address, args.max_posts, args.min_size)
        else:
            urls = search_facebook_direct(page, address, args.scrolls, args.min_size)

        context.close()

    if not urls:
        print("[!] No matching photos found. Try --google or increase --scrolls.")
        sys.exit(0)

    out_dir = Path(args.out) / slugify(address)
    print(f"[*] Downloading {len(urls)} candidate images to {out_dir}...")
    saved = download_images(urls, out_dir)
    if not saved:
        print("[!] No valid images downloaded.")
        sys.exit(0)

    gallery = write_gallery_html(out_dir, address, saved)
    print(f"[+] Saved {len(saved)} photos. Open carousel: file://{gallery.resolve()}")


if __name__ == "__main__":
    main()
