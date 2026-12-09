# -*- coding: utf-8 -*-
"""构建「陆致极」技能包的命例库与数据索引
输入：G:\\陆致极\\OCR输出\\八字知识库\\cases.jsonl
输出：skills/lushi-bazi-fenxi/data/命例库.jsonl、四柱索引.json
      skills/lushi-bazi-fenxi/references/08_命例.md
"""
import os, json, re, collections

SRC = r"G:\陆致极\OCR输出\八字知识库\cases.jsonl"
DST = os.path.join(os.path.expanduser("~"), ".workbuddy", "skills", "lushi-bazi-fenxi")
os.makedirs(os.path.join(DST, "data"), exist_ok=True)
os.makedirs(os.path.join(DST, "references"), exist_ok=True)

BOOKS = {"basic": "基礎", "jinjie": "進階", "dongneng": "動能"}

cases = []
for ln in open(SRC, encoding="utf-8"):
    ln = ln.strip()
    if ln:
        cases.append(json.loads(ln))

out, index = [], {}
for c in cases:
    p = c["pillars"]
    key = " ".join(p.get(k, "") for k in ("year", "month", "day", "hour")).strip()
    srcs = []
    for s in c.get("sources", []):
        pg = re.sub(r"\.(jpg|png)$", "", str(s.get("page", "")))
        pg = pg.replace("p", "")
        try:
            pg = f"p{int(pg):03d}"
        except Exception:
            pass
        srcs.append({"book": BOOKS.get(s.get("book"), s.get("book")), "page": pg,
                     "chapter": (s.get("chapter") or "").replace(" ", "")})
    ana = ""
    for s in c.get("sources", []):
        a = (s.get("analysis") or "").strip()
        if len(a) > len(ana):
            ana = a
    quote = ""
    KQ = ("日主", "用神", "格局", "十神", "七殺", "正官", "偏財", "正財", "正印", "偏印",
          "食神", "傷官", "比肩", "劫財", "剋", "沖", "合", "旺", "弱", "身強", "身弱")
    for sent in re.split(r"(?<=[。！？])", ana):
        sent = sent.strip()
        if 25 <= len(sent) <= 120 and any(k in sent for k in KQ):
            quote = sent
            break
    rec = {
        "case_id": c["case_id"],
        "pillars": key,
        "day_master": c.get("day_master", ""),
        "name": c.get("name", "") or "",
        "gender": c.get("gender", "") or "",
        "birth": c.get("birth_year", "") or "",
        "death": c.get("death_year", "") or "",
        "ten_gods": c.get("ten_gods", {}),
        "luck": " ".join(x.get("pillar", "") for x in c.get("luck_cycles", []) if x.get("pillar")),
        "sources": srcs,
        "quote": quote,
    }
    out.append(rec)
    index.setdefault(key, []).append(c["case_id"])

with open(os.path.join(DST, "data", "命例库.jsonl"), "w", encoding="utf-8") as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
json.dump(index, open(os.path.join(DST, "data", "四柱索引.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=0)

# ---- 生成 references/08_命例.md ----
by_dm = collections.defaultdict(list)
for r in out:
    by_dm[r["day_master"] or "?"].append(r)
GAN_ORDER = list("甲乙丙丁戊己庚辛壬癸")

lines = ["# 08 命例库（338 案 / 530 处命盘）", "",
         "> 源：三册 OCR 结构化成果，一案一条；`出处` 为原书页码，可回原文核对。",
         "> 机器查询：`python scripts/查命例.py --bazi \"癸巳 甲子 丁酉 甲辰\"` 或 `--dm 甲` / `--name 胡適`。",
         "> 命例的用途是**对照**，不是判例法：同八字可以异命，读的是「结构—人生」的对应方式。", ""]
lines.append("| 日主 | 案数 | 具名 |")
lines.append("|---|---:|---:|")
for g in GAN_ORDER:
    rs = by_dm.get(g, [])
    lines.append(f"| {g} | {len(rs)} | {sum(1 for x in rs if x['name'])} |")
lines.append("")

for g in GAN_ORDER:
    rs = sorted(by_dm.get(g, []), key=lambda x: x["case_id"])
    if not rs:
        continue
    lines.append(f"## {g} 日主（{len(rs)} 案）")
    lines.append("")
    lines.append("| 案号 | 四柱 | 姓名 | 性别 | 生卒 | 十神 | 出处 |")
    lines.append("|---|---|---|---|---|---|---|")
    for r in rs:
        tg = "/".join(r["ten_gods"].get(k, "") for k in ("year", "month", "day", "hour") if r["ten_gods"].get(k))
        src = "；".join(f"{s['book']}{s['page']}" for s in r["sources"][:3])
        life = f"{r['birth']}–{r['death']}" if (r["birth"] or r["death"]) else "—"
        lines.append(f"| {r['case_id']} | {r['pillars']} | {r['name'] or '—'} | {r['gender'] or '—'} | {life} | {tg} | {src} |")
    lines.append("")
    # 附若干断语
    quotes = [r for r in rs if r["quote"]][:6]
    if quotes:
        lines.append("<details><summary>本组原文断语摘录</summary>")
        lines.append("")
        for r in quotes:
            pg = r["sources"][0] if r["sources"] else {"book": "", "page": ""}
            lines.append(f"- **{r['case_id']} {r['name'] or r['pillars']}**（{pg['book']}{pg['page']}）：{r['quote']}")
        lines.append("")
        lines.append("</details>")
        lines.append("")

open(os.path.join(DST, "references", "08_命例.md"), "w", encoding="utf-8").write("\n".join(lines))
print(f"命例 {len(out)} 条，唯一四柱 {len(index)} 组")
print("日主分布：", {g: len(by_dm.get(g, [])) for g in GAN_ORDER})
