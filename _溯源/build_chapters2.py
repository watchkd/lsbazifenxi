# -*- coding: utf-8 -*-
"""用 OCR cache 的页眉几何（页面顶部行）识别章标题，比正文扫描可靠
输出 chapters.json + 每章文本切片 chapters/<slug>/chNN.md
"""
import os, re, json, glob, collections

BOOKS = [
    ("basic", "基礎教程", r"C:\Users\Administrator\WorkBuddy\2026-12-09-10-39-05\tmp_ocr\books\basic",
     r"G:\陆致极\OCR输出\01_八字命理学基础教程\book.md"),
    ("jinjie", "進階教程", r"C:\Users\Administrator\WorkBuddy\2026-12-09-10-39-05\tmp_ocr\books\jinjie",
     r"G:\陆致极\OCR输出\02_八字命理学进阶教程\book.md"),
    ("dongneng", "動能分析教程", r"C:\Users\Administrator\WorkBuddy\2026-12-09-10-39-05\tmp_ocr\books\dongneng",
     r"G:\陆致极\OCR输出\03_八字命理学动能分析教程\book.md"),
]
OUT = r"G:\陆致极\OCR输出\书稿结构"
CH_RE = re.compile(r"第\s*([一二三四五六七八九十]{1,3})\s*章")
CN = {"一":1,"二":2,"三":3,"四":4,"五":5,"六":6,"七":7,"八":8,"九":9,"十":10}


def cn2int(s):
    if s == "十": return 10
    if s.startswith("十"): return 10 + CN.get(s[1], 0)
    if "十" in s:
        a, b = s.split("十")
        return CN.get(a, 1) * 10 + (CN.get(b, 0) if b else 0)
    return CN.get(s, 0)


os.makedirs(OUT, exist_ok=True)
all_meta = {}
for slug, cn, root, mdpath in BOOKS:
    rows = []
    for f in sorted(glob.glob(os.path.join(root, "cache", "p*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        ls = [l for l in d["lines"] if l["t"].strip()]
        if not ls:
            continue
        H = max(l["y1"] for l in ls)
        top = [l for l in ls if l["y0"] < H * 0.12]
        for l in top:
            t = l["t"].strip()
            if len(t) > 34:
                continue
            m = CH_RE.search(t)
            if m and cn2int(m.group(1)):
                rows.append((d["page"], cn2int(m.group(1)), t))
                break
    # 每页出现的章号 → 章起点
    per = collections.OrderedDict()
    for p, n, t in rows:
        per.setdefault(n, []).append((p, t))
    chapters = []
    for n in sorted(per):
        first_p, first_t = per[n][0]
        titles = collections.Counter(re.sub(r"\s+", " ", t) for _, t in per[n])
        title = titles.most_common(1)[0][0]
        chapters.append({"no": n, "title": title, "first_page": first_p, "pages": len(per[n])})
    # 起点页 = 首次出现页；结束页 = 下一章首次页 -1（末章到书末）
    print(f"\n===== {cn} 页眉识别 {len(chapters)} 章 =====")
    for k, c in enumerate(chapters):
        c["start_page"] = int(re.sub(r"\D", "", c["first_page"]))
        c["end_page"] = (int(re.sub(r"\D", "", chapters[k+1]["first_page"])) - 1
                         if k + 1 < len(chapters) else 9999)
        print(f"  {c['no']:>2} 章  {c['title'][:34]:<36} {c['first_page']:>6}  出现{c['pages']}页")
    all_meta[slug] = {"slug": slug, "book_cn": cn, "book_md": mdpath, "chapters": chapters}
    json.dump(all_meta[slug], open(os.path.join(OUT, f"{slug}_chapters.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
json.dump(all_meta, open(os.path.join(OUT, "_all.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
