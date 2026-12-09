# -*- coding: utf-8 -*-
"""陆氏技能包 · 金不换检索（120 格全表，存 119 首）

用法：
  python 查金不换.py --bazi "甲子 乙亥 庚戌 癸未"   # 取日干＋月支那一首
  python 查金不换.py --gan 庚                     # 该干十二月十二首
  python 查金不换.py --zhi 亥                     # 该月十干十首
  python 查金不换.py --gan 庚 --zhi 亥 --json       # 机器可读
  python 查金不换.py --self-test                  # 校 120 格齐、119 首有文、28 字、无重复

三条边界（写死在输出里，免得忘）：
  1. 只作粗判，不得单独断吉凶寿夭（R-L06）；
  2. 只论地支不论天干，与干支五类／应局冲突时以后者为准（R-L07）；
  3. 非甲木者须标「源＝神峰通考，非陆书」（R-L10）。
"""
import os, sys, json, argparse, re

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "..", "data", "金不换.json")
GANS = "甲乙丙丁戊己庚辛壬癸"
ZHIS = "子丑寅卯辰巳午未申酉戌亥"
ORD = dict(zip(ZHIS, ["十一月", "十二月", "正月", "二月", "三月", "四月",
                      "五月", "六月", "七月", "八月", "九月", "十月"]))


def load():
    with open(DB, encoding="utf-8") as f:
        return json.load(f)["poems"]


def clauses(txt):
    return [x for x in re.split(r"[，。；]", txt) if x]


def quzhe(txt):
    """诗中明说顺／逆取捨的句子——照抄原句，不作白话译解。"""
    out = []
    for c in clauses(txt):
        if ("顺" in c or "逆" in c) and re.search(r"[美奇高昌通贵富达欢宜吉妙好强胜]", c):
            out.append(c)
    return out


def fmt(r):
    head = "【%s日 · %s月】" % (r["gan"], r["zhi"])
    tag = "陆书所载" if r["gan"] == "甲" else "外源·神峰通考（引用须标源，不得称陆氏）"
    if not r["text"]:
        return "%s %s\n  底本缺此首，不作引。\n" % (head, r["ord"])
    lines = ["%s %s　%s" % (head, r["ord"], tag),
             "  %s" % r["text"]]
    q = quzhe(r["text"])
    if q:
        lines.append("  诗句关眼：%s" % "／".join(q))
    lines.append("  读法：先定首运方位（月支下一支，顺逆各一）→ 比月令五行（帮／泄／剋身）→ 对上「怕入·不宜·须防」那几步运")
    return "\n".join(lines) + "\n"


def parse_bazi(s):
    """四柱顺序＝年 月 日 时；取日干、月支。只给一柱时须用 --gan／--zhi。"""
    cols = [x for x in re.split(r"[\s,，]+", s.strip()) if x]
    if len(cols) != 4:
        sys.exit("请给完整四柱（年 月 日 时），如「甲子 乙亥 庚戌 癸未」；只问一干一月用 --gan／--zhi")
    for c in cols:
        if len(c) != 2 or c[0] not in GANS or c[1] not in ZHIS:
            sys.exit("「%s」不是干支" % c)
    return cols[2][0], cols[1][1]


def self_test():
    rows = load()
    bad = []
    if len(rows) != 120:
        bad.append("格数 %d ≠ 120" % len(rows))
    got = {(r["gan"], r["zhi"]) for r in rows}
    if got != {(g, z) for g in GANS for z in ZHIS}:
        bad.append("格位不全")
    have = [r for r in rows if r["text"]]
    for r in have:
        body = re.sub(r"[①-⑦]", "", re.sub(r"[，。；]", "", r["text"]))
        if len(body) != 28:
            bad.append("%s%s 非七言四句（%d 字）" % (r["gan"], r["zhi"], len(body)))
    txts = [r["text"] for r in have]
    if len(set(txts)) != len(txts):
        bad.append("有重复诗首")
    if len(have) != 119:
        bad.append("有文 %d 首，应为 119" % len(have))
    print("金不换：120 格 ｜ 存 %d 首 ｜ 缺 %s ｜ 28 字校验 %d 首"
          % (len(have), "、".join(r["gan"] + r["zhi"] for r in rows if not r["text"]), len(have)))
    if bad:
        print("FAIL")
        for b in bad:
            print("  -", b)
        return 1
    print("PASS")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bazi")
    ap.add_argument("--gan", choices=list(GANS))
    ap.add_argument("--zhi", choices=list(ZHIS))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()

    if a.self_test:
        sys.exit(self_test())

    rows = load()
    if a.bazi:
        g, z = parse_bazi(a.bazi)
        hit = [r for r in rows if r["gan"] == g and r["zhi"] == z]
    else:
        hit = [r for r in rows if (not a.gan or r["gan"] == a.gan)
               and (not a.zhi or r["zhi"] == a.zhi)]

    if not hit:
        print("查不到。用法：--bazi \"甲子 乙亥 庚戌 癸未\" ／ --gan 庚 ／ --zhi 亥")
        return
    if a.json:
        print(json.dumps(hit, ensure_ascii=False, indent=1))
        return
    print("命中 %d 首\n" % len(hit))
    for r in hit:
        print(fmt(r))
    print("边界：只作粗判，不出吉凶寿夭；只论地支不论天干；非甲木须标「源＝神峰通考，非陆书」。")


if __name__ == "__main__":
    main()
