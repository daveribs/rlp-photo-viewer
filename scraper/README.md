# Local Facebook House Photo Scraper (Option B)

A local Linux Python + Playwright script that searches Facebook posts (or Google → Facebook) for a house address or listing URL, downloads high-res `scontent` photos, and builds a local `gallery.html` carousel.

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r scraper/requirements.txt
playwright install chromium
```

## Step 1: Log Into Facebook Once
Saves a persistent Chromium profile to `~/.cache/rlp-fb-scraper/profile`:
```bash
python scraper/fb_house_scraper.py --login
```

## Step 2: Search & Pull Photos
Direct Facebook Posts search (default):
```bash
python scraper/fb_house_scraper.py "22 Rue Claude, Gatineau"
```

Or pass a Royal LePage / RE/MAX URL (auto-extracts the address):
```bash
python scraper/fb_house_scraper.py "https://www.royallepage.ca/fr/property/quebec/gatineau-gatineau/22-rue-claude/29184601/mls25735620/"
```

Google → Facebook fallback mode:
```bash
python scraper/fb_house_scraper.py --google "22 Rue Claude, Gatineau"
```

Headless mode (after logging in once):
```bash
python scraper/fb_house_scraper.py --headless --scrolls 8 "22 Rue Claude, Gatineau"
```

Downloaded photos and a local `gallery.html` carousel are saved under `./output/<address>/`.
