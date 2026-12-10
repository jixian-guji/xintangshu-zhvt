# -*- coding: utf-8 -*-
"""用维基文库校本自动对齐，提取每个 PUA 码位对应的正字。

思路：
  底本简体，维基繁体。先把底本段简转繁（S2T 字典），再把标点归一，
  用 difflib.SequenceMatcher 对齐底本字符序列与维基字符序列；
  底本某位为 PUA 时，看它在维基中被替换成什么字 → 累积投票。
  因为 PUA 会在匹配块中被视作 mismatch，取其前后各 6 字的锚点定位。
"""
import collections
import difflib
import json
import os
import re

from s2t import S2T

HERE = os.path.dirname(os.path.abspath(__file__))
vols = json.load(open(os.path.join(HERE, "vols.json"), encoding="utf-8"))
WIKI = os.path.join(HERE, "wiki")

# 标点归一：底本/维基标点差异不参与对齐
PUNC_MAP = str.maketrans({
    "，": ",", "、": ",", "；": ",", "：": ":", "。": ".", "！": ".", "？": ".",
    "“": "「", "”": "」", "‘": "「", "’": "」", "《": "〈", "》": "〉",
    "（": "(", "）": ")", "【": "[", "】": "]", "—": "-", "…": ".",
    "　": "", " ": "", "\t": "", "\n": "",
})
# 维基专用标记残留
WIKI_NOISE = re.compile(r"[●○◎&#;*^|]")


def norm(s, convert=True):
    if convert:
        s = "".join(S2T.get(c, c) for c in s)
    s = s.translate(PUNC_MAP)
    s = WIKI_NOISE.sub("", s)
    return s


def is_pua(c):
    return 0xE000 <= ord(c) <= 0xF8FF


def aln_one(base, wiki):
    """返回 base位置 → (wiki_char_or_None, wiki位置) 用于 PUA 定位与取上下文。"""
    sm = difflib.SequenceMatcher(None, base, wiki, autojunk=False)
    out = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i1, i2):
                out[k] = (base[k], j1 + (k - i1))
        elif tag in ("replace", "delete"):
            for k in range(i1, i2):
                j = j1 + (k - i1)
                out[k] = (wiki[j] if j < j2 else None, j)
        elif tag == "insert":
            pass
    return out


def main():
    votes = collections.defaultdict(collections.Counter)  # code → Counter(正字)
    ctxs = collections.defaultdict(list)
    no_wiki = 0
    aligned = 0
    for v in vols:
        fp = os.path.join(WIKI, "%03d.txt" % v["no"])
        if not os.path.exists(fp):
            no_wiki += 1
            continue
        wtext = open(fp, encoding="utf-8").read()
        # 维基文本按段切（空行分段）
        wparas = [p.strip() for p in wtext.split("\n") if p.strip()]
        wnorm = [norm(p) for p in wparas]
        wjoined = "".join(wnorm)
        if len(wjoined) < 100:
            no_wiki += 1
            continue
        # 底本段（不含卷首标题行，paras 已排除）
        bparas = [norm(p) for p in v["paras"]]
        bjoined = "".join(bparas)
        if not bjoined:
            continue
        # 全局对齐
        mapb = aln_one(bjoined, wjoined)
        aligned += 1
        for idx, ch in enumerate(bjoined):
            if not is_pua(ch):
                continue
            hit = mapb.get(idx)
            if not hit:
                continue
            wc, wpos = hit
            if wc and not is_pua(wc) and ("\u4e00" <= wc <= "\u9fff" or wc in "□"):
                votes[ord(ch)][wc] += 1
                if len(ctxs[ord(ch)]) < 6:
                    ctxs[ord(ch)].append({
                        "juan": v["juanstr"],
                        "base": bjoined[max(0, idx-10):idx+11],
                        "wiki": wjoined[max(0, wpos-10):wpos+11],
                        "char": wc,
                    })
    print("aligned vols", aligned, "no wiki", no_wiki)
    print("PUA codes with votes", len(votes))
    # 输出定字建议
    result = []
    for code in sorted(votes, key=lambda c: -sum(votes[c].values())):
        c = votes[code]
        top = c.most_common(6)
        conf = "高" if top[0][1] >= 3 and top[0][1] >= 2 * (top[1][1] if len(top) > 1 else 0) else ("中" if top[0][1] >= 2 else "低")
        result.append({
            "code": "U+%04X" % code,
            "n_vote": sum(c.values()),
            "top": [[ch, n] for ch, n in top],
            "conf": conf,
            "ctxs": ctxs[code][:4],
        })
    json.dump(result, open(os.path.join(HERE, "pua_align.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for r in result[:45]:
        print(r["code"], r["n_vote"], r["conf"], r["top"][:4])


if __name__ == "__main__":
    main()
