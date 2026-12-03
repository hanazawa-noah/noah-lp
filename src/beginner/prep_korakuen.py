#!/usr/bin/env python3
"""「後楽園ホールの試合映像」(data.json の korakuen)の写真・映像の表紙と、
「公式サイトをチェックしよう」の画面(en_site)を、公式から取ってきて out/img/ に作る。
usage: python -X utf8 prep_korakuen.py           … 写真・映像の表紙・公式サイトの画面を全部
       python -X utf8 prep_korakuen.py site      … 公式サイトの画面だけ撮り直す

別の大会に入れ替えるとき:
  1. 公式サイトの「試合結果」でその大会のページを開き、写真のアドレスを PHOTOS に書く
  2. NOAH公式YouTube の全試合ダイジェストの番号(youtu.be/ のうしろ)を data.json の korakuen.video.id に書く
  3. data.json の korakuen.photos(img と alt)・video.cap・_src を直す
"""
import sys, io, json, os, urllib.request
from PIL import Image
OUT = 'out/img/'
# 2026.11.28 後楽園ホール大会の試合結果ページ https://www.noah.co.jp/schedule/909/ の写真
BASE = 'https://img.noah.co.jp/lib/uploads/schedule/'
PHOTOS = [('kr_1', '909_pos_file7_udQ.jpg'), ('kr_2', '909_pos_file5_7ph.jpg'), ('kr_3', '909_pos_file8_Zed.jpg'),
          ('kr_4', '909_pos_file9_aNf.jpg'), ('kr_5', '909_pos_file6_42P.jpg'), ('kr_6', '909_pos_file10_LDn.jpg')]

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()

def save(im, name, w, q, ratio=None):
    im = im.convert('RGB')
    if ratio:
        W, H = im.size
        if W / H > ratio: nw = int(H * ratio); x0 = (W - nw) // 2; im = im.crop((x0, 0, x0 + nw, H))
        else: nh = int(W / ratio); y0 = (H - nh) // 2; im = im.crop((0, y0, W, y0 + nh))
    if im.width > w: im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    im.save(OUT + name + '.webp', 'WEBP', quality=q, method=6)
    print(name, im.size, os.path.getsize(OUT + name + '.webp') // 1024, 'KB')

def photos():
    for name, f in PHOTOS:
        save(Image.open(io.BytesIO(get(BASE + f))), name, 960, 78, ratio=3 / 2)
    vid = json.load(open('data.json', encoding='utf-8'))['korakuen']['video']['id']
    open(f'{OUT}video_{vid}.jpg', 'wb').write(get(f'https://i.ytimg.com/vi/{vid}/maxresdefault.jpg'))
    print('video', vid, Image.open(f'{OUT}video_{vid}.jpg').size)

def site():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 1280, 'height': 960}, device_scale_factor=1.5, locale='ja-JP')
        pg.goto('https://www.noah.co.jp/', wait_until='networkidle', timeout=90000)
        pg.wait_for_timeout(3500)
        png = pg.screenshot()
        b.close()
    save(Image.open(io.BytesIO(png)), 'en_site', 800, 82, ratio=4 / 3)

if __name__ == '__main__':
    if 'site' not in sys.argv[1:]: photos()
    site()
