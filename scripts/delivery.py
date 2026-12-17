import os
import json
import base64
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from html import escape
from collect import collect, LEDGER, JST
from hatena import create_entry, ATOM, APP, ENDPOINT

TOP = "https://cdn-ak.f.st-hatena.com/images/fotolife/h/hajime_t/20261217/20261217133609.png"
BOTTOM = "https://cdn-ak.f.st-hatena.com/images/fotolife/h/hajime_t/20261217/20261217134519.png"

def archived_urls():
    auth = base64.b64encode(("hajime_t:" + os.environ["HATENA_API_KEY"]).encode()).decode()
    url = ENDPOINT
    visited = set()
    bodies = []
    while url:
        if url in visited or not url.startswith(ENDPOINT):
            raise RuntimeError("Unexpected Hatena pagination URL")
        visited.add(url)
        req = urllib.request.Request(url, headers={"Authorization": "Basic " + auth})
        with urllib.request.urlopen(req, timeout=30) as response:
            feed = ET.fromstring(response.read())
        for entry in feed.findall(f"{{{ATOM}}}entry"):
            if entry.findtext(f"{{{APP}}}control/{{{APP}}}draft") == "no":
                bodies.append(entry.findtext(f"{{{ATOM}}}content") or "")
        url = next((x.get("href") for x in feed.findall(f"{{{ATOM}}}link") if x.get("rel") == "next"), None)
    return bodies

def main():
    mode = os.environ.get("MODE", "dry-run")
    if mode not in ("dry-run", "deliver"):
        raise ValueError("Invalid mode")
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    rooms = collect()
    pending = [(rid, room, p) for rid, (room, posts) in rooms.items()
               for p in posts if p["id"] not in ledger.get(rid, [])]
    print("New posts:", len(pending))
    if not pending:
        print("空荷です。")
        return
    if mode == "deliver":
        bodies = archived_urls()
        fresh = []
        for rid, room, p in pending:
            marker = 'href="' + escape(p["url"], quote=True) + '"'
            if any(marker in body for body in bodies):
                ledger.setdefault(rid, []).append(p["id"])
                print("Already archived:", p["id"])
            else:
                fresh.append((rid, room, p))
    else:
        fresh = pending
    now = datetime.now(JST)
    label = "朝蜜便" if now.hour < 13 else "夕蜜便"
    title = f"🍯 Honeystack ── {label}｜{now:%Y-%m-%d}"
    sections = [f'<p><img src="{TOP}" alt="蜜壺の爺さん"></p>',
                "<p>開花は随時。集荷は定時。熟成は不定。</p>",
                f"<p>新着{len(fresh)}件。</p>"]
    for rid, (room, _) in rooms.items():
        posts = [p for r, _, p in fresh if r == rid]
        if not posts:
            continue
        sections.extend([f'<h2>{escape(room["title"])}（{len(posts)}件）</h2>', "<ul>"])
        for p in sorted(posts, key=lambda p: (p["published_at"], p["id"])):
            date = datetime.fromisoformat(p["published_at"]).astimezone(JST)
            sections.append(f'<li>{date:%Y-%m-%d %H:%M}｜<a href="{escape(p["url"], quote=True)}">{escape(p["title"])}</a></li>')
        sections.append("</ul>")
    sections.extend(["<p>すべての蜜を蜜壺へ。🍯</p>", f'<p><img src="{BOTTOM}" alt="Booさん"></p>'])
    body = "\n".join(sections)
    print(title)
    if mode == "dry-run":
        print(body)
        return
    if fresh:
        entry = create_entry(title, body, draft=False)
        if entry.findtext(f"{{{APP}}}control/{{{APP}}}draft") != "no":
            raise RuntimeError("Publication not confirmed")
        for rid, _, p in fresh:
            ledger.setdefault(rid, []).append(p["id"])
    tmp = LEDGER.with_suffix(".tmp")
    tmp.write_text(json.dumps({r: sorted(set(ids)) for r, ids in ledger.items()}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(LEDGER)

if __name__ == "__main__":
    main()
