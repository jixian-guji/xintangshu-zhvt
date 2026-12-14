import json, collections
vols = json.load(open('vols.json', encoding='utf-8'))
def is_cyr(ch):
    o = ord(ch)
    return 0x370 <= o <= 0x3ff or 0x400 <= o <= 0x4ff or o == 0x042f
cc = collections.Counter()
locc = collections.defaultdict(list)
for v in vols:
    for pi, p in enumerate(v['paras']):
        for j, ch in enumerate(p):
            if is_cyr(ch):
                cc[ch] += 1
                locc[ch].append((v['no'], v['juanstr'], p[max(0,j-12):j+13]))
print('=== 字母乱码 %d种 %d处 ===' % (len(cc), sum(cc.values())))
for k, n in cc.most_common():
    print('U+%04X %s ×%d | %s | %s' % (ord(k), k, n, locc[k][0][1], locc[k][0][2]))
