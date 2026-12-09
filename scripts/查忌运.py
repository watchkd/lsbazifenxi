#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""查调候用神与忌运（数据源：references/02_调候.md 表5.3 / 表10.2）

用法：
  python 查忌运.py --gan 庚 --zhi 亥
  python 查忌运.py --bazi "甲子 乙亥 庚戌 癸未"
  python 查忌运.py --bazi "甲子 乙亥 庚戌 癸未" --luck "丙子,丁丑,戊寅,己卯,庚辰,辛巳,壬午"

输出分三层：用神（表5.3，取用以此为准）｜ 忌运（表10.2，梁氏择要）｜ 补判（剋/合/冲用神或日主，表未列者）
"""
import argparse
import os
import re
import sys

GAN = '甲乙丙丁戊己庚辛壬癸'
ZHI = '寅卯辰巳午未申酉戌亥子丑'          # 表列序：寅=正月
ZHI2M = {z: i for i, z in enumerate(ZHI)}
# 剋：键克值
KE = {'甲': '戊己', '乙': '戊己', '丙': '庚辛', '丁': '庚辛', '戊': '壬癸',
      '己': '壬癸', '庚': '甲乙', '辛': '甲乙', '壬': '丙丁', '癸': '丙丁'}
HE = [set('甲己'), set('乙庚'), set('丙辛'), set('丁壬'), set('戊癸')]
CHONG = [set('甲庚'), set('乙辛'), set('丙壬'), set('丁癸')]

HERE = os.path.dirname(os.path.abspath(__file__))
DOC = os.path.join(HERE, '..', 'references', '02_调候.md')


def load_tables():
    s = open(DOC, encoding='utf-8').read()
    use, ji = {}, {}
    blk = s.split('## 三、调候用神表')[1].split('**抽查验算')[0]
    for line in blk.split('\n'):
        if re.match(r'^\| [%s] \|' % GAN, line):
            c = [x.strip() for x in line.strip().strip('|').split('|')]
            use[c[0]] = c[1:]
    blk = s.split('## 四、调候忌运表')[1].split('### 怎么用')[0]
    for line in blk.split('\n'):
        if re.match(r'^\| [%s] \|' % GAN, line):
            c = [x.strip() for x in line.strip().strip('|').split('|')]
            ji[c[0]] = c[1:]
    return use, ji


def gans(x):
    return [ch for ch in x if ch in GAN]


def why(bad, targets):
    """某个天干为何是忌：只因它剋/合/冲【调候用神】才计（原书口径）。
    一柱多字皆属并列，不排先后。"""
    out = []
    for t in targets:
        if t in KE.get(bad, ''):
            out.append('%s剋%s' % (bad, t))
        if set(bad + t) in HE:
            out.append('%s合%s' % (bad, t))
        if set(bad + t) in CHONG:
            out.append('%s冲%s' % (bad, t))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bazi', help='四柱，如 "甲子 乙亥 庚戌 癸未"')
    ap.add_argument('--gan', help='日干')
    ap.add_argument('--zhi', help='月支')
    ap.add_argument('--luck', help='大运干支，逗号分隔')
    a = ap.parse_args()

    if a.bazi:
        ps = a.bazi.replace(',', ' ').split()
        if len(ps) != 4:
            sys.exit('四柱须四组，如 "甲子 乙亥 庚戌 癸未"')
        gan, zhi = ps[2][0], ps[1][1]
    elif a.gan and a.zhi:
        gan, zhi = a.gan, a.zhi
    else:
        sys.exit('给 --bazi 或 --gan/--zhi')

    if gan not in GAN or zhi not in ZHI:
        sys.exit('日干或月支有误：%s %s' % (gan, zhi))

    use, ji = load_tables()
    i = ZHI2M[zhi]
    yong = gans(use[gan][i])
    taboo = ji[gan][i]
    tg = gans(taboo)

    print('日干 %s ／ 月支 %s' % (gan, zhi))
    print('  调候用神（表5.3）：%s   ← 取用以此为准' % ''.join(yong))
    print('  忌运（表10.2）：%s   ← 梁氏择要，非穷举' % (taboo or '（原表空白）'))

    extra = []
    for g in GAN:
        if g in tg or g in yong:
            continue
        r = why(g, yong)
        if r:
            extra.append((g, r))
    if extra:
        print('  补判（剋/合/冲调候用神，表未列）：' + '；'.join(
            '%s（%s）' % (g, '、'.join(r[:2])) for g, r in extra))

    if a.luck:
        print('\n大运逐柱：')
        for col in a.luck.replace('，', ',').split(','):
            col = col.strip()
            if len(col) < 2:
                continue
            g2, z2 = col[0], col[1]
            flags = []
            if z2 in tg:
                flags.append('忌（表列）')
            if g2 in tg:
                flags.append('忌（表列·干）')
            if not flags:
                r = why(g2, yong) if g2 in GAN else []
                if r:
                    flags.append('补判忌：' + '、'.join(r[:2]))
            if g2 in yong:
                flags.insert(0, '用神%s透' % g2)
            if z2 == zhi:
                flags.append('伏吟月支')
            if set(g2 + zhi) in CHONG:
                flags.append('与月支相冲')
            if g2 in GAN and zhi in KE.get(g2, ''):
                flags.append('天干剋月支')
            print('  %s  %s' % (col, ' ｜ '.join(flags) if flags else '—'))


if __name__ == '__main__':
    main()
