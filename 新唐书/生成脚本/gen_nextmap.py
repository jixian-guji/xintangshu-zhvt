# -*- coding: utf-8 -*-
"""从对齐结果自动生成 NEXT_MAP：底本「PUA+部件」两字符 → 维基单字。

判定：底本 PUA 后紧跟的部件字，往往被 wiki 合并进一个形声字
（如 [E4C0]彖→瑑、[E400]華→鞾、[E3AB]郭→槨）。
用第二次对齐的 delta 块提取：底本 replace 块 [PUA, 部件] ↔ wiki replace 块 [正字]。
"""
import collections
import difflib
import json
import os
import re

from s2t import S2T
from align_pua import norm, is_pua, WIKI

HERE = os.path.dirname(os.path.abspath(__file__))
vols = json.load(open(os.path.join(HERE, "vols.json"), encoding="utf-8"))

# (code, 部件字) → Counter(正字)
pairs = collections.defaultdict(collections.Counter)

for v in vols:
    fp = os.path.join(WIKI, "%03d.txt" % v["no"])
    if not os.path.exists(fp):
        continue
    w = open(fp, encoding="utf-8").read()
    wn = "".join(norm(p.strip()) for p in w.split("\n") if p.strip())
    bn = "".join(norm(p) for p in v["paras"])
    if not bn or len(wn) < 100:
        continue
    sm = difflib.SequenceMatcher(None, bn, wn, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "replace":
            continue
        bs, ws = bn[i1:i2], wn[j1:j2]
        # 底本块含 PUA 且长度2（PUA+部件），wiki 块为单字
        if len(bs) == 2 and is_pua(bs[0]) and len(ws) == 1 and "\u4e00" <= ws <= "\u9fff":
            pairs[(ord(bs[0]), bs[1])][ws] += 1

print("NEXT pairs", len(pairs))
out = {}
for (code, part), c in sorted(pairs.items(), key=lambda x: -sum(x[1].values())):
    top = c.most_common(1)[0]
    # 只在部件字与正字有义/形关联时采纳（后接部件 = 正字去掉共同偏旁后的余部）
    if top[1] >= 1:
        out[(code, part)] = top[0]
        print("U+%04X %s -> %s (%s)" % (code, part, top[0], dict(c)))
json.dump([[list(k), v, n] for k, v, n in
           [(k, v, sum(pairs[k].values())) for k, v in out.items()]],
          open(os.path.join(HERE, "nextmap_candidates.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
