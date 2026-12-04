#!/usr/bin/env python3
"""「NOAHの今」の内容を公式サイト(noah.co.jp)から取ってくる。
usage: python -X utf8 prep_now.py [--force]
  now_auto.json     王者・ユニットごとの選手・これからの後楽園大会の対戦カード(作った時点の内容)
  out/img/pf_<選手ID>.webp  顔写真 240x240(ユニットの枠と対戦カードに使う)
  out/img/ch_<選手ID>.webp  王者の写真 幅440
読み取りは now_live.js の NOWLIB を公式サイトのページの上で動かす(公開後にページが自分で読み直すときと同じ部品)。
すでにある写真は取り直さない(--force で全部取り直す)。使わなくなった写真は消す。
載せる・載せないの設定は data.json の now(skip・units など)。
"""
import json, io, os, sys, glob, datetime, urllib.request
from PIL import Image
from playwright.sync_api import sync_playwright

FORCE = '--force' in sys.argv
D = json.load(open('data.json', encoding='utf-8'))
C = D['now']
today = datetime.date.today()
old = json.load(open('now_auto.json', encoding='utf-8')) if os.path.exists('now_auto.json') else {}

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    pg.add_init_script(open('now_live.js', encoding='utf-8').read())
    pg.goto('https://www.noah.co.jp/profile/', wait_until='domcontentloaded')
    C['seen'] = old.get('seen', {})  # 欠場する前にいたユニット(前に作ったときの覚え)
    # 選手の読み(並び順に使う)。公式の各選手ページの「name-kana」から取る。前に取ったものは取り直さない
    C['kana'] = {} if FORCE else dict(old.get('kana', {}))
    now = pg.evaluate('c => NOWLIB.shape(NOWLIB.parseProfile(document), c)', C)
    need = [m['id'] for u in now['units'] for m in u['members'] if not C['kana'].get(str(m['id']))]
    if need:
        got = pg.evaluate('''async ids => { const o = {}; for (const i of ids) { try {
            const d = new DOMParser().parseFromString(await (await fetch("/profile/" + i + "/")).text(), "text/html");
            const k = d.querySelector(".name-kana"); o[i] = k ? k.textContent.trim() : "" } catch (e) { o[i] = "" } } return o }''', need)
        print('読み', got)
        C['kana'].update({k: v for k, v in got.items() if v})
        now = pg.evaluate('c => NOWLIB.shape(NOWLIB.parseProfile(document), c)', C)
    cards = {}
    for e in D['events']['list']:  # これからの後楽園大会のうち、カードが出ているもの
        if e['date'] < today.isoformat(): continue
        sid = e['url'].rstrip('/').split('/')[-1]
        cs = pg.evaluate('async u => NOWLIB.parseCards(new DOMParser().parseFromString(await (await fetch(u)).text(), "text/html"))', f'/schedule/{sid}/')
        if cs: cards[sid] = cs
        print('schedule', sid, e['md'], len(cs), 'cards')
    b.close()

n = sum(len(u['members']) for u in now['units'])
print('belts', len(now['belts']), 'units', [(u['name'], len(u['members'])) for u in now['units']])
print('欠場中', [(u['name'], m['name']) for u in now['units'] for m in u['members'] if m.get('out')])
assert len(now['belts']) >= 3 and len(now['units']) >= 2 and n >= 15, '公式サイトの選手紹介ページを読み取れていない(ページの作りが変わった?)'

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read()))
    if im.mode in ('RGBA', 'LA', 'P'):  # 透過PNGは白地に乗せる
        im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, '#fff'); bg.alpha_composite(im); im = bg
    return im.convert('RGB')

def save(kind, i, url, w, q):
    """写真を out/img/<kind>_<ID>.webp に作り、元のファイル名を返す(ページ側が「手元の写真と同じか」を見分けるのに使う)"""
    f, fn = url.split('/')[-1], f'out/img/{kind}_{i}.webp'
    if FORCE or not os.path.exists(fn) or old.get(kind, {}).get(str(i)) != f:
        im = get(url)
        if im.width > w: im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        im.save(fn, 'WEBP', quality=q, method=6)
        print(f'{kind}_{i}', im.size, os.path.getsize(fn) // 1024, 'KB')
    return f

pf, ch = {}, {}
for u in now['units']:
    for m in u['members']: pf[str(m['id'])] = save('pf', m['id'], m['photo'], 240, 76)
for cs in cards.values():  # ユニットの枠に載せていない選手(参戦選手など)が対戦カードに出るとき
    for c in cs:
        for s in c['sides']:
            for m in s:
                if m['id'] and m['photo'] and str(m['id']) not in pf:
                    pf[str(m['id'])] = save('pf', m['id'], m['photo'].replace('/150x150/', '/430x430/'), 240, 76)
for bl in now['belts']:
    for w in bl['who']: ch[str(w['id'])] = save('ch', w['id'], w['photo'], 440, 78)
for kind, used in (('pf', pf), ('ch', ch)):
    for fn in glob.glob(f'out/img/{kind}_*.webp'):
        if os.path.basename(fn)[3:-5] not in used: os.remove(fn); print('removed', fn)

seen = dict(C['seen'])  # 今、名前のあるユニットに出ている選手を覚えておく(あとで欠場中になったとき、同じ枠に入れるため)
for u in now['units']:
    for m in u['members']:
        if m.get('out'): continue
        if u['name'] == C['last']: seen.pop(str(m['id']), None)
        else: seen[str(m['id'])] = u['name']
A = {'_comment': 'prep_now.py が公式サイトから作る。手で直さない(直すのは data.json の now)',
     'asof': f'{today.year}年{today.month}月{today.day}日', 'now': now, 'cards': cards, 'pf': pf, 'ch': ch, 'seen': seen,
     'kana': {str(m['id']): C['kana'][str(m['id'])] for u in now['units'] for m in u['members'] if C['kana'].get(str(m['id']))}}
nk = [m['name'] for u in now['units'] for m in u['members'] if not C['kana'].get(str(m['id']))]
if nk: print('★読みが取れなかった選手(枠の後ろに並ぶ):', nk)
json.dump(A, open('now_auto.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', A['asof'], 'pf', len(pf), 'ch', len(ch), 'cards', {k: len(v) for k, v in cards.items()})
