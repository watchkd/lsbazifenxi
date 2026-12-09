# -*- coding: utf-8 -*-
"""陆致极技能包 · 命例检索
用法：
  python 查命例.py --bazi "癸巳 甲子 丁酉 甲辰"     # 四柱查询（可只给 1-3 柱）
  python 查命例.py --dm 甲                        # 按日主
  python 查命例.py --name 胡適                     # 按姓名（模糊）
  python 查命例.py --tg 七杀                       # 按十神出现
  python 查命例.py --luck 甲子                      # 按大运出现某柱
加 --json 输出机器可读 JSON。
"""
import os, sys, json, argparse, re

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "..", "data", "命例库.jsonl")


def load():
    rows = []
    with open(DB, encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if ln:
                rows.append(json.loads(ln))
    return rows


def fmt(r):
    tg = "/".join(r["ten_gods"].get(k, "") for k in ("year", "month", "day", "hour") if r["ten_gods"].get(k))
    life = f"{r['birth']}–{r['death']}" if (r["birth"] or r["death"]) else "—"
    src = "；".join(f"{s['book']}{s['page']}" for s in r["sources"][:3])
    lines = [f"【{r['case_id']}】{r['name'] or '（未具名）'} {r['gender'] or ''} {life}",
             f"  四柱：{r['pillars']}　日主：{r['day_master']}　十神：{tg}",
             f"  大运：{r['luck'] or '—'}",
             f"  出处：{src}"]
    if r["quote"]:
        lines.append(f"  断语：{r['quote']}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bazi")
    ap.add_argument("--dm")
    ap.add_argument("--name")
    ap.add_argument("--tg")
    ap.add_argument("--luck")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--limit", type=int, default=20)
    a = ap.parse_args()

    rows = load()
    hit = rows

    if a.bazi:
        want = [x for x in re.split(r"[\s,，]+", a.bazi.strip()) if x]
        def score(r):
            got = r["pillars"].split()
            return sum(1 for i, w in enumerate(want) if i < len(got) and got[i] == w)
        scored = [(score(r), r) for r in rows]
        full = [r for s, r in scored if s == len(want)]
        part = [r for s, r in scored if 0 < s < len(want)]
        part.sort(key=lambda r: -sum(1 for w in want if w in r["pillars"]))
        hit = full + part
        if full:
            print(f"◆ 完全匹配 {len(full)} 条", file=sys.stderr)

    if a.dm:
        hit = [r for r in hit if r["day_master"] == a.dm]
    if a.name:
        hit = [r for r in hit if a.name in (r["name"] or "")]
    if a.tg:
        hit = [r for r in hit if any(a.tg in v for v in r["ten_gods"].values())]
    if a.luck:
        hit = [r for r in hit if a.luck in (r["luck"] or "")]

    if a.json:
        print(json.dumps(hit[:a.limit], ensure_ascii=False, indent=1))
        return
    if not hit:
        print("没有匹配命例。可试：--dm 甲 / --name 胡適 / --bazi \"甲子 丙寅\"")
        return
    print(f"命中 {len(hit)} 条（显示前 {min(len(hit), a.limit)}）\n")
    for r in hit[:a.limit]:
        print(fmt(r))
        print()


if __name__ == "__main__":
    main()
