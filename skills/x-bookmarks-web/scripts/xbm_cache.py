#!/usr/bin/env python3
"""Local first-seen cache for the x-bookmarks-web skill (stdlib only).

Commands:
  merge ITEMS_FILE [--cache PATH]   merge collected bookmarks, set first_seen for new ids
  query --since 24h|48h|72h|7d|all|<YYYY-MM-DD> [--cache PATH] [--limit N] [--text-len N]
  stats [--cache PATH]

Cache default: ~/.x-bookmarks-web/seen.json (override: --cache or XBM_CACHE_DIR).
On the very first merge the cache is seeded: first_seen=null (unknown), so old
bookmarks are not reported as "saved today"; ids seen in later merges get now().
"""
import argparse
import datetime
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s):
    if not s:
        return None
    s = s.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        d = datetime.datetime.fromisoformat(s)
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=datetime.timezone.utc)
    return d.astimezone(datetime.timezone.utc)


def cache_path(arg):
    if arg:
        return os.path.abspath(os.path.expanduser(arg))
    base = os.environ.get("XBM_CACHE_DIR") or os.path.join(os.path.expanduser("~"), ".x-bookmarks-web")
    return os.path.join(base, "seen.json")


def load(p):
    if not os.path.exists(p):
        return {"version": 1, "items": {}, "updated_at": None}
    with open(p, "r", encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict) or not isinstance(d.get("items"), dict):
        d = {"version": 1, "items": {}, "updated_at": None}
    return d


def save(p, d):
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def norm_item(it):
    if not isinstance(it, dict):
        return None
    iid = str(it.get("id") or "").strip()
    if not iid:
        return None
    link = str(it.get("link") or "")
    handle = str(it.get("handle") or "")
    if not handle and "/status/" in link:
        handle = link.strip("/").split("/")[0]
    url = str(it.get("url") or "")
    if not url:
        url = "https://x.com" + link if link.startswith("/") else link
    txt = str(it.get("txt") or it.get("text") or "")
    posted = str(it.get("posted") or it.get("postDateText") or "")
    return {"id": iid, "link": link, "handle": handle, "url": url, "posted": posted, "text": txt}


def read_items(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        raw = json.load(f)
    if isinstance(raw, dict):
        raw = raw.get("items", [])
    if isinstance(raw, dict):
        raw = list(raw.values())
    out = []
    for it in raw:
        n = norm_item(it)
        if n:
            out.append(n)
    return out


def cmd_merge(args):
    p = cache_path(args.cache)
    d = load(p)
    existed = bool(d["items"])
    items = read_items(args.file)
    ts = now_iso()
    first_seed = not existed
    new_ids = []
    updated = 0
    for it in items:
        cur = d["items"].get(it["id"])
        if cur is None:
            rec = dict(it)
            rec["first_seen"] = None if first_seed else ts
            rec["last_seen"] = ts
            d["items"][it["id"]] = rec
            new_ids.append(it["id"])
            continue
        changed = False
        if len(it["text"]) > len(cur.get("text", "")):
            cur["text"] = it["text"]
            changed = True
        for k in ("url", "link", "handle", "posted"):
            if it.get(k) and cur.get(k) != it[k]:
                cur[k] = it[k]
                changed = True
        cur["last_seen"] = ts
        if changed:
            updated += 1
    d["updated_at"] = ts
    save(p, d)
    print(json.dumps({
        "cache": p,
        "first_seed": first_seed,
        "seen_in_input": len(items),
        "new": len(new_ids),
        "updated": updated,
        "total": len(d["items"]),
        "new_ids": new_ids,
        "note": "first run: cache seeded with first_seen=null (unknown); later runs timestamp new ids"
                if first_seed else "new ids got first_seen=now",
    }, ensure_ascii=False))


def parse_since(s):
    s = (s or "all").strip().lower()
    if s in ("all", "ever", "всё", "все"):
        return None
    m = re.fullmatch(r"(\d+)\s*([hdm])", s)
    if m:
        n = int(m.group(1))
        unit = m.group(2)
        delta = {"m": datetime.timedelta(minutes=n), "h": datetime.timedelta(hours=n), "d": datetime.timedelta(days=n)}[unit]
        return datetime.datetime.now(datetime.timezone.utc) - delta
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        y, mo, da = (int(x) for x in s.split("-"))
        return datetime.datetime(y, mo, da, tzinfo=datetime.timezone.utc)
    raise SystemExit("bad --since: use 24h, 48h, 72h, 7d, 30m, all or YYYY-MM-DD")


def cmd_query(args):
    p = cache_path(args.cache)
    d = load(p)
    cutoff = parse_since(args.since)
    rows = []
    for it in d["items"].values():
        fs = it.get("first_seen")
        if cutoff is not None:
            fdt = parse_iso(fs)
            if fdt is None or fdt < cutoff:
                continue
        rows.append(it)
    rows.sort(key=lambda it: it.get("first_seen") or "", reverse=True)
    if args.limit and args.limit > 0:
        rows = rows[: args.limit]
    tlen = args.text_len if args.text_len and args.text_len > 0 else 500
    out = []
    for it in rows:
        txt = it.get("text", "")
        if len(txt) > tlen:
            txt = txt[:tlen] + "…"
        out.append({
            "id": it.get("id"),
            "handle": it.get("handle"),
            "url": it.get("url"),
            "posted": it.get("posted"),
            "first_seen": it.get("first_seen"),
            "text": txt,
        })
    print(json.dumps({
        "cache": p,
        "since": args.since,
        "filter": "saved/first-seen" if cutoff is not None else "all",
        "count": len(out),
        "items": out,
    }, ensure_ascii=False))


def cmd_stats(args):
    p = cache_path(args.cache)
    d = load(p)
    items = list(d["items"].values())
    known = [it for it in items if it.get("first_seen")]
    stamps = sorted(it["first_seen"] for it in known)
    print(json.dumps({
        "cache": p,
        "exists": os.path.exists(p),
        "total": len(items),
        "with_known_first_seen": len(known),
        "unknown_first_seen": len(items) - len(known),
        "oldest_first_seen": stamps[0] if stamps else None,
        "newest_first_seen": stamps[-1] if stamps else None,
        "updated_at": d.get("updated_at"),
    }, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description="x-bookmarks-web local first-seen cache")
    sub = ap.add_subparsers(dest="cmd", required=True)

    m = sub.add_parser("merge")
    m.add_argument("file")
    m.add_argument("--cache")
    m.set_defaults(func=cmd_merge)

    q = sub.add_parser("query")
    q.add_argument("--since", default="all")
    q.add_argument("--cache")
    q.add_argument("--limit", type=int, default=50)
    q.add_argument("--text-len", type=int, default=500)
    q.set_defaults(func=cmd_query)

    s = sub.add_parser("stats")
    s.add_argument("--cache")
    s.set_defaults(func=cmd_stats)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
