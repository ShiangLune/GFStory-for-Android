#!/usr/bin/env python3
"""按 NGA 指北顺序生成播放序列，并在活动剧情插入处生成分支。

顺序来源：
  - ogas_table.json（官方章节开启顺序，53 行，含衔接备注）
  - 指北要点：序章最前、EP.0 提到 EP.1 前、活动按时间线插入主线

分类：
  mainline（主线，不可跳过）:
      EP.0~EP.14 整数战役、塌缩点(10.5)、有序紊流(10.75)、异构体(11.5)、
      裂变链接(11.75)、偏振光(12.5)、双联乱数(13.25)、镜像论(13.5)、
      熵减焓增(13.75)、静风点(13.8)、纵向应变(13.9)、慢休克(14)、EP.15.x
  activity（支线活动，可跳过）:
      魔方行动(5.5)、失温症(7.5)、盲拆法则(7.75)、深层映射(8.5)、
      沙罗蚀相(13.95)、全部联动(colab)、小型活动(event)、
      心智升级/皮肤/羁绊/周年/帮助

分支：主线章节结束时，若按指北顺序下一步是活动，则提供
      「进入活动」与「跳过活动，直接下一章主线」两个选择。
"""
import json, re, os

CH = '/root/work/chapters.json'
OGAS = '/root/work/raw/ogas_table.json'
OUT = '/root/work/app/assets/web/playorder.json'

ch = json.load(open(CH))
rows = json.load(open(OGAS))
main = ch['main']

# ---------- 1. 建立 EP 索引 ----------
by_ep = {}
for c in main:
    m = re.match(r'EP\.\s*([0-9.]+)\s', c['name'])
    if m:
        by_ep[m.group(1)] = c
start = main[0]  # 开局剧情

CN = {'零': '0', '一': '1', '二': '2', '三': '3', '四': '4',
      '五': '5', '六': '6', '七': '7', '八': '8', '九': '9'}


def cn2num(s):
    if s == '十':
        return '10'
    if s.startswith('十'):
        return '1' + CN.get(s[1], '')
    if s.endswith('十'):
        return CN.get(s[0], '') + '0'
    if '十' in s:
        a, b = s.split('十')
        return CN.get(a, '') + CN.get(b, '')
    return CN.get(s, '')


# ---------- 2. 分类 ----------
MAINLINE_EPS = {'0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10',
                '11', '12', '13', '14',
                '10.5', '10.75', '11.5', '11.75', '12.5',
                '13.25', '13.5', '13.75', '13.8', '13.9'}


def classify(chapter, kind):
    if kind != 'main':
        return 'activity'
    m = re.match(r'EP\.\s*([0-9.]+)\s', chapter['name'])
    if not m:
        # 开局剧情
        return 'mainline'
    ep = m.group(1)
    if ep in MAINLINE_EPS:
        return 'mainline'
    if ep.startswith('15.'):      # EP.15.1~15.9 为主线续作
        return 'mainline'
    return 'activity'


# ---------- 3. 指北顺序 ----------
ACT_KW = [('魔方行动PLUS', '7.75'), ('魔方行动', '5.5'), ('失温症', '7.5'),
          ('深层映射', '8.5'), ('塌缩点', '10.5'), ('有序紊流', '10.75'),
          ('异构体', '11.5'), ('裂变链接', '11.75'), ('偏振光', '12.5'),
          ('双联乱数', '13.25'), ('镜像论', '13.5'), ('熵减焓增', '13.75'),
          ('静风点', '13.8'), ('纵向应变', '13.9'), ('慢休克', '14'),
          ('沙罗蚀相', '13.95')]
COLAB = ['猎兔行动', '独法师', '荣耀日', '瓦尔哈拉', '梦间剧', '暗金潮',
         '小邪神前线', '雪浪映花颜']
colab_idx = {c['name']: c for c in ch['colab']}

used = set()
order = []


def add(c, kind, note=""):
    key = (kind, c['name'])
    if key in used:
        return
    used.add(key)
    order.append((c, kind, note))


for row in rows:
    a = row[0] if row else ''
    note = (row[2] if len(row) > 2 else '').strip()
    if '序章' in a:
        add(start, 'main', note)
        continue
    m = re.match(r'第([零一二三四五六七八九十]+)战役', a.strip())
    if m and '夜战' not in a and '紧急' not in a:
        ep = cn2num(m.group(1))
        if ep in by_ep:
            add(by_ep[ep], 'main', note)
        continue
    if '夜战' in a or '紧急' in a:
        continue
    hit = None
    for kw, key in ACT_KW:
        if kw in a:
            hit = ('main', key)
            break
    if not hit:
        for cn in COLAB:
            if cn in a:
                hit = ('colab', cn)
                break
    if hit:
        tp, key = hit
        if tp == 'main' and key in by_ep:
            add(by_ep[key], 'main', note)
        elif tp == 'colab' and key in colab_idx:
            add(colab_idx[key], 'colab', note)

# 剩余 main 按 EP 升序
rest = [c for c in main if ('main', c['name']) not in used]
rest.sort(key=lambda c: (float(re.match(r'EP\.\s*([0-9.]+)', c['name']).group(1))
                         if re.match(r'EP\.\s*([0-9.]+)', c['name']) else 99))
for c in rest:
    add(c, 'main', '')
for c in ch['colab']:
    add(c, 'colab', '')
for c in ch['event']:
    add(c, 'event', '')
for g in ['bonding', 'upgrading', 'anniversary', 'anniversary4',
          'anniversary5', 'anniversary6', 'help', 'skin']:
    for c in ch[g]:
        add(c, g, '')

# 指北：EP.0 提到 EP.1 之前
idx = [i for i, (c, k, n) in enumerate(order) if c['name'].startswith('EP. 0 ')]
if idx:
    it = order.pop(idx[0])
    order.insert(1, it)

# ---------- 4. 展开为段落序列 ----------
seq = []  # dict: file, chapter, section, cls, kind
for c, kind, note in order:
    cls = classify(c, kind)
    for s in c['stories']:
        files = s['files'] if isinstance(s['files'], list) else [s['files']]
        for f in files:
            if not isinstance(f, str) or not f.endswith('.txt'):
                continue
            seq.append({'file': f, 'chapter': c['name'], 'section': s['name'],
                        'cls': cls, 'kind': kind, 'note': note})

print('总段落:', len(seq))
print('主线段:', sum(1 for x in seq if x['cls'] == 'mainline'),
      ' 活动段:', sum(1 for x in seq if x['cls'] == 'activity'))

# ---------- 5. 生成映射与分支 ----------
db = {}
n = len(seq)
for i, cur in enumerate(seq):
    nxt = seq[i + 1] if i + 1 < n else None
    rec = {
        'chapter': cur['chapter'], 'section': cur['section'],
        'cls': cur['cls'],
        'i': 0, 'n': 0,
        'pos': i + 1, 'sum': n,
        'next': nxt['file'] if nxt else None,
        'nextChapter': nxt['chapter'] if nxt else None,
        'nextSection': nxt['section'] if nxt else None,
        'nextCls': nxt['cls'] if nxt else None,
    }
    # 章节内进度
    same = [x for x in seq if x['chapter'] == cur['chapter']]
    rec['i'] = [x['file'] for x in same].index(cur['file']) + 1
    rec['n'] = len(same)

    # 分支：主线结束 → 下一步是活动，给出「跳过活动直回主线」
    if cur['cls'] == 'mainline' and nxt and nxt['cls'] == 'activity':
        j = i + 1
        while j < n and seq[j]['cls'] == 'activity':
            j += 1
        if j < n:
            alt = seq[j]
            rec['branch'] = {
                'altFile': alt['file'],
                'altChapter': alt['chapter'],
                'altSection': alt['section'],
                'actChapter': nxt['chapter'],
                'actSection': nxt['section'],
            }
    db[cur['file']] = rec

json.dump(db, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
print('输出:', OUT, os.path.getsize(OUT) // 1024, 'KB')

# 抽查分支
br = [(k, v) for k, v in db.items() if 'branch' in v]
print('分支点数量:', len(br))
for k, v in br[:6]:
    print(f"  {v['chapter']} 末段 -> 活动[{v['branch']['actChapter']}] "
          f"/ 跳过至[{v['branch']['altChapter']}]")