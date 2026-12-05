from PIL import Image

src = Image.open('/root/work/icon.jpg').convert('RGBA')
base = '/root/work/app/res'
sizes = {
    'mipmap-mdpi': 48,
    'mipmap-hdpi': 72,
    'mipmap-xhdpi': 96,
    'mipmap-xxhdpi': 144,
    'mipmap-xxxhdpi': 192,
}
for d, s in sizes.items():
    im = src.resize((s, s), Image.LANCZOS)
    # 统一裁成正方形、去掉 JPEG 边缘噪点：直接存 RGBA PNG
    im.save('%s/%s/ic_launcher.png' % (base, d), 'PNG', optimize=True)
    print(d, s, 'ok')
