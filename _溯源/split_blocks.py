# -*- coding: utf-8 -*-
"""把三册 book.md 切成可蒸馏的语义块
- 主界：book.md 中的 `# 第X章 标题`（章首页识别结果）
- 超长章按 35 页窗口再切；过短标题（如 `##` 噪声）忽略
- 输出：书稿结构/<slug>/B01_<主题>.md，每块首行含册名/页范围/字数
- 同时输出 blocks.json 索引
"""
import os, re, json, math

BOOKS = [
    ("basic", "基礎教程", r"G:\陆致极\OCR输出\01_八字命理学基础教程\book.md"),
    ("jinjie", "進階教程", r"G:\陆致极\OCR输出\02_八字命理学进阶教程\book.md"),
    ("dongneng", "動能分析教程", r"G:\陆致极\OCR输出\03_八字命理学动能分析教程\book.md"),
]
OUT = r"G:\陆致极\OCR输出\书稿结构"
MAXCH = 18000          # 单块目标上限字数
CH_RE = re.compile(r"^#\s*(?:第\s*[一二三四五六七八九十]{1,3}\s*章)?\s*(.*)$")


def pageno(s):
    m = re.search(r"(\d+)", s)
    return int(m.group(1)) if m else 0


index = []
for slug, cn, path in BOOKS:
    raw = open(path, encoding="utf-8").read().split("\n")
    pages, cur = [], "p000"
    for ln in raw:
        m = re.match(r"<!-- page (p\w+) -->", ln.strip())
        if m:
            cur = m.group(1)
        pages.append(cur)

    # 章界：`# ` 开头且标题像样
    marks = []
    for i, ln in enumerate(raw):
        if not ln.startswith("# "):
            continue
        t = ln[2:].strip()
        if not t or re.match(r"^[\d\s#]+$", t):
            continue
        if len(t) > 30 or "「" in t:
            continue
        marks.append((i, t))
    if not marks or marks[0][0] > 200:
        marks.insert(0, (0, "卷首"))
    # 章名去噪
    for k, (i, t) in enumerate(marks):
        marks[k] = (i, re.sub(r"^第\s*[一二三四五六七八九十]{1,3}\s*章\s*", "", t).strip("　 :：") or "卷首")

    os.makedirs(os.path.join(OUT, slug), exist_ok=True)
    blocks = []
    for k, (i, title) in enumerate(marks):
        j = marks[k + 1][0] - 1 if k + 1 < len(marks) else len(raw) - 1
        seg = raw[i:j + 1]
        chars = sum(len(x) for x in seg if not x.startswith("![") and not x.startswith("<!--"))
        # 超长再按窗口切
        n = max(1, math.ceil(chars / MAXCH))
        if n == 1:
            blocks.append((i, j, title, chars))
        else:
            step = len(seg) / n
            for q in range(n):
                a = i + int(q * step)
                b = i + int((q + 1) * step) - 1 if q < n - 1 else j
                blocks.append((a, b, f"{title}·{q+1}", chars // n))

    for bi, (a, b, title, chars) in enumerate(blocks, 1):
        bid = f"{slug[:2].upper()}{bi:02d}"
        p0, p1 = pageno(pages[a]), pageno(pages[b])
        body = "\n".join(raw[a:b + 1])
        safe = re.sub(r"[\\/:*?\"<>|·]", "_", title)[:24]
        fn = f"{bid}_{safe}.md"
        head = (f"<!-- block {bid} | {cn} | p{p0:03d}-p{p1:03d} | {chars}字 | {title} -->\n"
                f"# {title}（{cn} p{p0:03d}-p{p1:03d}）\n\n")
        open(os.path.join(OUT, slug, fn), "w", encoding="utf-8").write(head + body)
        index.append({"block_id": bid, "book": slug, "book_cn": cn, "title": title,
                      "p0": p0, "p1": p1, "chars": chars, "file": f"{slug}/{fn}"})

json.dump(index, open(os.path.join(OUT, "blocks.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"共 {len(index)} 块")
for b in index:
    print(f"  {b['block_id']} {b['book_cn']} p{b['p0']:03d}-p{b['p1']:03d} {b['chars']:>6}字  {b['title'][:30]}")
