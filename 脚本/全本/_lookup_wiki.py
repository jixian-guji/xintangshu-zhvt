import os
checks = [
    (45, '水兕甲'), (45, '乌节米'),
    (66, '长洲尉'), (88, '碏'), (89, '十有二文'),
    (121, '铠仗'), (128, '胡床'), (183, '不胜衣'),
    (215, '孟津'), (236, '沙氏'), (248, '万五千'),
]
for no, kw in checks:
    fp = 'wiki/%03d.txt' % no
    if not os.path.exists(fp):
        print('段%d nofile' % no); continue
    w = open(fp, encoding='utf-8').read()
    found = False
    for line in w.split('\n'):
        if kw in line:
            i = line.find(kw)
            print('段%d [%s]: %s' % (no, kw, repr(line[max(0,i-30):i+55])))
            found = True; break
    if not found:
        print('段%d [%s] NOT FOUND' % (no, kw))
