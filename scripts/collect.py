import os
import json
import urllib.request
import urllib.parse
from pathlib import Path
from datetime import datetime, timezone, timedelta
from html import escape

BASE = "https://listen.style/api/v1"
LEDGER = Path("ledger.json")
JST = timezone(timedelta(hours=9))

def get(path, params=None):
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + os.environ["LISTEN_TOKEN"],
        "Accept": "application/json",
        "User-Agent": "Honeystack-Reader",
    })
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)

def collect():
    rooms = get("/rooms")["data"]
    result = {}
    for room in rooms:
        if room.get("is_public") is not True:
            continue
        rid = str(room["id"])
        free = {p["id"] for p in room["plans"] if p.get("is_free") and p.get("is_active")}
        posts = []
        before = None
        cursors = set()
        while True:
            params = {"status": "published", "limit": 100}
            if before is not None:
                params["before_id"] = before
            page = get("/rooms/" + rid + "/posts", params)
            for post in page["data"]:
                if post.get("status") == "published" and free.intersection(post.get("plan_ids") or []):
                    posts.append(post)
            if not page["meta"]["has_more"]:
                break
            before = page["meta"]["next_before_id"]
            if before is None or before in cursors:
                raise RuntimeError("Invalid pagination cursor")
            cursors.add(before)
        result[rid] = (room, posts)
        print(f'{room["title"]}: {len(posts)} eligible posts')
    return result

def main():
    mode = os.environ.get("MODE", "dry-run")
    if mode not in ("dry-run", "init"):
        raise ValueError("Unsupported mode")
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    rooms = collect()
    fresh = []
    for rid, (room, posts) in rooms.items():
        seen = set(ledger.get(rid, []))
        if rid not in ledger:
            print(f'{room["title"]}: initial baseline ({len(posts)})')
            if mode == "init":
                ledger[rid] = sorted({p["id"] for p in posts})
            continue
        fresh.extend((room, p) for p in posts if p["id"] not in seen)
    if mode == "init":
        LEDGER.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("Baseline saved. No posts published.")
        return
    now = datetime.now(JST)
    label = "朝蜜便" if now.hour < 13 else "夕蜜便"
    print(f"--- 🍯 {now:%Y-%m-%d} {label} / {len(fresh)}件 ---")
    for room, post in sorted(fresh, key=lambda x: (x[1]["published_at"], x[1]["id"])):
        print(f'{room["title"]}｜{post["title"]}\n{post["url"]}')
    if not fresh:
        print("空荷です。")
    print("Dry-run only. No posts published.")

if __name__ == "__main__":
    main()
