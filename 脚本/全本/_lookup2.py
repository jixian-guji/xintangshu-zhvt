import os
checks = [
    (66, '殷遥'), (66, '談'),
    (121, '夷狄野心'), (121, '仁師'),
    (183, '逐奔馬'), (183, '走逐'),
    (215, '緱山'), (248, '高駢'), (248, '城已陷'),
]
for no, kw in checks:
    fp = 'wiki/%03d.txt' % no
    w = open(fp, encoding='utf-8').read()
    found = False
    for line in w.split('\n'):
        if kw in line:
            i = line.find(kw)
            print('段%d [%s]: %s' % (no, kw, repr(line[max(0,i-45):i+50])))
            found = True; break
    if not found:
        print('段%d [%s] NOT FOUND' % (no, kw))
