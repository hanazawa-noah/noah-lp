#!/usr/bin/env python3
"""確認版を作り直す必要があるかを、公式サイト(noah.co.jp)と見比べて調べる。何も書き換えない。
usage: python -X utf8 check_next.py
見るもの:
  1. これからの後楽園ホール大会の対戦カードのうち、「注目ポイント」(data.json の now.points)がまだ無いもの
  2. 王者・ユニット・対戦カードが、前に作ったとき(now_auto.json)から変わったか
  3. 「後楽園ホールの試合映像」に、今より新しい大会の写真と全試合ダイジェストがそろったか
  4. 公式の日程にあって、LPの大会日程(data.json の events.list)に無い後楽園ホール大会
最後の行が「CHECK: 変わりなし」なら、何もしなくてよい。「CHECK: 要対応 …」なら 更新手順.md のとおりに確認版を作り直す。
"""
import json, os, datetime, re
from playwright.sync_api import sync_playwright
import prep_korakuen as PK

D = json.load(open('data.json', encoding='utf-8'))
NA = json.load(open('now_auto.json', encoding='utf-8'))
KA = json.load(open('kr_auto.json', encoding='utf-8'))
C = dict(D['now']); C['seen'] = NA.get('seen', {}); C['kana'] = NA.get('kana', {})
today = datetime.date.today().isoformat()
DOC = 'async u => new DOMParser().parseFromString(await (await fetch(u)).text(), "text/html")'
todo = []

def point(ev, c):
    ids = {m['id'] for s in c['sides'] for m in s}
    for p in D['now'].get('points', []):
        if p.get('ev') and p['ev'] != ev: continue
        if p.get('name') and p['name'] not in c['name']: continue
        if p.get('ids') and not all(i in ids for i in p['ids']): continue
        return p
    return None

with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page()
    pg.add_init_script(open('now_live.js', encoding='utf-8').read())
    pg.add_init_script(open('kr_live.js', encoding='utf-8').read())
    pg.goto('https://www.noah.co.jp/profile/', wait_until='domcontentloaded')
    now = pg.evaluate('c => NOWLIB.shape(NOWLIB.parseProfile(document), c)', C)

    print('■ 対戦カードと注目ポイント')
    cards = {}
    for e in D['events']['list']:
        if e['date'] < today: continue
        sid = e['url'].rstrip('/').split('/')[-1]
        cs = pg.evaluate(f'async u => NOWLIB.parseCards(await ({DOC})(u))', f'/schedule/{sid}/')
        if not cs: print(f'  {e["md"]} ({sid}) カードはまだ出ていない'); continue
        cards[sid] = cs
        print(f'  {e["md"]} ({sid}) {len(cs)}試合  https://www.noah.co.jp/schedule/{sid}/')
        for i, c in enumerate(cs):
            p = point(sid, c)
            who = ' vs '.join('&'.join(f'{m["name"]}({m["id"]})' for m in s) for s in c['sides'])
            print(f'    {i + 1}. {c["name"]} | {who}')
            print(f'       → {"注目ポイントあり「" + p["h"] + "」" if p else "★注目ポイントなし"}')
            if not p: todo.append(f'{e["md"]} 第{i + 1}試合の注目ポイント')
    # 手で「欠場中」にした選手(now.out.ids)が対戦カードに出ていたら、復帰している。印を外す
    back = sorted({m['name'] for cs in cards.values() for c in cs for s in c['sides'] for m in s if m['id'] in D['now']['out'].get('ids', [])})
    if back: print('  ★手で欠場中にした選手が対戦カードに出ている(data.json の now.out.ids から外す):', back); todo.append('欠場中の印を外す(' + '・'.join(back) + ')')
    past = sorted({p['ev'] for p in D['now'].get('points', []) if p.get('ev') and not any(e['url'].rstrip('/').endswith('/' + p['ev']) and e['date'] >= today for e in D['events']['list'])})
    if past: print('  終わった大会の注目ポイントが残っている(消してよい):', past)

    print('■ 王者・ユニット・対戦カード')
    if json.dumps(now, ensure_ascii=False, sort_keys=True) != json.dumps(NA['now'], ensure_ascii=False, sort_keys=True):
        print('  王者かユニットが、前に作ったときから変わった'); todo.append('王者・ユニットの変更')
    else: print('  王者・ユニットは変わりなし')
    for sid, cs in cards.items():
        if json.dumps(cs, ensure_ascii=False, sort_keys=True) != json.dumps(NA['cards'].get(sid), ensure_ascii=False, sort_keys=True):
            print(f'  {sid} の対戦カードが、前に作ったときから変わった'); todo.append(f'{sid} の対戦カードの変更')

    print('■ 後楽園ホールの試合映像(今: ' + KA['date'] + ' / ' + KA['video'] + ')')
    evs = pg.evaluate(f'async () => KRLIB.parseResult(await ({DOC})("/result/"))')
    ts = PK.titles(pg.evaluate(f'async () => KRLIB.parseMovies(await ({DOC})("/"))'))
    for e in evs[:4]:
        if e['date'] <= KA['date']: break
        files = pg.evaluate(f'async u => KRLIB.parsePhotos(await ({DOC})(u))', f'/schedule/{e["id"]}/')
        dg = [t for t in ts if pg.evaluate('a => KRLIB.isDigest(a[0], a[1])', [t['t'], e['date']])]
        ok = len(files) >= 3 and dg
        print(f'  {e["date"]} ({e["id"]}) 写真 {len(files)}枚 / ダイジェスト {dg[0]["v"] if dg else "まだ"}' + (' → ★入れ替えられる' if ok else ' → まだ待ち'))
        if ok: todo.append(f'{e["date"]} 後楽園の映像と写真'); break
    else: pass
    if not any('映像と写真' in t for t in todo): print('  入れ替えなし')

    print('■ 大会日程')
    have = {e['url'].rstrip('/').split('/')[-1] for e in D['events']['list']}
    up = pg.evaluate(f'async () => KRLIB.parseResult(await ({DOC})("/schedule/"))')
    new = sorted((e['date'], e['id']) for e in up if e['id'] not in have and e['date'] >= today)
    if new: print('  公式の日程にあって、LPの大会日程に無い後楽園ホール大会(足すかどうかは依頼者に確認):', new)
    left = [e['md'] for e in D['events']['list'] if e['date'] >= today]
    print('  LPに載っている、これからの大会:', left)
    if len(left) <= 1 and new: todo.append('大会日程の追加(依頼者に確認)')
    b.close()

print('CHECK: ' + ('要対応 ' + ' / '.join(todo) if todo else '変わりなし'))
