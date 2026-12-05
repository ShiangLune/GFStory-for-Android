# -*- coding: utf-8 -*-
"""从 playorder.json 生成按「指北顺序」排好的章节索引 chapters.json

输出结构：
{
  "chapters": [
    {"name": "开局剧情", "cls": "mainline",
     "sections": [{"name": "第 1 节", "file": "startavg/start0.txt", "pos": 1}]},
    ...
  ]
}
顺序 = 播放序列顺序（同章节内的小节也按播放顺序），与自动续播完全一致。
"""
import json, io, collections

src = json.load(io.open('/root/work/app/assets/web/playorder.json', encoding='utf-8'))

rows = []
for f, m in src.items():
    rows.append((m.get('pos', 0), m.get('chapter') or '未命名',
                 m.get('cls') or 'mainline', m.get('section') or f, f,
                 bool(m.get('branch'))))
rows.sort()

chapters = collections.OrderedDict()
for pos, ch, cls, sec, f, br in rows:
    key = (cls, ch)
    if key not in chapters:
        chapters[key] = {'name': ch, 'cls': cls, 'sections': []}
    chapters[key]['sections'].append(
        {'name': sec, 'file': f, 'pos': pos, 'branch': br})

out = {'chapters': list(chapters.values())}
io.open('/root/work/app/assets/web/chapters.json', 'w', encoding='utf-8').write(
    json.dumps(out, ensure_ascii=False, separators=(',', ':')))

n_sec = sum(len(c['sections']) for c in out['chapters'])
print('章节', len(out['chapters']), '小节', n_sec)
for c in out['chapters'][:6]:
    print('  %-28s %-9s %d 节' % (c['name'], c['cls'], len(c['sections'])))
print('  ...')
print('文件大小', len(io.open('/root/work/app/assets/web/chapters.json', encoding='utf-8').read()))