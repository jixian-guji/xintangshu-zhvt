# -*- coding: utf-8 -*-
"""《新唐书》校勘表：逐处列出底本 PUA、上下文、定字与依据。

定字依据来自 pua_align.json（维基文库校本对齐投票）+ 人工复核。
PUA 分两类：单码（PUA_MAP）与 PUA+部件合字（NEXT_MAP，吞后一字符）。
"""
import json
import re
import sys
import io
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import pua_map_xt as PM

VOLS = json.load(open("vols.json", encoding="utf-8"))
ALIGN = {int(r["code"].replace("U+", ""), 16): r for r in
         json.load(open("pua_align.json", encoding="utf-8"))}

rows = []    # (卷, 上文, 原符号, 下文, 定字, 置信, 依据)

for v in VOLS:
    jn = v["juanstr"] + "　" + v["bu"]
    for p in v["paras"]:
        i = 0
        while i < len(p):
            cp = ord(p[i])
            if not (0xE000 <= cp <= 0xF8FF):
                i += 1
                continue
            left = p[max(0, i-8):i]
            right = p[i+1:i+9]
            # 判定单码 or NEXT 合字
            nxt = None
            if i + 1 < len(p) and (cp, p[i+1]) in PM.NEXT_MAP:
                nxt = p[i+1]
                sym = "U+%04X %s" % (cp, nxt)
                fixed = PM.NEXT_MAP[(cp, nxt)]
                raw = p[i:i+2]
                right = p[i+2:i+10]
            else:
                sym = "U+%04X" % cp
                fixed = PM.PUA_MAP.get(cp, "□")
                raw = p[i]
            # 依据
            al = ALIGN.get(cp)
            if al and al["top"]:
                top = al["top"]
                why = "维基校本对齐 %d 票：%s" % (
                    al["n_vote"],
                    "、".join("%s×%d" % tuple(t) for t in top[:3]))
                conf = al["conf"]
            else:
                why = "校本缺字，据部件／文义定（人工复核）"
                conf = "中"
            if fixed == "□":
                why += "；无旁证存阙"
                conf = "低"
            rows.append((jn, left, sym, right, fixed, conf, why))
            i += 2 if nxt else 1

out = []
A = out.append
A("# 《新唐书》全本校勘表\n")
A("底本：殆知阁《新唐书》（北宋·欧阳修、宋祁等撰，简体、带现代标点，225 卷析为 248 段）。")
A("底本以私用区码位（PUA）表疑难字，多为「偏旁＋部件」拆字或字体槽位单码。")
A("定字依据：殆知阁底本与维基文库《新唐书》校本（中华书局点校本排印）逐段对齐，")
A("取每个 PUA 码位对应的正字投票；校本缺字者据底本部件、史文自证与人工复核定字，")
A("无旁证者存阙作「□」，不臆补。\n")

A("## 〇、底本说明\n")
A("- 总目 248 条与正文 248 段卷首一一对应；两条总目漏「第」字（列传一百二、")
A("  列传一百一十四），一条「纪第十」正文作「本纪第十」，均归一化处理。")
A("- 表 15 卷（22 段）底本原貌即作「表格略」，照录不补；表第十五上下存世系文字，正常收录。")
A("- 附录「进新唐书表」为非正文，解析时剥除。")
A("- 卷89（列传第十四）功臣名单有 1 行 GBK 乱码，据维基文库校本补正 95 字。")
A("- 底本 PUA 82 种 561 处，无扩展区生僻字；生成 tex 中 PUA 零残留。\n")

A("## 一、逐处定字（共 %d 处）\n" % len(rows))
A("以下逐处扫描底本 248 段正文所得，是本书**实际命中**的定字。\n")
cc = Counter(r[5] for r in rows)
A("置信分布：" + "｜".join("%s %d" % (k, v) for k, v in cc.most_common()) + "。\n")
A("| # | 卷 | 上文 | 原符号 | 下文 | 定字 | 置信 | 依据 |")
A("|---|---|---|---|---|---|---|---|")
for k, (jn, l, s, r, f, c, w) in enumerate(rows, 1):
    A("| %d | %s | %s | `%s` | %s | **%s** | %s | %s |" % (k, jn, l, s, r, f, c, w))

que = [r for r in rows if r[4] == "□"]
A("\n## 二、阙文存疑（共 %d 处）\n" % len(que))
A("| # | 卷 | 上文 | 原符号 | 下文 |")
A("|---|---|---|---|---|")
for k, (jn, l, s, r, f, c, w) in enumerate(que, 1):
    A("| %d | %s | %s | `%s` | %s |" % (k, jn, l, s, r))

A("\n## 三、PUA 单码定字总表（%d 种）\n" % len(PM.PUA_MAP))
A("| 码位 | 定字 | 校本票数 |")
A("|---|---|---|")
for cp in sorted(PM.PUA_MAP):
    al = ALIGN.get(cp)
    nv = al["n_vote"] if al and al["top"] else "—"
    A("| U+%04X | %s | %s |" % (cp, PM.PUA_MAP[cp], nv))

A("\n## 四、PUA＋部件合字表（%d 组）\n" % len(PM.NEXT_MAP))
A("底本以「PUA 码位＋部件字」两字符表一字（如 `U+E4C0 彖`＝瑑），竖排占两格，须合回吞掉部件。\n")
A("| 底本 | 定字 |")
A("|---|---|")
for k in sorted(PM.NEXT_MAP, key=lambda x: (x[0], x[1])):
    A("| `U+%04X %s` | %s |" % (k[0], k[1], PM.NEXT_MAP[k]))

A("\n## 五、同码异字（按上下文分流）\n")
A("下列码位底本一字多义，维基校本对齐显示两个以上正字，已按 `NEXT_MAP`（部件字）")
A("与 `map_pua` 的上下文规则分别定字，具体命中见第一节逐处表。\n")
A("| 码位 | 校本对齐 top |")
A("|---|---|")
for cp in sorted(ALIGN):
    al = ALIGN[cp]
    if al["top"] and len(al["top"]) >= 2 and al["top"][1][1] >= max(1, al["top"][0][1] // 2):
        A("| U+%04X | %s |" % (cp, "、".join("%s×%d" % tuple(t) for t in al["top"][:5])))

# ---- 六、字母码/方括号码乱码专项修复 ----
import os as _os
_gf_path = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "garbage_fix.json")
if _os.path.exists(_gf_path):
    _gf = json.load(open(_gf_path, encoding="utf-8"))
    A("\n## 六、字母码／方括号码乱码专项修复（%d 处）\n" % len(_gf["fixes"]))
    A("底本混入西里尔/希腊字母（ρ、ь、щ、ъ、ы、ш、ч、ю、Я）与方括号码")
    A("（`[QXDV]`、`[B124~126]`），系编码误码。据维基文库校本逐处定字；")
    A("校本自身亦缺者作 □ 阙文。武则天造字（𠀑埊𡆠等）多属扩展 B/C 区，")
    A("字体无字形，除「埊」外一律作 □。\n")
    A("| 段 | 卷 | 底本原貌 | 定字 | 依据 | 置信 |")
    A("|---|---|---|---|---|---|")
    for fx in _gf["fixes"]:
        seg = fx["seg"]
        juan = VOLS[seg - 1]["juanstr"] if seg - 1 < len(VOLS) else "?"
        A("| %d | %s | `%s` | %s | %s | %s |" %
          (seg, juan, fx["old"], fx["new"], fx["src"], fx["conf"]))

open("校勘表.md", "w", encoding="utf-8").write("\n".join(out))
print("定字 %d 处｜阙文 %d 处｜单码表 %d｜合字表 %d" %
      (len(rows), len(que), len(PM.PUA_MAP), len(PM.NEXT_MAP)))
print("置信：" + "｜".join("%s %d" % (k, v) for k, v in cc.most_common()))
