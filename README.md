# RLP Photo Viewer

A single-file static web app to view and download Royal LePage (`rlp.jumplisting.com`) property photos using a listing URL or 8-digit listing ID.

## Features
- Accepts a full Royal LePage URL or an 8-digit listing ID (also supports `?id=29184601` in the URL).
- Automatically shards the listing ID into JumpListing's CDN path format and probes sequential photo indices.
- Dark-mode carousel with thumbnail strip, keyboard navigation (`←` / `→`), and a toggleable grid view.
- Single-image download, ZIP download via JSZip, and a one-click `curl` script fallback if the CDN blocks browser CORS requests.

## Hosting on GitHub Pages
1. Open **Settings → Pages** in this repository.
2. Under **Build and deployment**, set **Source** to **Deploy from a branch**.
3. Select branch `main` and folder `/ (root)`, then click **Save**.
4. Your site will be live at `https://daveribs.github.io/rlp-photo-viewer/`.
