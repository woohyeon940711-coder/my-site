#!/usr/bin/env python3
"""Append news articles to lib/data.ts.

Usage: python3 scripts/add_articles.py NEW.json BLOCK_DATE [--breaking N]

NEW.json is a list of objects with: category (domestic|global|policy|rnd),
date (YYYY-MM-DD), country, title, titleEn, summary, summaryEn, link, source,
optional featured (bool), related (list of existing ids), relatedNew (list of
indexes into NEW.json). Articles whose link already exists in data.ts are
skipped. New ids continue from the current maximum id. With --breaking N, the
first N articles marked featured are added to the top of BREAKING_NEWS.
"""
import json, re, sys

DATA = "lib/data.ts"
LABELS = {"domestic": "국내", "global": "글로벌", "policy": "정책·규제", "rnd": "R&D·기술", "insight": "인사이트"}
IMAGES = {
    "domestic": "https://images.unsplash.com/photo-1589829545856-d10d557cf95f?w=800&q=80",
    "global": "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?w=800&q=80",
    "policy": "https://images.unsplash.com/photo-1450101499163-c8848c66ca85?w=800&q=80",
    "rnd": "https://images.unsplash.com/photo-1532187863486-abf9dbad1b69?w=800&q=80",
}
BREAK_PREFIX = {"domestic": "국내 속보: ", "policy": "속보: ", "global": "속보: ", "rnd": "연구 소식: "}


def main():
    src, block_date = sys.argv[1], sys.argv[2].replace("-", "")
    n_break = int(sys.argv[sys.argv.index("--breaking") + 1]) if "--breaking" in sys.argv else 0
    items = json.load(open(src, encoding="utf-8"))
    s = open(DATA, encoding="utf-8").read()

    existing_links = set(re.findall(r'"?link"?:\s*"([^"]+)"', s))
    norm = lambda u: u.rstrip("/").replace("://www.", "://")
    existing_norm = {norm(u) for u in existing_links}
    ids = [int(x) for x in re.findall(r'(?:"id"|\bid):\s*(\d+)', s)]
    next_id = max(ids) + 1

    kept, idx_to_id = [], {}
    for i, a in enumerate(items):
        if norm(a["link"]) in existing_norm:
            print("skip (already on site):", a["title"][:60])
            continue
        existing_norm.add(norm(a["link"]))
        idx_to_id[i] = next_id
        a["_id"] = next_id
        next_id += 1
        kept.append((i, a))
    if not kept:
        print("nothing new")
        return

    const = f"ARTICLES_{block_date}"
    while re.search(rf"const {const}\b", s):
        const += "B"

    out = []
    for i, a in kept:
        cat = a["category"]
        rel = list(a.get("related", [])) + [idx_to_id[j] for j in a.get("relatedNew", []) if j in idx_to_id]
        obj = {
            "id": a["_id"], "title": a["title"], "titleEn": a["titleEn"],
            "summary": a["summary"], "summaryEn": a["summaryEn"],
            "category": cat, "categoryLabel": LABELS[cat], "date": a["date"],
            "country": a["country"], "link": a["link"], "source": a["source"],
            "featured": bool(a.get("featured", False)),
            "image": a.get("image", IMAGES.get(cat, IMAGES["global"])),
        }
        if rel:
            obj["relatedArticleIds"] = rel
        out.append(obj)

    body = json.dumps(out, ensure_ascii=False, indent=2)
    block = f"\n// ── {block_date[:4]}-{block_date[4:6]}-{block_date[6:]} 업데이트 ──────────────────────────────────\n\nconst {const}: Article[] = {body};\n"

    marker = "\nexport const ARTICLES: Article[] = ["
    assert marker in s, "ARTICLES export not found"
    s = s.replace(marker, block + marker, 1)
    s = s.replace(marker, f"{marker}\n  ...{const},", 1)

    if n_break:
        feats = [o for o in out if o["featured"]][:n_break]
        if feats:
            bm = "export const BREAKING_NEWS = ["
            lines = "".join(
                f'\n  {{\n    text: {json.dumps(BREAK_PREFIX.get(o["category"], "속보: ") + o["title"], ensure_ascii=False)},\n    link: "/{o["category"]}/{o["id"]}",\n  }},'
                for o in feats)
            s = s.replace(bm, bm + lines, 1)

    open(DATA, "w", encoding="utf-8").write(s)
    print(f"added {len(out)} articles as {const} (ids {out[0]['id']}–{out[-1]['id']})")


if __name__ == "__main__":
    main()
