# -*- coding: utf-8 -*-
"""从对齐结果（pua_align.json + nextmap_candidates.json）生成 pua_map_xt.py。

定字机制：
  NEXT_MAP  底本「PUA+部件」两字符 → 维基合字（如 [E4C0]彖→瑑），优先匹配并吞掉部件
  PUA_MAP   单码默认字（校本对齐投票 top1），无 NEXT 命中时用
  RULES     同码异字上下文分流（保留给人工复核）
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
align = json.load(open(os.path.join(HERE, "pua_align.json"), encoding="utf-8"))
try:
    nextc = json.load(open(os.path.join(HERE, "nextmap_candidates.json"), encoding="utf-8"))
except FileNotFoundError:
    nextc = []

# 人工复核覆盖（code→字）：校本对齐无票者，据校本/部件/文义定字
OVERRIDE = {
    0xE0CB: "㽅",   # 簋一、簠一、㽅一、俎一（卷12 礼乐志，维基校本作㽅）
    0xE148: "㝏",   # 衙门都将李㝏反（卷8，维基校本作㝏）
    0xE182: "㚟",   # 王君{㚟大}＝王君㚟（卷216上，维基校本作㚟）
    0xE3FE: "䱹",   # 土贡黄鱼䱹（卷39；䱹＝鲊，藏鱼）
    0xE85F: "鴆",   # 捕鴆、翠鸟（卷180；鴆鸟与翠鸟并贡）
    0xE85D: "鴆",   # 同上「」另一码
    0xE839: "羶",   # 自辱羶腥／事羶羝为大神（羝＝公羊）
    0xE402: "委",   # 委责无仓卒之危（底本拆 [E402]禾，校本缺，据文义委）
    0xE4A6: "紓",   # 紓多难／紓祓荒荼（校本缺前字，据文义）
    0xE4B1: "凶",   # 甲作食𣧑（校本作𣧑，扩展B无字形，以底本部件「凶」代，出校勘表）
    0xE482: "鵊",   # 怀州鵊巢（校本缺，底本部件鵊）
    0xE433: "檗",   # 黄檗（卷41 土贡；黄蘖/黄檗）
    0xE434: "沇",   # 石沇江（卷41；水名，校本缺）
    0xE43D: "簟",   # 竹簟（卷48；袽塞竹簟，校本缺）
    0xE254: "变",   # 变河禄命（卷59 艺文志；《变河禄命》，校本缺）
    0xE807: "艺",   # 罗艺（卷86「击罗[E807]，举悉兵援之」，罗艺/罗士信上下文待核）
    0xE836: "服",   # {箭服}＝箭服（卷121，底本{PUA服}，校本「負房」异文）
    0xE47D: "斝",   # 玉斝（卷211 坛置银盘金匜玉斝，校本缺）
    0xE4A3: "□",    # 护门□（卷225下，校本作「護門」无此字，存阙出校勘表）
}
# NEXT_MAP 人工排除（冲突项）
NEXT_EXCLUDE = set()
# 人工补充 NEXT（PUA+部件→合字，自动对齐漏抓的）
MANUAL_NEXT = {
    (0xE4B1, "凶"): "凶",   # 甲作食[𣧑]，吞部件凶，以凶代
    (0xE182, "大"): "㚟",
    (0xE839, "亶"): "羶",
    (0xE839, "原"): "羶",
    (0xE85F, ""): "鴆",
    (0xE85D, ""): "鴆",
    (0xE3FE, "差"): "䱹",
    (0xE3FE, "昔"): "䱹",
    (0xE3FE, "曷"): "䱹",
    (0xE4A6, "多"): "紓",
    (0xE4A6, "祓"): "紓",
}

L = []
A = L.append
A("# -*- coding: utf-8 -*-")
A('"""《新唐书》专用 PUA 定字表（维基文库校本自动对齐生成）。')
A("")
A("底本 PUA 82 种 561 处。定字依据：殆知阁底本 ↔ 维基文库校本（中华书局点校本排印）")
A("逐段 SequenceMatcher 对齐。NEXT_MAP 处理「PUA+部件→合字」，PUA_MAP 为单码默认字。")
A('"""')
A("")
A("LAT_MAP = {}")
A("PAIR_MAP = {}")
A("BARE_MAP = {}")
A("SPLIT_MAP = {}")
A("CHAR_FIX = {}")
A("OCR_MAP = {}")
A("REPEAT_MARK = {}")
A("")
A("# ============ PUA + 部件 → 合字（优先匹配，吞掉后一个部件字） ============")
A("NEXT_MAP = {")
seen_next = set()
for k, v, n in nextc:
    code, part = k
    if (code, part) in NEXT_EXCLUDE:
        continue
    A("    (0x%04X, %s): %s,  # %s 处" %
      (code, json.dumps(part, ensure_ascii=False), json.dumps(v, ensure_ascii=False), n))
    seen_next.add(code)
for (code, part), v in MANUAL_NEXT.items():
    A("    (0x%04X, %s): %s,  # 人工补" %
      (code, json.dumps(part, ensure_ascii=False), json.dumps(v, ensure_ascii=False)))
    seen_next.add(code)
A("}")
A("")
A("# ============ PUA 单码默认字 ============")
A("PUA_MAP = {")
done = set()
for r in align:
    code = int(r["code"].replace("U+", ""), 16)
    top = r["top"]
    if code in OVERRIDE:
        ch = OVERRIDE[code]
        note = "人工复核"
    elif top:
        ch = top[0][0]
        note = "%s 票，次选 %s [%s]" % (
            r["n_vote"], ",".join("%s×%d" % tuple(t) for t in top[1:4]), r["conf"])
    else:
        ch = "□"
        note = "无校本旁证"
    mark = " (NEXT优先)" if code in seen_next else ""
    A("    0x%04X: %s,  # %s%s" % (code, json.dumps(ch, ensure_ascii=False), note, mark))
    done.add(code)
# 补入不在 align（校本无票）但人工已定的码位
for code, ch in OVERRIDE.items():
    if code not in done:
        A("    0x%04X: %s,  # 人工定字（校本无票）" %
          (code, json.dumps(ch, ensure_ascii=False)))
A("}")
A("")
A("# ============ 同码异字上下文规则（人工复核备用） ============")
A("RULES = [")
for r in align:
    top = r["top"]
    if len(top) >= 2 and top[1][1] >= max(1, top[0][1] // 2):
        for c in r["ctxs"][:2]:
            A("    # %s top=%s ctx=%s" % (r["code"], top[:3], c["base"]))
A("]")
A("")
A("_RULES = sorted(RULES, key=lambda r: -len(r[1]))")
A("")
A("")
A("def map_pua(s):")
A("    out = []")
A("    i = 0")
A("    while i < len(s):")
A("        ch = s[i]")
A("        code = ord(ch)")
A("        if 0xE000 <= code <= 0xF8FF:")
A("            # 1) 上下文规则")
A("            hit = None")
A("            for pat, repl in _RULES:")
A("                if pat in s[max(0, i-12):i+13]:")
A("                    hit = repl")
A("                    break")
A("            # 2) PUA+部件合字（吞掉后一字符）")
A("            if hit is None and i+1 < len(s) and (code, s[i+1]) in NEXT_MAP:")
A("                hit = NEXT_MAP[(code, s[i+1])]")
A("                out.append(hit)")
A("                i += 2")
A("                continue")
A("            # 3) 单码默认")
A("            out.append(hit if hit else PUA_MAP.get(code, ch))")
A("        else:")
A("            out.append(ch)")
A("        i += 1")
A("    return ''.join(out)")
A("")
open(os.path.join(HERE, "pua_map_xt.py"), "w", encoding="utf-8").write("\n".join(L))
print("generated pua_map_xt.py: %d PUA, %d NEXT" % (len(align), len(nextc)))
