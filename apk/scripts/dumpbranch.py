import json
d = json.load(open('/root/work/app/assets/web/playorder.json'))
items = [(k, v) for k, v in d.items() if v.get('branch')]
print('branch count', len(items))
for k, v in items[:4]:
    print(k, '|', v.get('nextChapter'), '|', v.get('nextSection'), '|', v.get('branch'))
print('--- start0 ---')
print(d.get('startavg/start0.txt'))
