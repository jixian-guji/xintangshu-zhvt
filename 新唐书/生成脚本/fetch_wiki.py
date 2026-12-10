# -*- coding: utf-8 -*-
"""批量下载维基文库《新唐书》校本 raw 文本到 wiki/ 目录（按底本卷号命名）。"""
import json
import os
import re
import ssl
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "wiki")
os.makedirs(OUT, exist_ok=True)
CTX = ssl._create_unverified_context()
UA = {"User-Agent": "Mozilla/5.0 (zhvt-collation)"}

# 底本 juanstr → 维基页名
titles = json.load(open(os.path.join(HERE, "wiki_titles.json"), encoding="utf-8"))
tset = set(titles)


def wiki_title_for(juan, jsuf):
    """juan='二百二十五' jsuf='下' → 新唐书/卷225下（维基用阿拉伯数字）"""
    from parse_xintang import cn2int
    n = cn2int(juan)
    for name in ("新唐書/卷%03d%s" % (n, jsuf),
                 "新唐書/卷%03d" % n,
                 "新唐書/卷%d%s" % (n, jsuf),
                 "新唐書/卷%d" % n):
        if name in tset:
            return name
    return None


def raw(title):
    url = "https://zh.wikisource.org/w/index.php?title=%s&action=raw" % urllib.parse.quote(title)
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(3):
        try:
            return urllib.request.urlopen(req, timeout=30, context=CTX).read().decode("utf-8")
        except Exception as e:
            if attempt == 2:
                raise
            time.sleep(1.5 * (attempt + 1))


def clean_wiki(t):
    """剥除 wiki 模板、校勘记、引用标记，保留正文。"""
    t = re.sub(r"\{\{Textquality[^}]*\}\}", "", t)
    # header 模板（可能多行）
    t = re.sub(r"\{\{header[\s\S]*?\n\}\}", "", t, count=1)
    t = re.sub(r"\{\{[^{}]*\}\}", "", t)  # 剩余简单模板
    t = re.sub(r"\[\[[^\]|]+\|([^\]]+)\]\]", r"\1", t)  # [[a|b]] → b
    t = re.sub(r"\[\[([^\]]+)\]\]", r"\1", t)  # [[a]] → a
    t = re.sub(r"\[https?://[^\s]+\s+([^\]]+)\]", r"\1", t)
    t = re.sub(r"<ref[^>]*>[\s\S]*?</ref>", "", t)
    t = re.sub(r"<[^>]+>", "", t)
    # 校勘记段落
    idx = t.find("==校勘記==")
    if idx < 0:
        idx = t.find("==校勘记==")
    if idx >= 0:
        t = t[:idx]
    return t


def main():
    from parse_xintang import parse
    vols = parse()
    manifest = []
    for v in vols:
        m = re.match(r"^卷([一二三四五六七八九十百零〇]+)([上中下]?)$", v["juanstr"])
        juan, jsuf = m.group(1), m.group(2)
        wt = wiki_title_for(juan, jsuf)
        rec = {"no": v["no"], "juanstr": v["juanstr"], "wiki": wt}
        if not wt:
            print("NO WIKI", v["no"], v["juanstr"])
            manifest.append(rec)
            continue
        fp = os.path.join(OUT, "%03d.txt" % v["no"])
        if os.path.exists(fp) and os.path.getsize(fp) > 100:
            manifest.append(rec)
            continue
        try:
            t = raw(wt)
            open(fp, "w", encoding="utf-8").write(clean_wiki(t))
            rec["len"] = len(t)
            print("OK", v["no"], v["juanstr"], wt, len(t))
        except Exception as e:
            rec["error"] = str(e)[:80]
            print("FAIL", v["no"], v["juanstr"], wt, repr(e)[:80])
        manifest.append(rec)
        time.sleep(0.25)
    json.dump(manifest, open(os.path.join(HERE, "wiki_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("downloaded", sum(1 for r in manifest if "len" in r), "/", len(manifest))


if __name__ == "__main__":
    main()
