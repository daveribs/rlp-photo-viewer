# RLP & RE/MAX Photo Viewer

A single-file static web app to view and download **Royal LePage** (`rlp.jumplisting.com`) and **RE/MAX Québec** (`media.remax-quebec.com`) property photos from a listing URL or ID.

## Features
- **Auto-detection:** Paste a Royal LePage URL, a RE/MAX Québec / Direct / Vision URL, or a 7–8 digit listing ID.
- **Royal LePage:** Shards the 8-digit listing ID into JumpListing's path format and probes sequential indices (`_0` to `_80`).
- **RE/MAX Québec:** Detects the 4-digit agency folder (`0139` for RE/MAX Direct, `0301` for RE/MAX Vision, or custom comma-separated agency IDs) and probes ~48 French room codes in parallel per photo index.
- **Carousel & Grid UI:** Dark-mode carousel with thumbnail strip, keyboard navigation (`←` / `→`), and a toggleable grid view.
- **Downloads:** Single-image download, ZIP download via JSZip, and a one-click `curl` script fallback if the CDN blocks browser CORS requests.

## Hosting on GitHub Pages
1. Open **Settings → Pages** in this repository.
2. Under **Build and deployment**, set **Source** to **Deploy from a branch**.
3. Select branch `main` and folder `/ (root)`, then click **Save**.
4. Your site will be live at `https://daveribs.github.io/rlp-photo-viewer/`.
