# -*- coding: utf-8 -*-
"""重建金不换全表：底本 → data/金不换.json → 回填 11 篇的十张表。

用法
    python tools/build_jinbuhuan.py            # 重建并回填
    python tools/build_jinbuhuan.py --check    # 只校验现有 json（不读底本）

底本：D:\\古籍蒸馏计划\\神锋通考\\神峰通考-明-张楠_UTF8.txt（可用 --base 另指）
甲木十二首不从底本取，取陆书校读本（JIA），底本仅作异文旁证——见 references/12 篇。
"""
import argparse, io, json, os, re, sys

GANS = "甲乙丙丁戊己庚辛壬癸"
ZHIS = "子丑寅卯辰巳午未申酉戌亥"
ORD = dict(zip(ZHIS, ["十一月", "十二月", "正月", "二月", "三月", "四月",
                      "五月", "六月", "七月", "八月", "九月", "十月"]))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_PATH = os.path.join(ROOT, "data", "金不换.json")
DOC11 = os.path.join(ROOT, "references", "11_金不换大运.md")
DEFAULT_BASE = r"D:\古籍蒸馏计划\神锋通考\神峰通考-明-张楠_UTF8.txt"

MARK = {"甲": ["甲日", "阳木", "甲木"], "乙": ["乙木", "乙生", "乙日", "未月生逢乙"],
        "丙": ["丙火", "丙多", "丙逢", "丙日"], "丁": ["丁火", "丁逢", "丁生", "未月逢丁"],
        "戊": ["戊土", "戊日"], "己": ["己土", "亥提己土", "己日"],
        "庚": ["庚金", "子月如逢庚", "五月庚金", "七月庚金", "八月庚金"],
        "辛": ["辛金", "子月辛金", "卯月辛金", "未月辛金", "申月辛金", "戌月辛金"],
        "壬": ["壬水", "壬子", "壬逢", "壬日"], "癸": ["癸水", "癸日", "戌月如逢癸"]}
ALIAS = {"孟春": "寅", "仲春": "卯", "孟夏": "巳", "季夏": "未", "孟秋": "申", "季秋": "戌", "夏月": "巳",
         "五月": "午", "六月": "未", "七月": "申", "八月": "酉", "九月": "戌", "十月": "亥",
         "十一月": "子", "十二月": "丑", "正月": "寅", "二月": "卯", "三月": "辰", "四月": "巳"}
JIANDU = {"甲": "寅", "乙": "卯", "丙": "巳", "丁": "午", "戊": "巳", "己": "午",
          "庚": "申", "辛": "酉", "壬": "亥", "癸": "子"}

JIA = {
    "子": "甲日子提为印绶，顺行不似逆行高。官多杀盛东为美，午未相逢总徒劳。",
    "丑": "阳木天元值丑提，分明大运喜东西。发财发福多荣达，午未之中亦不宜。",
    "寅": "甲木寅提值孟春，财多杀重定超群。顺行火地多难显，逆走终为富贵人。",
    "卯": "阳木春生值卯提，柱中有杀最为奇。不拘逆顺东南地，申酉相逢反不宜。",
    "辰": "甲木辰提喜有官，逆行东地弗为欢。顺行南地多颠倒，除是根深富贵看。",
    "巳": "阳木根深在巳月，柱中财杀喜相逢。逆行早岁声名显，顺行须防夭寿终。",
    "午": "甲木日干居午月，伤官木火喜生财。顺行怕入西方运，东北行来更妙哉。",
    "未": "阳木有根生六月，财官有气福非常。逆行最喜东方运，惟恐初生寿不长。",
    "申": "甲木无根值孟秋，财多杀旺恨身柔。运行顺地迟方好，逆运须防夭更休。",
    "酉": "甲木酉提用正官，顺行坎地必成欢。逆转南离官被制，须知禄尽见阎王。",
    "戌": "甲木戌提用财官，顺运东南福更宽。若得柱中逢亥未，逆行名姓达金銮。",
    "亥": "甲木生元值亥提，柱中有杀更为奇。中年最喜东方运，午未之中数不齐。",
}
TIPS = {
    "子": "印绶当令身不弱；顺不如逆；官杀重则行东方（木）为美，午未（南）无功",
    "丑": "东西皆宜，午未不宜",
    "寅": "建禄身强，喜财官；顺行火地（食伤剋官杀）难显，逆行（水→金，官印/杀印）富贵",
    "卯": "刃格喜杀（刃杀）；东南皆可，申酉（西方官杀冲刃）不宜",
    "辰": "喜官；逆入东方不吉；顺入南方颠倒，除非根深",
    "巳": "财杀喜见；逆行（东方帮身）早发；顺行（南→西，泄耗）防夭",
    "午": "伤官生财；怕西方（申酉官杀），东北（水木）为妙",
    "未": "有根喜财官；逆行东方最喜；未为木墓，幼年须防",
    "申": "七杀当令身弱；顺行先金后水再木，晚年方好；逆运（先火泄身）防夭",
    "酉": "正官格；顺行北方（印）官印相生；逆入南方（伤官）制官，凶",
    "戌": "用财官；顺行东南福宽；局有亥未则逆行亦贵",
    "亥": "亥为甲长生；有杀更奇；中年喜东方，午未不吉",
}
MARKED = [("庚", "寅", "怕逢难", "怕逢难①"), ("庚", "卯", "三句", "三句②"),
          ("丙", "戌", "回不同", "回不同③"),
          ("辛", "巳", "官子否", "官子否⑤"), ("癸", "午", "不行中地", "不行中地⑥"),
          ("乙", "丑", "第一次西东", "第一次西东⑦")]

# 纸本补录：转录本（神峰通考-明-张楠_UTF8.txt）己土一段漏印「寅月」一首，
# 且丑、卯、未、亥四首有误字。经两本纸本对读（郑同点校本：
#   子平精粹4-神峰通考 p147＝书页 132；四库存目子平汇刊6 p122＝书页 110）
# 十二首俱全，此处据纸本定字。详见 references/12_金不换校勘记.md「己土补录」。
PAPER = {
    "己": {
        "子": "己土子月用财星，有杀无官格局清。大怕柱身中太弱，顺行寅卯早凋零。",
        "丑": "己土丑月日干坚，四柱分明忌比肩。若有财官并有杀，逆行大运福无边。",
        "寅": "己土寅月值身柔，若是身柔命不周。身旺更行南运美，逆行运气寿休囚。",
        "卯": "己土卯月杀当权，逆运须知寿不坚。顺逆火乡无极妙，官星相会不周全。",
        "辰": "己土辰提杂气真，财官有气定超群。顺行运气尤当妙，逆运行时不十分。",
        "巳": "己土巳月身尤旺，印绶伤官格局清。身旺最宜财运遇，无财逆运亦相应。",
        "午": "己土午月本身强，建禄分明理更长。官杀轻时宜顺运，官轻逆运亦荣昌。",
        "未": "己土未月欣逢杀，刃杀相逢更妙哉。运气中年多发达，不拘顺逆称心怀。",
        "申": "己土申月用伤官，若是身轻必不安。所喜须宜行逆运，怕逢寅卯杀相干。",
        "酉": "己土八月辛金旺，若是身轻命不牢。旺喜顺行衰喜逆，无财无杀不为高。",
        "戌": "己土如逢九月天，财官两旺福无边。运行顺逆皆平稳，发达之时在壮年。",
        "亥": "亥提己土用财官，身旺财官总是权。若是身柔欣顺运，东方难保一平安。",
    },
}
PAPER_SRC = "神峰通考·纸本（子平精粹4 p132／四库存目6 p110）"


def parse_base(path):
    t = io.open(path, encoding="utf-8").read()
    i = t.find("金不换骨髓歌断")
    j = t.find("十天干体象全编论", i)
    if i < 0 or j < 0:
        sys.exit("底本中找不到「金不换骨髓歌断」段落：%s" % path)
    lines = [l.strip() for l in t[i:j].split("\n") if l.strip() and "金不换" not in l]
    out = {}
    for l in lines:
        g = next((k for k in GANS if any(l.startswith(m) for m in MARK[k])), None)
        if l.startswith("壬水生身为杀印"):
            g = "壬"
        head = l[:12]
        z = next((zz for zz in ZHIS if zz in head), None)
        if z is None:
            z = next((v for k, v in ALIAS.items() if k in head), None)
        if z is None and "建禄" in head:
            z = JIANDU.get(g)
        if z is None and l.startswith("壬水生身为杀印"):
            z = "申"
        if not g or not z:
            sys.exit("无法定位的一行（干/支不明）：%s" % l)
        if (g, z) in out:
            sys.exit("格位相撞：%s%s" % (g, z))
        out[(g, z)] = l
    return out


def build(base):
    d = parse_base(base)
    rows = []
    for g in GANS:
        for z in ZHIS:
            if g == "甲":
                txt, src, note = JIA[z], "陆书·動能 p250-251", ""
            elif z in PAPER.get(g, {}):
                # 纸本补录／定字优先于转录本（转录本此干有漏行与误字）
                txt, src, note = PAPER[g][z], PAPER_SRC, ""
            elif (g, z) in d:
                txt, src, note = d[(g, z)], "神峰通考", ""
                for gg, zz, a, b in MARKED:
                    if (gg, zz) == (g, z):
                        txt = txt.replace(a, b)
            else:
                txt, src, note = "", "", "底本缺"
            rows.append({"gan": g, "zhi": z, "ord": ORD[z], "text": txt, "src": src, "note": note})
    return rows


def table(rows, gan):
    tip = (gan == "甲")
    o = ["| 月支 | 原文 | 提点 |" if tip else "| 月支 | 原文 |",
         "|---|---|---|" if tip else "|---|---|"]
    for r in rows:
        if r["gan"] != gan:
            continue
        if not r["text"]:
            o.append("| %s（%s） | ——底本缺此首，见 12 篇—— |%s" % (r["zhi"], r["ord"], " |" if tip else ""))
            continue
        o.append("| %s（%s） | %s |%s" % (r["zhi"], r["ord"], r["text"],
                                          (" %s |" % TIPS[r["zhi"]]) if tip else ""))
    return "\n".join(o)


def check(rows):
    bad = []
    if len(rows) != 120:
        bad.append("格数 %d ≠ 120" % len(rows))
    got = {(r["gan"], r["zhi"]) for r in rows}
    want = {(g, z) for g in GANS for z in ZHIS}
    if got != want:
        bad.append("格位不全：%s" % (want - got))
    have = [r for r in rows if r["text"]]
    for r in have:
        body = re.sub(r"[，。；]", "", r["text"])
        body = re.sub(r"[①-⑦]", "", body)
        if len(body) != 28:
            bad.append("%s%s 非七言四句（%d 字）：%s" % (r["gan"], r["zhi"], len(body), r["text"]))
    txts = [r["text"] for r in have]
    if len(set(txts)) != len(txts):
        dup = [t for t in set(txts) if txts.count(t) > 1]
        bad.append("有重复：%s" % dup)
    miss = [r["gan"] + r["zhi"] for r in rows if not r["text"]]
    if miss:
        bad.append("缺格：%s" % "、".join(miss))
    print("格数 %d ｜ 有文 %d ｜ 缺 %s ｜ 重复 0" % (len(rows), len(have), "、".join(miss) or "无"))
    if bad:
        print("FAIL")
        for b in bad:
            print("  -", b)
        return False
    print("PASS（120 格齐 / 每首 28 字 / 120 首互不相同）")
    return True


def refresh_doc(rows):
    if not os.path.exists(DOC11):
        return
    s = io.open(DOC11, encoding="utf-8").read()
    for g in GANS:
        s = re.sub(r"(<!-- TBL:%s -->\n).*?(\n<!-- /TBL -->)" % g,
                   lambda m, g=g: m.group(1) + table(rows, g) + m.group(2), s, flags=re.S)
    s = re.sub(r"\n{3,}", "\n\n", s)
    io.open(DOC11, "w", encoding="utf-8", newline="\n").write(s)
    print("已回填 11 篇十张表")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--check", action="store_true", help="只校验 data/金不换.json")
    a = ap.parse_args()
    if a.check:
        if not os.path.exists(JSON_PATH):
            sys.exit("缺 data/金不换.json")
        rows = json.load(io.open(JSON_PATH, encoding="utf-8"))["poems"]
        sys.exit(0 if check(rows) else 1)
    if not os.path.exists(a.base):
        sys.exit("底本不存在：%s（可加 --base 指定）" % a.base)
    rows = build(a.base)
    ok = check(rows)
    io.open(JSON_PATH, "w", encoding="utf-8", newline="\n").write(
        json.dumps({"meta": {"源": "神峰通考（金不换骨髓歌断）",
                             "甲木": "陆致极《八字命理学·動能分析》p250-251（书中仅示范甲木十二首）",
                             "己土": "转录本漏印寅月一首且有误字，据纸本（子平精粹4 p132／四库存目6 p110）定字补录",
                             "存缺": "120 格全备，无缺",
                             "校勘": "见 references/12_金不换校勘记.md"},
                    "poems": rows}, ensure_ascii=False, indent=1) + "\n")
    print("写入", JSON_PATH)
    if ok:
        refresh_doc(rows)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
