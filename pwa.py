#!/usr/bin/env python3
"""Membuat folder PWA untuk iOS. Butuh: pip install pillow"""
import argparse, html, json, time
from pathlib import Path
from PIL import Image, ImageOps

INDEX = """<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>__NAME__</title>
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icon-180.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="__NAME__">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<meta name="theme-color" content="__BG__">
<style>
  html,body{margin:0;height:100%;overflow:hidden;background:__BG__}
  iframe{position:fixed;inset:0;width:100%;height:100%;border:0}
</style>
</head>
<body>
  <!-- allow= wajib, supaya web di dalamnya boleh memakai kamera -->
  <iframe src="__URL__" allow="camera; screen-wake-lock" title="__NAME__"></iframe>
  <script>
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
  </script>
</body>
</html>
"""

# Network-first: selalu ambil versi terbaru, cache hanya dipakai saat offline
SW = """const CACHE = "pwa-__VER__";
const FILES = ["./", "index.html", "manifest.webmanifest", "icon-180.png", "icon-512.png"];
self.addEventListener("install", (e) => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES)));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) =>
    Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))));
});
self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
});
"""

def main():
    p = argparse.ArgumentParser(description="Generator PWA iOS")
    p.add_argument("--url", required=True, help="URL https hasil deploy Nuxt")
    p.add_argument("--nama", default="Pemindai Tiket")
    p.add_argument("--ikon", required=True, help="file PNG/JPG, sebaiknya persegi")
    p.add_argument("--warna", default="#0F1115")
    p.add_argument("--out", default="pwa")
    a = p.parse_args()

    if not a.url.startswith("https://"):
        p.error("--url harus diawali https://")

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    # iOS mengisi area transparan dengan hitam, jadi ikon diberi latar
    src = Image.open(a.ikon).convert("RGBA")
    for size in (180, 192, 512):
        bg = Image.new("RGBA", (size, size), a.warna)
        fg = ImageOps.contain(src, (size, size))
        bg.alpha_composite(fg, ((size - fg.width) // 2, (size - fg.height) // 2))
        bg.convert("RGB").save(out / f"icon-{size}.png")

    manifest = {
        "name": a.nama, "short_name": a.nama, "start_url": "./", "scope": "./",
        "display": "standalone", "orientation": "portrait",
        "background_color": a.warna, "theme_color": a.warna,
        "icons": [{"src": f"icon-{s}.png", "sizes": f"{s}x{s}", "type": "image/png"} for s in (192, 512)],
    }
    (out / "manifest.webmanifest").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    page = INDEX.replace("__NAME__", html.escape(a.nama)).replace("__BG__", a.warna).replace("__URL__", html.escape(a.url))
    (out / "index.html").write_text(page, encoding="utf-8")
    (out / "sw.js").write_text(SW.replace("__VER__", str(int(time.time()))), encoding="utf-8")
    print(f"Selesai: {out.resolve()}")

if __name__ == "__main__":
    main()