#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""最终版章节索引生成器。

相对 gen_playorder2.py 的修正：
1) files 字段常是 [文件, 地点标签, 文件, 地点标签, ...] 或嵌套列表，
   旧脚本只取字符串且跳过嵌套 → 154 个小节被整段丢掉（含整个「瓦尔哈拉」）。
   这里按「文件 + 紧跟的标签」成对解析，全部收录。
2) 小节名回退成文件名时，改写成可读名：
   地点标签 > 玩法提示 · N（并标记 kind=extra，面板折叠）> 角色名 · N > 剧情片段 · N
3) 同一章内重名小节加序号。
4) 5 个 EP 章节（5.5 / 7.5 / 7.75 / 8.5 / 13.95）cls 由 activity 改回 mainline。
5) 章节名去噪：'未知: 静默沙盘' → '静默沙盘'；
   '未能归类' 拆成 '新手教程与提示'（玩法提示）与 '其他剧情'（真剧情）；
   跨组同名章节加组后缀（如 '人形 · 周年4'）。
"""
import json, io, os, re, collections

SRC = '/root/work/chapters.json'
OGAS = '/root/work/raw/ogas_table.json'
WEB = '/root/work/app/assets/web'
ST = os.path.join(WEB, 'stories')

ch = json.load(io.open(SRC, encoding='utf-8'))
rows = json.load(io.open(OGAS, encoding='utf-8'))
main = ch['main']

# ---------------- 文本工具 ----------------
LUA = re.compile(r'```lua.*?```', re.S)
P_RE = re.compile(r'<p>(.*?)</p>', re.S)
TAG = re.compile(r'<[^>]+>')
SPK = re.compile(r':(?:narrator|name)\[([^\]]{0,24})\]')

_cn = {}


def paras(f):
    if f in _cn:
        return _cn[f]
    p = os.path.join(ST, f)
    try:
        t = io.open(p, encoding='utf-8', errors='replace').read()
    except Exception:
        _cn[f] = ([], '')
        return _cn[f]
    t = LUA.sub('', t)
    ps = [TAG.sub('', x).strip() for x in P_RE.findall(t)]
    ps = [x for x in ps if x]
    _cn[f] = (ps, t)
    return _cn[f]


TIPWORD = ['玩法提示', '系统提示', '本关卡', '本关', '积分', '战场效果', '战斗教学',
           '教学', '警告', '请注意', 'Tip:', 'Tip：', '提示：', '提示:',
           '可以优先', '需要尽快', '建议', '解锁']
# 文件名一看就是提示/教程类
TIPFILE = re.compile(r'(tip|tutorial|leveltip|point\d|daily|depguide|vehicle_'
                     r'|theaterguide)', re.I)
EXTFILE = re.compile(r'-ext-', re.I)
BADSPK = {'', '提示', '系统提示', '？？？', '？', '……', '...', '???', '旁白', '未知'}
FILEISH = re.compile(r'(\.txt$|^-[0-9]|^[0-9]+_[0-9]+|^[0-9]+-[0-9]|point\d)')


def clean_name(n):
    """名称清洗：字面 \n、真换行、多余空白都不要。"""
    if not n:
        return ''
    n = n.replace('\\n', ' · ').replace('\n', ' · ')
    n = n.replace('\\t', ' ').replace('\t', ' ')
    n = re.sub(r'\s{2,}', ' ', n).strip()
    n = re.sub(r'(?: · ){2,}', ' · ', n).strip(' ·')
    return n


def is_tip(f):
    base = os.path.basename(f)
    ps, raw = paras(f)
    txt = ' '.join(ps)
    spk = collections.Counter(x.strip() for x in SPK.findall(raw))
    top = (spk.most_common(1)[0][0] if spk else '').strip()
    if top in ('提示', '系统提示', 'Tips', 'TIP'):
        return True
    if TIPFILE.search(f):
        return True
    if EXTFILE.search(base):        # -ext- 里既有提示也有短关卡片段
        return len(ps) <= 8 or any(w in txt for w in TIPWORD)
    return len(ps) <= 12 and any(w in txt for w in TIPWORD)


def speaker(f):
    ps, raw = paras(f)
    c = collections.Counter(x.strip() for x in SPK.findall(raw))
    for name, k in c.most_common():
        if name not in BADSPK:
            return name
    return ''


def fallback_name(f, label):
    """返回 (名字, 是否附加)。label 是数据里自带的地点标签。"""
    if label and not FILEISH.search(label) and len(label) <= 20:
        return label, is_tip(f)
    if is_tip(f):
        return None, True          # 由后面统一编号成「玩法提示 · N」
    s = speaker(f)
    if s:
        return s, False
    return '剧情片段', False


# ---------------- 1. 指北顺序（沿用旧脚本） ----------------
by_ep = {}
for c in main:
    m = re.match(r'EP\.\s*([0-9.]+)\s', c['name'])
    if m:
        by_ep[m.group(1)] = c
start = main[0]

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


ACT_KW = [('魔方行动PLUS', '7.75'), ('魔方行动', '5.5'), ('失温症', '7.5'),
          ('深层映射', '8.5'), ('塌缩点', '10.5'), ('有序紊流', '10.75'),
          ('异构体', '11.5'), ('裂变链接', '11.75'), ('偏振光', '12.5'),
          ('双联乱数', '13.25'), ('镜像论', '13.5'), ('熵减焓增', '13.75'),
          ('静风点', '13.8'), ('纵向应变', '13.9'), ('慢休克', '14'),
          ('沙罗蚀相', '13.95')]
COLAB = ['猎兔行动', '独法师', '荣耀日', '瓦尔哈拉', '梦间剧', '暗金潮',
         '小邪神前线', '雪浪映花颜', '镜扉的永恒', '蝴蝶星云']
colab_idx = {c['name']: c for c in ch['colab']}

used = set()
order = []


def add(c, kind):
    key = (kind, c['name'])
    if key in used:
        return
    used.add(key)
    order.append((c, kind))


for row in rows:
    a = row[0] if row else ''
    if '序章' in a:
        add(start, 'main')
        continue
    m = re.match(r'第([零一二三四五六七八九十]+)战役', a.strip())
    if m and '夜战' not in a and '紧急' not in a:
        ep = cn2num(m.group(1))
        if ep in by_ep:
            add(by_ep[ep], 'main')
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
            add(by_ep[key], 'main')
        elif tp == 'colab' and key in colab_idx:
            add(colab_idx[key], 'colab')

rest = [c for c in main if ('main', c['name']) not in used]
rest.sort(key=lambda c: (float(re.match(r'EP\.\s*([0-9.]+)', c['name']).group(1))
                         if re.match(r'EP\.\s*([0-9.]+)', c['name']) else 99))
for c in rest:
    add(c, 'main')
for c in ch['colab']:
    add(c, 'colab')
for c in ch['event']:
    add(c, 'event')
for g in ['bonding', 'upgrading', 'anniversary', 'anniversary4',
          'anniversary5', 'anniversary6', 'help', 'skin']:
    for c in ch[g]:
        add(c, g)

idx = [i for i, (c, k) in enumerate(order) if c['name'].startswith('EP. 0 ')]
if idx:
    it = order.pop(idx[0])
    order.insert(1, it)

# ---------------- 2. 章节名 ----------------
GRP_TAG = {'upgrading': '心智升级', 'skin': '皮肤', 'bonding': '羁绊',
           'anniversary': '周年1', 'anniversary4': '周年4',
           'anniversary5': '周年5', 'anniversary6': '周年6', 'help': '帮助'}
name_cnt = collections.Counter(c['name'] for c, k in order)


def chap_name(c, kind):
    n = clean_name(c['name'])
    if n.startswith('未知:'):
        n = n.split(':', 1)[1].strip()
    if n == '未能归类':
        return '未能归类'          # 等下拆章
    if name_cnt[n] > 1 and kind in GRP_TAG:
        n = n + ' · ' + GRP_TAG[kind]
    return n


# ---------------- 3. 展开为有序段落 ----------------
seq = []


def walk(items, sink):
    pend = None
    for it in items:
        if isinstance(it, list):
            walk(it, sink)
        elif isinstance(it, str):
            if it.endswith('.txt'):
                sink.append({'file': it, 'label': None})
            elif sink:
                if sink[-1]['label'] is None:
                    sink[-1]['label'] = it


def expand(entries, items):
    sink = []
    walk(items, sink)
    for e in sink:
        entries.append(e)


for c, kind in order:
    name = chap_name(c, kind)
    cls = 'mainline' if kind == 'main' else 'activity'
    for s in c['stories']:
        tmp = []
        expand(tmp, s['files'])
        for e in tmp:
            seq.append({'file': e['file'], 'label': e['label'],
                        'chapter': name, 'src': c['name'],
                        'grp': kind, 'cls': cls,
                        'sname': clean_name(s.get('name') or '')})

# ---------------- 4. 英文副本改指中文 ----------------
rep = 0
for e in seq:
    f = e['file']
    base = os.path.basename(f)
    if base.startswith(('13_', '66_')) and '/' not in f:
        alt = 'memoir/' + base
        if os.path.exists(os.path.join(ST, alt)):
            ps, _ = paras(f)
            ps2, _ = paras(alt)
            c1 = len(re.findall(r'[\u4e00-\u9fff]', ' '.join(ps)))
            c2 = len(re.findall(r'[\u4e00-\u9fff]', ' '.join(ps2)))
            if c1 < 20 and c2 > 50:
                e['file'] = alt
                rep += 1

# ---------------- 4.5 去重：同一文件只保留一次 ----------------
byfile = collections.OrderedDict()
for e in seq:
    f = e['file']
    nm = e['sname']
    bad = (not nm or FILEISH.search(nm) or nm == os.path.basename(f))
    old = byfile.get(f)
    if old is None:
        byfile[f] = e
    else:
        oldbad = (not old['sname'] or FILEISH.search(old['sname'])
                  or old['sname'] == os.path.basename(f))
        if oldbad and not bad:
            byfile[f] = e
dup = len(seq) - len(byfile)
seq = list(byfile.values())

# ---------------- 4.6 「未能归类」在原有区间内重排：先剧情后提示 ----------------
uj = [i for i, e in enumerate(seq) if e['src'] == '未能归类']
if uj:
    block = [seq[i] for i in uj]
    tips = [e for e in block if is_tip(e['file'])]
    story = [e for e in block if not is_tip(e['file'])]
    for pos, e in zip(uj, story + tips):
        seq[pos] = e
    print('「未能归类」重排: 剧情 %d + 提示 %d' % (len(story), len(tips)))

# ---------------- 5. 拆「未能归类」+ 定名 ----------------
k = collections.Counter()
for e in seq:
    if e['src'] != '未能归类':
        continue
    tip = is_tip(e['file'])
    e['chapter'] = '新手教程与提示' if tip else '其他剧情'
    e['cls'] = 'activity'

out = []
for e in seq:
    f = e['file']
    nm = e['sname']
    bad = (not nm or FILEISH.search(nm) or nm == os.path.basename(f))
    kk = (e['chapter'],)
    if bad:
        nm2, extra = fallback_name(f, e['label'])
        if nm2 is None:                      # 玩法提示，编号
            k[kk] += 1
            nm = '玩法提示 · %d' % k[kk]
            extra = True
        else:
            nm = nm2
    else:
        extra = False          # 有正经名字的小节一律不折叠
    out.append({'file': f, 'name': nm, 'chapter': e['chapter'],
                'cls': e['cls'], 'extra': extra})

# 章内重名加序号
seen = collections.defaultdict(collections.Counter)
for e in out:
    key = (e['chapter'], e['name'])
    seen[e['chapter']][e['name']] += 1
cnt = collections.Counter()
for e in out:
    key = (e['chapter'], e['name'])
    if seen[e['chapter']][e['name']] > 1:
        cnt[key] += 1
        e['name'] = '%s · %d' % (e['name'], cnt[key])

# ---------------- 6. 写 chapters.json / playorder.json ----------------
chapters = collections.OrderedDict()
n = len(out)
for i, e in enumerate(out):
    key = (e['cls'], e['chapter'])
    if key not in chapters:
        chapters[key] = {'name': e['chapter'], 'cls': e['cls'], 'sections': []}
    chapters[key]['sections'].append(e)

# 章内 i/n
for cv in chapters.values():
    for j, s in enumerate(cv['sections']):
        s['i'] = j + 1
        s['n'] = len(cv['sections'])

db = {}
for i, e in enumerate(out):
    nxt = out[i + 1] if i + 1 < n else None
    rec = {'chapter': e['chapter'], 'section': e['name'], 'cls': e['cls'],
           'i': e['i'], 'n': e['n'], 'pos': i + 1, 'sum': n,
           'next': nxt['file'] if nxt else None,
           'nextChapter': nxt['chapter'] if nxt else None,
           'nextSection': nxt['name'] if nxt else None,
           'nextCls': nxt['cls'] if nxt else None}
    if e['extra']:
        rec['extra'] = True
    if e['cls'] == 'mainline' and nxt and nxt['cls'] == 'activity':
        j = i + 1
        while j < n and out[j]['cls'] == 'activity':
            j += 1
        if j < n:
            rec['branch'] = {'altFile': out[j]['file'], 'altChapter': out[j]['chapter'],
                             'altSection': out[j]['name'], 'actChapter': nxt['chapter'],
                             'actSection': nxt['name']}
    db[e['file']] = rec
    e['gpos'] = i + 1          # 全局播放序号，写进 chapters.json 的 pos 用

chs = {'chapters': []}
for (cls, nm), cv in chapters.items():
    chs['chapters'].append({'name': nm, 'cls': cls,
                            'sections': [{'name': s['name'], 'file': s['file'],
                                          'pos': s['gpos'],
                                          'extra': s['extra']}
                                         for s in cv['sections']]})

io.open(os.path.join(WEB, 'chapters.json'), 'w', encoding='utf-8').write(
    json.dumps(chs, ensure_ascii=False, separators=(',', ':')))
io.open(os.path.join(WEB, 'playorder.json'), 'w', encoding='utf-8').write(
    json.dumps(db, ensure_ascii=False, separators=(',', ':')))

print('小节 %d   章节 %d   英文副本改指中文 %d   去掉重复引用 %d'
      % (n, len(chs['chapters']), rep, dup))
print('附加(玩法提示)小节 %d' % sum(1 for e in out if e['extra']))
print('主线小节 %d  活动小节 %d' % (sum(1 for e in out if e['cls'] == 'mainline'),
                              sum(1 for e in out if e['cls'] == 'activity')))
print('文件重复引用 %d' % (n - len(db)))
