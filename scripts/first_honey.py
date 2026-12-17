import json
from datetime import datetime
from html import escape
from collect import collect, LEDGER, JST
from hatena import create_entry

def main():
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    rooms = collect()
    sections = []
    total = 0
    for rid, ids in ledger.items():
        room, posts = rooms[rid]
        selected = [p for p in posts if p["id"] in ids]
        if {p["id"] for p in selected} != set(ids):
            raise RuntimeError("Baseline posts missing or no longer public: " + rid)
        lines = [f'<h2>{escape(room["title"])}（{len(selected)}件）</h2>', "<ul>"]
        for p in sorted(selected, key=lambda p: (p["published_at"], p["id"])):
            date = datetime.fromisoformat(p["published_at"]).astimezone(JST)
            lines.append(f'<li>{date:%Y-%m-%d %H:%M}｜<a href="{escape(p["url"], quote=True)}">{escape(p["title"])}</a></li>')
        lines.append("</ul>")
        sections.extend(lines)
        total += len(selected)
    body = f"<p>開花は随時。集荷は定時。熟成は不定。</p><p>開壺記念の初蜜便。{len(ledger)}部屋・{total}件の公開投稿を集めました。</p>" + "".join(sections) + "<p>すべての蜜を蜜壺へ。🍯</p>"
    create_entry("🍯 Honeystack ── 開壺記念・初蜜便", body, draft=True)

if __name__ == "__main__":
    main()
