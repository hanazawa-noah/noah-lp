#!/usr/bin/env python3
"""「後楽園ホールの試合映像」の映像と写真を、公式サイトからいちばん新しい後楽園ホール大会のものにする。
usage: python -X utf8 prep_korakuen.py           … 映像と写真を最新にする(変わっていなければ何もしない)
       python -X utf8 prep_korakuen.py --force   … 写真を取り直す
       python -X utf8 prep_korakuen.py site      … 「公式サイトをチェックしよう」の画面(en_site)だけ撮り直す

やっていること:
  1. 公式サイトの「試合結果」(/result/)から、終わった後楽園ホール大会を新しい順に見る
  2. その大会のページ(/schedule/<番号>/)に試合写真が出ていて、NOAH公式YouTube に全試合ダイジェスト
     (題名に「ダイジェスト」と「M.D後楽園」)が上がっていたら、その大会に入れ替える。どちらかがまだなら、今のまま
  3. kr_auto.json(大会の番号・日付・動画の番号・写真)と、out/img/kr_<n>.webp・video_<動画の番号>.jpg を作る → build.py
読み取りは kr_live.js の KRLIB を公式サイトのページの上で動かす(公開後にページが自分で読み直すときと同じ部品)。
載せる写真の設定は data.json の korakuen.auto:
  n=枚数 / skip=載せない写真(ファイル名の一部) / alt=写真の説明(共通) / cap=映像の下の日付の書き方
  pick={大会の番号: [{f: "file7", alt: "…"}]} … その大会だけ、写真を選んで並べ、1枚ずつ説明を付ける(無ければ後ろから n 枚)
"""
import sys, io, json, os, re, glob, datetime, urllib.request, urllib.parse
from PIL import Image
OUT = 'out/img/'
BASE = 'https://img.noah.co.jp/lib/uploads/schedule/'
RSS = 'https://www.youtube.com/feeds/videos.xml?channel_id=UC4T0v46s8yxJuTOW1_mD1xA'  # NOAH公式YouTube の新着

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

def titles(ids):
    """動画の題名。新着(RSS)と、公式サイトのトップページに出ている動画(oEmbed)"""
    out = []
    try:
        x = get(RSS).decode('utf-8')
        for m in re.finditer(r'<entry>.*?<yt:videoId>([\w-]{11})</yt:videoId>.*?<title>(.*?)</title>', x, re.S):
            out.append({'v': m.group(1), 't': m.group(2).replace('&amp;', '&')})
    except Exception as e: print('YouTubeの新着を読めなかった', e)
    for v in ids:
        if any(o['v'] == v for o in out): continue
        try:
            j = json.loads(get('https://www.youtube.com/oembed?format=json&url=' + urllib.parse.quote('https://www.youtube.com/watch?v=' + v, safe='')))
            out.append({'v': v, 't': j.get('title', '')})
        except Exception as e: print('題名を読めなかった', v, e)
    return out

def korakuen(force=False):
    from playwright.sync_api import sync_playwright
    C = json.load(open('data.json', encoding='utf-8'))['korakuen']['auto']
    old = json.load(open('kr_auto.json', encoding='utf-8')) if os.path.exists('kr_auto.json') else {}
    DOC = 'async u => new DOMParser().parseFromString(await (await fetch(u)).text(), "text/html")'
    found = None; wait = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.add_init_script(open('kr_live.js', encoding='utf-8').read())
        pg.goto('https://www.noah.co.jp/profile/', wait_until='domcontentloaded')
        evs = pg.evaluate(f'async () => KRLIB.parseResult(await ({DOC})("/result/"))')
        mv = pg.evaluate(f'async () => KRLIB.parseMovies(await ({DOC})("/"))')
        assert evs, '公式サイトの「試合結果」から後楽園ホール大会を読み取れていない(ページの作りが変わった?)'
        ts = titles(mv)
        print('後楽園ホール大会', [(e['id'], e['date']) for e in evs[:5]], '/ 動画', len(ts), '本')
        for e in evs[:5]:
            if old and e['date'] < old['date']: break  # 今載せているものより古い大会には戻さない
            files = pg.evaluate(f'async u => KRLIB.parsePhotos(await ({DOC})(u))', f'/schedule/{e["id"]}/')
            ph = pg.evaluate('a => KRLIB.pick(a[0], a[1], a[2])', [files, e['id'], C])
            dg = [t for t in ts if pg.evaluate('a => KRLIB.isDigest(a[0], a[1])', [t['t'], e['date']])]
            print(' ', e['id'], e['date'], '写真', len(files), '→', len(ph), '枚 / ダイジェスト', dg[0]['v'] + ' ' + dg[0]['t'][:40] if dg else 'まだ')
            if len(ph) >= 3 and dg: found = dict(e, v=dg[0]['v'], ph=ph); break
            wait.append(e['date'] + ('' if len(ph) >= 3 else ' 写真がまだ') + ('' if dg else ' ダイジェストがまだ'))
        b.close()
    for w in wait: print('KR: 待ち', w)
    if not found:
        print('KR: 入れ替えなし(今のまま)'); return
    new = {'ev': found['id'], 'date': found['date'], 'video': found['v'],
           'photos': [{'img': f'kr_{i + 1}', 'f': p['f'], 'alt': p['alt']} for i, p in enumerate(found['ph'])]}
    same = all(old.get(k) == new[k] for k in new) and all(os.path.exists(f'{OUT}{p["img"]}.webp') for p in new['photos']) and os.path.exists(f'{OUT}video_{new["video"]}.jpg')
    if same and not force:
        print('KR: 変わりなし', new['ev'], new['date'], new['video']); return
    for f in glob.glob(OUT + 'kr_*.webp') + glob.glob(OUT + 'video_*.jpg'): os.remove(f)
    for p in new['photos']:
        save(Image.open(io.BytesIO(get(BASE + p['f']))), p['img'], 960, 78, ratio=3 / 2)
    try: jpg = get(f'https://i.ytimg.com/vi/{new["video"]}/maxresdefault.jpg')
    except Exception: jpg = get(f'https://i.ytimg.com/vi/{new["video"]}/hqdefault.jpg')
    open(f'{OUT}video_{new["video"]}.jpg', 'wb').write(jpg)
    print('video', new['video'], Image.open(f'{OUT}video_{new["video"]}.jpg').size)
    new['asof'] = datetime.date.today().isoformat()
    json.dump(new, open('kr_auto.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    print('KR: 入れ替えた' if old.get('ev') != new['ev'] else 'KR: 作り直した', new['ev'], new['date'], new['video'])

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
    if 'site' in sys.argv[1:]: site()
    else: korakuen('--force' in sys.argv[1:])
