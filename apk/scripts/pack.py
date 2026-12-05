#!/usr/bin/env python3
"""把 assets/ 和 classes.dex 追加进 aapt2 产出的 base.apk。

用 append 模式 + ZIP_STORED：
  - 不重写已有条目，resources.arsc 的 4 字节对齐不会被破坏
  - 图片/音频本身已压缩，直存最快
"""
import os, sys, time, zipfile, shutil

APP = '/root/work/app'
BASE = APP + '/build/base.apk'
OUT = APP + '/build/full-unsigned.apk'
ASSETS = APP + '/assets'
DEX = APP + '/build/dex/classes.dex'

if not os.path.exists(BASE):
    sys.exit('base.apk 不存在，先跑 build.sh')

shutil.copy(BASE, OUT)
print(f'起始: {os.path.getsize(OUT)/1024:.0f} KB')

t0 = time.time()

with zipfile.ZipFile(OUT, 'a', zipfile.ZIP_STORED, allowZip64=True) as zf:
    zf.write(DEX, 'classes.dex')
    print(f'+ classes.dex  {os.path.getsize(DEX)/1024:.0f} KB')

    n = 0
    total = 0
    skipped = 0
    for dp, _, fs in os.walk(ASSETS):
        fs.sort()
        for f in fs:
            if f.endswith('.part'):
                skipped += 1
                continue
            p = os.path.join(dp, f)
            arc = 'assets/' + os.path.relpath(p, ASSETS).replace(os.sep, '/')
            try:
                zf.write(p, arc)
                n += 1
                total += os.path.getsize(p)
            except Exception as e:
                print(f'  ERR {arc}: {e}')
            if n % 1000 == 0:
                el = time.time() - t0
                print(f'  {n} 文件  {total/1048576:.0f} MB  {el:.0f}s', flush=True)

el = time.time() - t0
size = os.path.getsize(OUT)
print(f'完成: {n} 个资源文件, {total/1048576:.0f} MB, 跳过 .part {skipped}')
print(f'APK: {size/1048576:.0f} MB ({size/1073741824:.2f} GB), 用时 {el:.0f}s')

# 校验对齐与完整性
with zipfile.ZipFile(OUT) as zf:
    bad = zf.testzip()
    print('zip 完整性:', 'OK' if bad is None else f'损坏 {bad}')
    names = set(zf.namelist())
    for must in ('AndroidManifest.xml', 'resources.arsc', 'classes.dex'):
        print(f'  {must}:', 'OK' if must in names else '缺失!')
    # resources.arsc 偏移对齐检查
    for info in zf.infolist():
        if info.filename == 'resources.arsc':
            print(f'  resources.arsc offset={info.header_offset} '
                  f'align4={"OK" if info.header_offset % 4 == 0 else "BAD"}')
