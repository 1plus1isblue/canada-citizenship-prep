"""Build the offline home-screen app (docs/, served by GitHub Pages) from index.html, the claude.ai page.

The app keeps progress on the device only (no claude.ai account sync), works offline
through a service worker, and installs via Share > Add to Home Screen.
Run: python3 tools/build_pwa.py
"""
import datetime, hashlib, json, re, shutil, struct, urllib.request, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"
RED, WHITE = (180, 35, 42), (255, 255, 255)
PDFJS_CDN = "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/"
PDFJS_FILES = ["pdf.min.js", "pdf.worker.min.js"]


def png(size, path):
    """Draw the icon: red-white-red bands like the flag, with a red check mark in the centre."""
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            u, v = x / size, y / size
            c = RED if u < 0.25 or u >= 0.75 else WHITE
            # check mark: two thick strokes inside the white band
            d1 = abs((v - 0.55) - (u - 0.38)) < 0.045 and 0.36 <= u <= 0.47
            d2 = abs((v - 0.66) + (u - 0.47)) < 0.045 and 0.46 <= u <= 0.66
            if d1 or d2:
                c = RED
            row += bytes(c)
        rows.append(bytes(row))
    raw = zlib.compress(b"".join(rows), 9)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", raw) + chunk(b"IEND", b""))


def main():
    OUT.mkdir(exist_ok=True)
    page = (ROOT / "index.html").read_text()
    # Offline app: no web fonts (the fallback stacks are already set) and no claude.ai-only tags.
    page = re.sub(r'<link rel="(preconnect|stylesheet)" href="https://fonts\.[^"]+"[^>]*>\n?', "", page)
    page = page.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', "")
    replacements = {
        'local: "Progress is saved in this browser only.",':
            'local: "Progress is saved on this phone, and the app works offline.",',
        'offline: "You\'re offline. Answers are saved on this device and will sync when you reconnect.",':
            'offline: "You\'re offline. The app still works, and your answers are saved on this phone.",',
    }
    # PDF.js is served from the app itself so the guide viewer works offline.
    replacements[f'const PDFJS = "{PDFJS_CDN}";'] = 'const PDFJS = "vendor/";'
    for old, new in replacements.items():
        assert old in page, f"expected text not found: {old}"
        page = page.replace(old, new)
    head = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#b4232a">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Citizenship">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icon-180.png">
<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>
</head>
<body>
"""
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    # Check for a new version on every launch and whenever the app comes back to the foreground.
    # When one takes over, reload at once, or after the current round if a quiz is in progress.
    tail = """
<p class="muted" style="text-align:center;font-size:.75rem;padding:0 16px 28px">App version __STAMP__</p>
<script>
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js", { updateViaCache: "none" }).then(reg => {
    const check = () => reg.update().catch(() => {});
    document.addEventListener("visibilitychange", () => { if (!document.hidden) check(); });
    check();
  });
  const hadController = !!navigator.serviceWorker.controller;
  navigator.serviceWorker.addEventListener("controllerchange", () => {
    if (!hadController) return;
    if (typeof view === "undefined" || view.name !== "quiz") location.reload();
    else {
      const original = render;
      render = function () { if (view.name !== "quiz") return location.reload(); original(); };
    }
  });
}
</script>
</body>
</html>
""".replace("__STAMP__", stamp)
    (OUT / "index.html").write_text(head + page + tail)
    (OUT / "questions.json").write_bytes((ROOT / "questions.json").read_bytes())
    shutil.copyfile(ROOT / "guide/discover.pdf", OUT / "discover.pdf")
    (OUT / "vendor").mkdir(exist_ok=True)
    for name in PDFJS_FILES:
        dest = OUT / "vendor" / name
        if not dest.exists():
            with urllib.request.urlopen(PDFJS_CDN + name) as r:
                dest.write_bytes(r.read())
    for s in (180, 192, 512):
        png(s, OUT / f"icon-{s}.png")
    (OUT / "manifest.webmanifest").write_text(json.dumps({
        "name": "Citizenship Test Prep", "short_name": "Citizenship",
        "start_url": "./", "scope": "./", "display": "standalone",
        "background_color": "#f6f6f4", "theme_color": "#b4232a",
        "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}],
    }, indent=1))
    files = ["./", "index.html", "questions.json", "manifest.webmanifest", "icon-180.png", "icon-192.png", "icon-512.png",
             "vendor/pdf.min.js", "vendor/pdf.worker.min.js"]
    digest = hashlib.sha256(b"".join((OUT / f).read_bytes() for f in files[1:] + ["discover.pdf"])).hexdigest()[:12]
    # The cache name changes whenever any file changes, so a new deploy replaces the old copy.
    # The app files are saved on install. The 11 MB guide is saved in the background afterwards,
    # so a slow connection can't stop the app itself from installing. Anything else fetched is
    # saved as it's used.
    (OUT / "sw.js").write_text(f"""const CACHE = "cit-prep-{digest}";
const FILES = {json.dumps(files)};
self.addEventListener("install", e => {{
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
}});
self.addEventListener("activate", e => {{
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
  caches.open(CACHE).then(c => c.match("discover.pdf").then(hit => hit || c.add("discover.pdf"))).catch(() => {{}});
}});
self.addEventListener("fetch", e => {{
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  // The page itself: try the network first (3 s) so updates show up, else use the saved copy.
  if (e.request.mode === "navigate" || url.pathname.endsWith("/index.html")) {{
    e.respondWith(Promise.race([
      fetch(e.request).then(res => {{ if (res.ok) {{ const copy = res.clone(); caches.open(CACHE).then(c => c.put("index.html", copy)); }} return res; }}),
      new Promise((_, rej) => setTimeout(() => rej(new Error("slow")), 3000)),
    ]).catch(() => caches.match("index.html")));
    return;
  }}
  e.respondWith(caches.match(e.request, {{ ignoreSearch: true }}).then(hit => hit || fetch(e.request).then(res => {{
    if (res.ok && res.status === 200) {{ const copy = res.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); }}
    return res;
  }}).catch(() => Response.error())));
}});
""")
    (OUT / ".nojekyll").write_text("")
    print("built docs/ with cache", digest)


main()
