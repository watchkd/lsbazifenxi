# -*- coding: utf-8 -*-
"""从语义块中抽取"断言句"（判据/忌讳/象义），供人工蒸馏规则
输出 蒸馏素材/<block>.md ：按页码分组，每块最多 N 句
"""
import os, re, json, glob, sys

BLOCKS = r"G:\陆致极\OCR输出\书稿结构"
OUT = r"G:\陆致极\OCR输出\蒸馏素材"
TOPN = int(sys.argv[1]) if len(sys.argv) > 1 else 26

KEY = ["主", "必", "忌", "喜", "則", "若", "凡", "象", "表示", "象徵", "容易", "往往",
       "宜", "不宜", "破", "格", "為用", "用神", "喜神", "忌神", "刑", "沖", "合", "剋",
       "十神", "宮", "星", "旺", "弱", "貴", "凶", "吉", "死亡", "病", "婚", "財", "官"]
W = {k: 1 for k in KEY}
W.update({"主": 2, "必": 2, "忌": 3, "喜": 2, "象": 2, "破": 3, "用神": 4, "十神": 2,
          "亡": 1, "剋": 1, "宮": 2, "星": 1})


def split_sent(t):
    t = t.replace("\n", "")
    parts = re.split(r"(?<=[。！？；])", t)
    return [p.strip() for p in parts if 20 <= len(p.strip()) <= 190]


os.makedirs(OUT, exist_ok=True)
report = []
for path in sorted(glob.glob(os.path.join(BLOCKS, "*", "*.md"))):
    name = os.path.basename(path)
    if not re.match(r"^(BA|JI|DO)\d\d", name):
        continue
    raw = open(path, encoding="utf-8").read().split("\n")
    page = "p000"
    cands = []
    for ln in raw:
        m = re.match(r"<!-- page (p\w+) -->", ln.strip())
        if m:
            page = m.group(1)
            continue
        if ln.startswith("![") or ln.startswith("```") or ln.startswith("#"):
            continue
        for s in split_sent(ln):
            score = sum(w for k, w in W.items() if k in s)
            if score >= 4:
                cands.append((score, page, s))
    # 去重（同句只留一次）
    seen, uniq = set(), []
    for c in cands:
        k = c[2][:24]
        if k in seen:
            continue
        seen.add(k)
        uniq.append(c)
    uniq.sort(key=lambda x: -x[0])
    top = uniq[:TOPN]
    top.sort(key=lambda x: x[1])
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(f"# {name} 断言句（{len(uniq)} 候选 / 取 {len(top)}）\n\n")
        for sc, pg, s in top:
            f.write(f"- `{pg}` {s}\n")
    report.append((name, len(uniq), len(top)))

print(f"处理 {len(report)} 块")
for n, a, b in report:
    print(f"  {n:<34} 候选{a:>4} 取{b:>3}")
