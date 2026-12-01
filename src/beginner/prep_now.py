#!/usr/bin/env python3
"""「NOAHの今」用の選手写真を out/img/ に作る。data.json の now にある photo(公式サイトの選手紹介の画像URL)を取ってきて縮める。
usage: python -X utf8 prep_now.py [--force]
  pf_<選手ID>.webp  顔写真(ユニットの枠に並べる) 240x240
  ch_<選手ID>.webp  王者の写真(今のチャンピオン) 幅440
すでにある写真は取り直さない(--force で全部取り直す)。王者や所属が変わったら data.json を直してからこれを回す
"""
import json, io, os, sys, urllib.request
from PIL import Image

FORCE = '--force' in sys.argv
N = json.load(open('data.json', encoding='utf-8'))['now']

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read()))
    if im.mode in ('RGBA', 'LA', 'P'):  # 透過PNGは白地に乗せる
        im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, '#fff'); bg.alpha_composite(im); im = bg
    return im.convert('RGB')

def save(url, name, w, q):
    fn = f'out/img/{name}.webp'
    if os.path.exists(fn) and not FORCE: return
    im = get(url)
    if im.width > w: im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    im.save(fn, 'WEBP', quality=q, method=6)
    print(name, im.size, os.path.getsize(fn) // 1024, 'KB')

for u in N['units']:
    for m in u['members']: save(m['photo'], f"pf_{m['id']}", 240, 76)
for b in N['belts']:
    for w in b['who']: save(w['photo'], f"ch_{w['id']}", 440, 78)
print('ok')
