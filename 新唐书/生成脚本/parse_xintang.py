# -*- coding: utf-8 -*-
"""《新唐书》底本解析器：殆知阁 史藏/正史/新唐书.txt → vols.json

底本结构：
  1. 开头 248 行「卷X 部类第N」为总目；两条总目漏「第」字（列传一百二、
     列传一百一十四），一条「纪第十」正文作「本纪第十」，均归一化处理。
  2. 正文卷首为「部类第N[　篇名]」，248 卷；两卷卷首漏「第」字
     （列传一百二、列传一百一十四，与总目一致）。
  3. 正文段以两个全角空格起行；卷末个别行「　」填充。
  4. 论赞「赞曰」149 处，多已独立成段（137/146），夹在段中时切段。
  5. 「附录　进新唐书表」为非正文，剥除。
  6. 卷114（列传第十四）功臣名单有 1 行 GBK 乱码，另置专项修复。
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = "C:/git/daizhigev20/史藏/正史/新唐书.txt"

CN = "〇零一二三四五六七八九十百"
TOC_RE = re.compile(r"^卷([%s]+)([上中下]?)\s+(本纪|纪|志|表|列传|列伟)第?([%s]+)([上中下]?)$" % (CN, CN))
HEAD_RE = re.compile(r"^(本纪|纪|志|表|列传|列伟)第?([%s]+)([上中下]?)(?:[\u3000 ]+(.*))?$" % CN)
LUN_KW = r"赞曰"
LUN_SPLIT = re.compile(r"(?=%s)" % LUN_KW)


def cn2int(s):
    d = {c: i for i, c in enumerate("〇一二三四五六七八九")}
    d["零"] = 0
    if not s:
        return 0
    if s == "十":
        return 10
    if "百" in s:
        a, _, b = s.partition("百")
        h = (d.get(a, 0) if a else 1) * 100
        return h + (cn2int(b) if b else 0)
    if "十" in s:
        a, _, b = s.partition("十")
        t = (d.get(a, 1) if a else 1) * 10
        return t + (d.get(b, 0) if b else 0)
    return d.get(s, 0)


def int2cn(n):
    d = "〇一二三四五六七八九"
    if n < 10:
        return d[n]
    if n < 20:
        return "十" + (d[n % 10] if n % 10 else "")
    if n < 100:
        return d[n // 10] + "十" + (d[n % 10] if n % 10 else "")
    return str(n)


def normcls(c):
    return {"本纪": "本纪", "纪": "本纪", "列伟": "列传", "列傳": "列传"}.get(c, c)


def parse():
    lines = open(SRC, encoding="utf-8").read().split("\n")

    # ---- 总目 ----
    toc, last = [], -1
    for i, l in enumerate(lines):
        m = TOC_RE.match(l.strip())
        if m:
            juan, jsuf, cls, seq, ssuf = m.groups()
            toc.append((juan, jsuf, normcls(cls), seq, ssuf))
            last = i
        elif toc and i > last + 1:
            break
    assert len(toc) == 248, "目录 %d 条，应为 248" % len(toc)

    # ---- 正文卷首 ----
    heads = []
    for i in range(last + 1, len(lines)):
        t = lines[i].strip()
        if not t or len(t) > 60:
            continue
        m = HEAD_RE.match(t)
        if m:
            cls, seq, suf, name = m.groups()
            heads.append((i, normcls(cls), seq, suf, (name or "").strip()))
    assert len(heads) == len(toc), "目录 %d 条 vs 正文 %d 段" % (len(toc), len(heads))

    vols = []
    for k, (i, cls, seq, suf, name) in enumerate(heads):
        juan, jsuf, tcls, tseq, tsuf = toc[k]
        if (cn2int(seq), suf, cls) != (cn2int(tseq), tsuf, tcls):
            raise SystemExit("第 %d 段不符：目录 卷%s%s %s第%s%s / 正文 %s第%s%s"
                             % (k + 1, juan, jsuf, tcls, tseq, tsuf, cls, seq, suf))

        nxt = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        paras = []
        for l in lines[i + 1:nxt]:
            t = l.strip()
            if not t:
                continue
            if t.startswith(("附录", "●附录")):
                break
            paras.append(t)

        # 论赞切段：赞曰 夹在段中时单独成段
        cut = []
        for p in paras:
            idx = [m.start() for m in LUN_SPLIT.finditer(p)]
            if not idx or (len(idx) == 1 and idx[0] == 0):
                cut.append(p)
                continue
            bounds = idx if idx[0] == 0 else [0] + idx
            for a, b in zip(bounds, bounds[1:] + [len(p)]):
                cut.append(p[a:b].strip())
        paras = [p for p in cut if p]

        bu = cls + "第" + seq + suf
        title = bu + ("　" + name if name else "")
        short = cls + int2cn(cn2int(seq)) + suf
        vols.append({
            "no": k + 1,
            "juanstr": "卷" + juan + jsuf,
            "bu": bu,
            "title": title,
            "short": short,
            "paras": paras,
        })
    # ---- 专项修复：段102（卷89 列传第十四）功臣名单 GBK 乱码 ----
    # 底本「左领」后至「、志玄」前 95 字为 GBK 误码，据维基文库校本补正。
    for v in vols:
        if v["no"] == 102:
            for pi, p in enumerate(v["paras"]):
                if "惺椤" in p:
                    a = p.find("左领") + len("左领")
                    b = p.find("、志玄")
                    new = ("军大将军、卢国公知节，礼部尚书、永兴郡公世南，"
                           "户部尚书、渝国公政会，户部尚书、莒国公俭，"
                           "兵部尚书、英国公勣，并叔宝，并图形凌烟阁。"
                           "高宗永徽六年，遣使致祭名臣图形凌烟阁者凡七人，徵、士廉、瑀")
                    v["paras"][pi] = p[:a] + new + p[b:]
    # ---- 专项修复：字母码/方括号码乱码（garbage_fix.json，据维基校本定字）----
    gf = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     "garbage_fix.json"), encoding="utf-8"))
    for fx in gf["fixes"]:
        seg, old, new = fx["seg"], fx["old"], fx["new"]
        hit = 0
        for v in vols:
            if v["no"] != seg:
                continue
            for pi, p in enumerate(v["paras"]):
                if old in p:
                    v["paras"][pi] = p.replace(old, new)
                    hit += 1
        if hit != 1:
            raise SystemExit("乱码修复命中数异常：段%d %r 命中 %d 次" % (seg, old, hit))
    return vols


def main():
    vols = parse()
    json.dump(vols, open(os.path.join(HERE, "vols.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    han = re.compile(r"[\u4e00-\u9fff]")
    tot = sum(len(han.findall("".join(v["paras"]))) for v in vols)
    print("段数", len(vols), "首", vols[0]["juanstr"], vols[0]["title"],
          "末", vols[-1]["juanstr"], vols[-1]["title"])
    print("正文汉字", tot)
    print("空段卷", [(v["no"], v["juanstr"]) for v in vols if not v["paras"]])
    print("有篇名", sum(1 for v in vols if v["title"] != v["bu"]),
          "无篇名", sum(1 for v in vols if v["title"] == v["bu"]))
    lun = sum(1 for v in vols for p in v["paras"] if re.match(r"^(%s)" % LUN_KW, p))
    print("赞曰独立段", lun)
    ws = [len(han.findall("".join(v["paras"]))) for v in vols]
    print("总字数(含卷首)", sum(ws), "卷数", len(ws))
    # 分类字数
    from collections import defaultdict
    cat = defaultdict(int)
    for v in vols:
        c = re.match(r"^(本纪|志|表|列传)", v["bu"]).group(1)
        cat[c] += ws[v["no"] - 1]
    print("分类字数", dict(cat))


if __name__ == "__main__":
    main()
