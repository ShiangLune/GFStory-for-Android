import re
h = open('/root/work/app/assets/web/simulator.html', encoding='utf-8').read()
blocks = re.findall(r'<script>([\s\S]*?)</script>', h)
open('/root/work/sim_check.js', 'w', encoding='utf-8').write(blocks[-1])
print('blocks', len(blocks), 'chars', len(blocks[-1]))
