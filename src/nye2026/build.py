#!/usr/bin/env python3
"""NOAH "THE NEW YEAR" EVE 2026 LP builder: data.json (+ unannounced.json) -> out/index.html
usage: python3 build.py [--noindex] [--out PATH]
画像は prep_img.py が uploads/ から out/img/ に作る
"""
import json, os, html, urllib.parse, argparse, random, math

ap = argparse.ArgumentParser()
ap.add_argument('--noindex', action='store_true')
ap.add_argument('--out', default='out/index.html')
args = ap.parse_args()

D = json.load(open('data.json', encoding='utf-8'))
U = json.load(open('unannounced.json', encoding='utf-8')) if os.path.exists('unannounced.json') else {}
E, T, TK, KV, LG = D['event'], D['theme'], D['tickets'], D['kv'], D['logo']
esc = html.escape
GTM = 'GTM-KQF9WVX'
map_q = E.get('venue_map', E['venue'])
map_url = 'https://www.google.com/maps/search/?api=1&query=' + urllib.parse.quote(map_q + ' ' + E['address'])
BCS = D.get('broadcasts') or []
TS = E.get('title_sponsor', '')
title = (TS + ' presents ' if TS else '') + E['title']
def ts_mark(cls):
    if not TS: return ''
    return f'<span class="ts {cls}"><img src="img/lineyahoo_white.png" alt="{TS}" width="600" height="105">presents</span>'

def catch_html():
    s = esc(E['catch'])
    for k, v in E.get('catch_ruby', {}).items():
        s = s.replace(esc(k), f'<ruby>{esc(k)}<rt>{esc(v)}</rt></ruby>')
    # 「、」の後ろでだけ改行させる(言葉の途中で折り返さない)
    parts = s.split('、')
    return ''.join(f'<span class="ib">{x}{"、" if i < len(parts) - 1 else ""}</span>' for i, x in enumerate(parts))

# ---------- MVに合わせた質感(ざらつき・にじみ・花火)。SVGを data URI で埋め込む ----------
def svg_uri(svg): return 'data:image/svg+xml,' + urllib.parse.quote(svg)

GRAIN = svg_uri('<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240"><filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .55 0"/></filter><rect width="100%" height="100%" filter="url(#n)"/></svg>')

def burst(r, cx, cy, rad, col, n=56):
    """MVの花火のような、点線の火花が垂れる形"""
    g = []
    for i in range(n):
        a = 2 * math.pi * i / n + r.uniform(-.05, .05)
        L = rad * r.uniform(.55, 1.0)
        x1, y1 = cx + 6 * math.cos(a), cy + 6 * math.sin(a)
        x2, y2 = cx + L * math.cos(a), cy + L * math.sin(a) + L * .12
        mx, my = cx + L * .6 * math.cos(a), cy + L * .6 * math.sin(a)
        g.append(f'<path d="M{x1:.0f} {y1:.0f}Q{mx:.0f} {my:.0f} {x2:.0f} {y2:.0f}" stroke="{col}" stroke-width="{r.uniform(1,1.8):.1f}" stroke-dasharray="{r.randint(2,5)} {r.randint(3,7)}" fill="none" opacity="{r.uniform(.35,.8):.2f}"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{rad*.08:.0f}" fill="{col}" opacity=".5"/>')
    return ''.join(g)

def fireworks(seed, W, H, spec):
    r = random.Random(seed)
    body = ''.join(burst(r, *s) for s in spec)
    return svg_uri(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">{body}</svg>')

FW_CATCH = fireworks(1231, 1600, 600, [(140, 120, 210, T['gold']), (1450, 150, 230, T['pink']), (1300, 520, 120, T['gold_d'])])
FW_FOOT = fireworks(101, 1600, 500, [(160, 520, 300, T['gold_d']), (1480, 80, 220, T['pink'])])

# ---------- partials ----------
def nav_links():
    items = [('info', '大会情報')]
    if D['matches'].get('show'): items.insert(0, ('match', '対戦カード'))
    if BCS: items.append(('broadcast', '放送情報'))
    if D.get('event_info', {}).get('show'): items.append(('event', 'イベント'))
    if D.get('news'): items.append(('news', 'ニュース'))
    items.append(('ticket', 'チケット'))
    if D.get('goods', {}).get('show'): items.append(('goods', 'グッズ'))
    if D.get('videos'): items.append(('movie', '動画'))
    items.append(('access', 'アクセス'))
    return ''.join(f'<a href="#{i}">{t}</a>' for i, t in items)

def sec_head(ja, en):
    return f'<div class="sec__head"><h2 class="sec__ja">{ja}</h2><span class="sec__rule"></span><p class="sec__en">{en}</p></div>'

def broadcast_section():
    if not BCS: return ''
    cards = ''.join(f'''
        <div class="bc box"><img class="bc__img" src="{esc(b['img'])}" alt="{esc(b['name'])}" loading="lazy" width="960" height="540">
          <div class="bc__body"><p class="bc__label">{esc(b['label'])}</p><p class="bc__title">{esc(b['text'])}</p><p class="bc__note">{esc(E['date_ja'])}　試合開始 {esc(E['start'])}</p>
          <a class="btn btn--pri" href="{esc(b['url'])}" target="_blank" rel="noopener"><span>{esc(b['btn'][:-2])}<span class="nw">{esc(b['btn'][-2:])} ↗</span></span></a></div></div>''' for b in BCS)
    return f'''
  <section id="broadcast" class="sec">
    <div class="wrap">
      {sec_head('放送情報', 'LIVE STREAMING')}
      <a href="{esc(D['free_live'])}" class="box free27" target="_blank" rel="noopener"><b>ABEMA（NOAHチャンネル）</b><strong>第2試合まで無料生中継 ↗</strong></a>
      <div class="bcs">{cards}
      </div>
    </div>
  </section>'''

def match_section():
    M = D['matches']
    if not M.get('show'): return ''
    def side(m, k):
        role = m.get(k+'_role'); unit = m.get(k+'_unit')
        names = '<br>'.join('<span class="nw">'+esc(x)+'</span>' for x in m[k].split('＆'))
        return f'<div class="mc__p">{("<span class=\"mc__role\">"+esc(role)+"</span>") if role else ""}<b>{names}</b>{("<small>"+esc(unit)+"</small>") if unit else ""}</div>'
    def card(m):
        f = m.get('feature')
        alt = m['title'] + (' ' + m['a'] + ' vs ' + m['b'] if m.get('a') else '')
        img = (f'<img class="mc__img" src="{esc(m["img_sm"])}" srcset="{esc(m["img_sm"])} 960w, {esc(m["img"])} 1920w" sizes="{"(max-width:900px) 100vw, 960px" if f else "(max-width:900px) 100vw, 480px"}" alt="{esc(alt)}" loading="lazy" width="1920" height="1080">') if m.get('img') else ''
        if m.get('names'):
            body = (('<p class="mc__nh">'+esc(m['names_head'])+'</p>') if m.get('names_head') else '') + '<p class="mc__names">' + '<i>／</i>'.join('<span>'+esc(x)+'</span>' for x in m['names']) + (('<i>／</i><span>'+esc(m['names_tail'])+'</span>') if m.get('names_tail') else '') + '</p>'
        elif m.get('a'):
            body = f'<div class="mc__vs">{side(m,"a")}<span class="mc__x en">VS</span>{side(m,"b")}</div>'
        else:
            body = f'<p class="mc__text">{esc(m.get("text",""))}</p>'
        return f'''
      <div class="mc box{" mc--l" if f else ""}">{img}
        <div class="mc__body"><p class="mc__no">{esc(m.get('no',''))}</p><p class="mc__title">{esc(m['title'])}</p>{('<p class="mc__sub en">'+esc(m['sub'])+'</p>') if m.get('sub') else ''}
          {body}
          {('<p class="mc__note">※'+esc(m['note'])+'</p>') if m.get('note') else ''}{points(m)}</div></div>'''
    def points(m):
        p = m.get('points')
        if not p: return ''
        phrases = p['h'].splitlines()
        headline = ''.join('<span>' + esc(t) + '</span>' for t in phrases) if len(phrases) > 1 else esc(p['h'])
        return ('<div class="mc__pt"><p class="mc__ptl">' + esc(M.get('points_label', '見どころ')) + '</p><p class="mc__pth">' + headline + '</p>'
                + ''.join('<p class="mc__ptx">' + esc(x) + '</p>' for x in p.get('x', [])) + '</div>')
    big = ''.join(card(m) for m in M['items'] if m.get('feature'))
    rest = ''.join(card(m) for m in M['items'] if not m.get('feature'))
    return f'''
  <section id="match" class="sec">
    <div class="wrap">{sec_head('対戦カード', 'MATCH CARD')}{big}
      <div class="mcs">{rest}
      </div>
      <p class="mc__foot">※{esc(M.get('footnote',''))}</p></div>
  </section>'''

def event_section():
    V = D.get('event_info', {})
    if not V.get('show'): return ''

    day = ''.join(f'<a href="{esc(url)}" target="_blank" rel="noopener" class="box card27"><img src="{esc(image)}" alt="{esc(title)}のご案内" width="1920" height="1080" loading="lazy"><div class="item27"><b>{esc(time)}</b><h3>{esc(title)}</h3><p>{esc(body)}</p><span class="ev__link">参加方法を見る ↗</span></div></a>' for time,title,body,url,image in V['day'])
    return f'''
  <section id="event" class="sec sec--alt">
    <div class="wrap">{sec_head('イベント', 'EVENT')}
      <h3 class="day27">12.31　横浜BUNTAI 会場イベント</h3>
      <div class="grid27">{day}</div>
      <div class="box feature27">
        <img src="{esc(V['img'])}" loading="lazy" width="1620" height="1080" alt="公開調印式で向き合う内藤哲也と清宮海斗">
        <div class="item27"><b>12.26　開催終了</b><h3>{esc(V['title'])}</h3><p>{esc(V['text'])}</p><div class="archive27"><a class="ev__link" href="{esc(V['url'])}" target="_blank" rel="noopener">会見レポートと写真 ↗</a><a class="ev__link" href="{esc(V['archive'])}" target="_blank" rel="noopener">会見動画を見る ↗</a></div></div>
      </div>
    </div>
  </section>'''

def guide_block():
    G = D.get('guide', {})
    if not G.get('show'): return ''
    return f'''
      <a class="gdn box" href="{esc(G['url'])}" target="_blank" rel="noopener"><img class="gdn__img" src="{esc(G['img'])}" alt="{esc(G['title'])}" width="720" height="160" loading="lazy">
        <div class="gdn__body"><p class="gdn__label">{esc(G['label'])}</p><p class="gdn__title">{esc(G['title'])}</p><p class="gdn__text">{esc(G['text'])}</p><span class="btn btn--pri">{esc(G['btn'])} ↗</span></div></a>'''

def goods_section():
    G = D.get('goods', {})
    if not G.get('show'): return ''

    cards = []
    additions = []
    for title,price,body,key in G['additions']:
        pic = f'img/goods_{key}.jpg'
        url = 'https://www.noah.co.jp/news/' + key.split('_')[0] + '/'
        additions.append(f'''<article class="box card27">
          <a href="{pic}" target="_blank" rel="noopener"><img src="{pic}" alt="{esc(title)}の画像を拡大" loading="lazy" width="1920" height="1080"></a>
          <div class="item27"><h3>{esc(title)}</h3><b>{esc(price)}</b><p>{esc(body)}</p>
          <div class="archive27"><a class="ev__link" href="{pic}" target="_blank" rel="noopener">画像を拡大 ↗</a><a class="ev__link" href="{url}" target="_blank" rel="noopener">公式のお知らせ ↗</a></div></div></article>''')
    for title,price,body,num in G['items']:
        pic = f'img/goods27_{num}.jpg'
        cards.append(f'''<a class="box {'feature27' if not cards else 'card27'}" href="{pic}" target="_blank" rel="noopener">
          <img src="{pic}" alt="{esc(title)}の価格一覧" loading="lazy" width="1920" height="1080">
          <div class="item27"><h3>{esc(title)}</h3><b>{esc(price)}</b><p>{esc(body)}</p><span class="ev__link">商品画像を拡大 ↗</span></div></a>''')
    return f'''
  <section id="goods" class="sec sec--alt">
    <div class="wrap">{sec_head('グッズ', 'GOODS')}
      <div class="grid27">
        <div class="box item27"><b>12:30〜　会場前特設ブース</b><h3>ガチャ販売開始予定</h3></div>
        <div class="box item27"><b>13:00〜　会場内グッズ売店</b><h3>開場・グッズ販売開始</h3><p>今大会はグッズの事前予約はありません。</p></div>
      </div>
      <h3 class="day27">新商品・購入特典</h3>
      <div class="grid27">{''.join(additions)}</div>
      <p class="day27">12.31 横浜BUNTAI販売グッズ<br><small>表示は会場価格です。通販価格は各画像でご確認ください。</small></p>
      {cards[0]}<div class="grid27">{''.join(cards[1:])}</div>
      <div class="gd box"><p class="gd__text">{esc(G['text'])}</p>
        <a class="btn btn--pri" href="{esc(G['shop_url'])}" target="_blank" rel="noopener">{esc(G['shop_btn'])} ↗</a><br>
        <a class="ev__link" href="{esc(G['url'])}" target="_blank" rel="noopener">公式グッズ情報を見る ↗</a></div>
    </div>
  </section>'''

def collection(items, tag, cls, limit, label):
    def group(rows):
        return f'<{tag} class="{cls}">' + ''.join(rows) + f'</{tag}>'
    visible = group(items[:limit])
    if len(items) <= limit:
        return visible
    return (visible + '<details class="archive"><summary>'
            f'<span>{label}をもっと見る（{len(items)-limit}件）</span>'
            f'<span>{label}を閉じる</span></summary>' + group(items[limit:]) + '</details>')

def news_section():
    N = D.get('news') or []
    if not N: return ''
    items = [f'''
      <li class="news__item"><a href="{esc(n['url'])}" target="_blank" rel="noopener"><time>{esc(n['date'])}</time><span class="news__title">{esc(n['title'])}</span><span class="news__arrow">→</span></a></li>''' for n in N]
    return f'''
  <section id="news" class="sec">
    <div class="wrap">{sec_head('ニュース', 'NEWS')}{collection(items, 'ul', 'news', 5, 'ニュース')}</div>
  </section>'''

def seat_rows():
    out = ''
    for s in TK['seats']:
        status = s.get('status', '')
        tag = 'tag tag--sold' if status == '売り切れ' else 'tag'
        hot = f'<span class="{tag}">{esc(status)}</span>' if status else ''
        note = s['note']
        out += f'''
          <tr><th>{esc(s['name'])}{hot}{('<small>※'+esc(note)+'</small>') if note else ''}</th><td>{esc(s['adv'])}</td><td>{esc(s['door'])}</td></tr>'''
    return out

def sales_rows():
    out = ''
    for s in TK['sales']:
        lab = f'<a href="{esc(s["url"])}" target="_blank" rel="noopener">{esc(s["label"])} ↗</a>' if s.get('url') else esc(s['label'])
        out += f'''
          <li><span class="sale__label">{lab}</span><span class="sale__date">{esc(s['date'])}</span>{('<span class="sale__note">'+esc(s['note'])+'</span>') if s.get('note') else ''}</li>'''
    return out

def playguides():
    return ''.join(f'''
        <a class="pg box" href="{esc(p['url'])}" target="_blank" rel="noopener"><span class="pg__name">{esc(p['name'])}</span><span class="pg__note">{esc(p['note'])}</span><span class="pg__go">チケットを購入する ↗</span><span class="pg__until">{esc(p['deadline'])}</span></a>''' for p in TK['playguides'])

def li(xs): return ''.join(f'<li>{esc(x)}</li>' for x in xs)

def video_section():
    V = D.get('videos') or []
    if not V: return ''
    cards, yt = [], False
    for v in V:
        if v.get('type') == 'mp4':
            cards.append(f'''
      <div class="video box"><video class="video__mp4" src="{esc(v['src'])}" poster="{esc(v['poster'])}" controls playsinline preload="none" width="1280" height="720"></video>{'<p class="video__title">'+esc(v['title'])+'</p>' if v.get('title') else ''}</div>''')
        else:
            yt = True
            vid = esc(v['id'])
            cards.append(f'''
      <div class="video box"><button class="video__frame" type="button" data-id="{vid}" aria-label="{esc(v.get('title') or '動画')}を再生"><img src="img/video_{vid}.jpg" alt="{esc(v.get('title','') or '動画')}" loading="lazy" width="1280" height="720"><span class="video__play"></span></button>{'<p class="video__title">'+esc(v['title'])+'</p>' if v.get('title') else ''}</div>''')
    js = '''
  <script>document.querySelectorAll('.video__frame[data-id]').forEach(function(b){b.addEventListener('click',function(){var f=document.createElement('iframe');f.src='https://www.youtube-nocookie.com/embed/'+b.dataset.id+'?autoplay=1&rel=0';f.title='YouTube video';f.allow='accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share';f.allowFullscreen=true;b.replaceWith(f);f.className='video__iframe';});});</script>''' if yt else ''
    return f'''
  <section id="movie" class="sec sec--alt">
    <div class="wrap">{sec_head('動画', 'MOVIE')}{collection(cards, 'div', 'videos videos--one' if len(V) == 1 else 'videos', 6, '動画')}</div>
  </section>{js}'''

def footer_links():
    return ''.join(f'<li><a href="{esc(l["url"])}" target="_blank" rel="noopener">{esc(l["label"])}</a></li>' for l in D['footer_links'])

def sns_links():
    return ''.join(f'<a href="{esc(x["url"])}" target="_blank" rel="noopener">{esc(x["label"])} ↗</a>' for x in D.get('sns', []) if x.get('url'))

mincho_chars = ''.join(sorted(set(E.get('lead', '') + E['catch'] + ''.join(E.get('catch_ruby', {}).values()))))
MINCHO = 'https://fonts.googleapis.com/css2?family=Noto+Serif+JP:wght@900&display=swap&text=' + urllib.parse.quote(mincho_chars)
noindex = '<meta name="robots" content="noindex,nofollow">\n  ' if args.noindex else ''
desc = f"{E['catch']} ─ {E.get('lead','')}{E['date_ja']} {E['venue']}。プロレスリング・ノア「{title}」特設サイト。"
seat_map = (f'<a class="tk__map" href="{esc(TK["map_url"])}" target="_blank" rel="noopener">横浜BUNTAIの座席図を見る ↗</a>') if TK.get('map_url') else ''
official_btn = f'<a class="btn btn--ghost" href="{esc(E["official_url"])}" target="_blank" rel="noopener">公式大会ページ ↗</a>' if E.get('official_url') else ''
credits_ts = f'<dt>特別協賛</dt><dd class="main">{esc(TS)}</dd>' if TS else ''
VP = E.get('venue_photo')
venue_photo = f'<img class="acc__photo" src="{VP["sm"]}" srcset="{VP["sm"]} 960w, {VP["src"]} 1520w" sizes="(max-width:900px) 100vw, 540px" alt="{esc(map_q)} 外観" loading="lazy" width="1520" height="1080">' if VP else ''
alt = f"{esc(title)} {esc(E['date_ja'])} {esc(E['venue'])}"

# ---------- CSS ----------
CSS = f'''
:root{{--bg:{T['bg']};--bg2:{T['bg2']};--gold:{T['gold']};--gold-d:{T['gold_d']};--red:{T['red']};--pk:{T['pink']};--tx:#F7EEF2;--tx2:#BDAFB7;--line:rgba(241,228,198,.20);--max:1100px;
--ff-en:'Montserrat','Helvetica Neue',Helvetica,Arial,sans-serif;--ff-min:'Noto Serif JP','Hiragino Mincho ProN','Yu Mincho','YuMincho',serif;--ff-ja:'Hiragino Kaku Gothic ProN','Hiragino Sans',Meiryo,'Noto Sans JP',sans-serif;}}
*{{box-sizing:border-box;margin:0;padding:0}}
html{{scroll-behavior:smooth;-webkit-text-size-adjust:100%}}
body{{position:relative;background:var(--bg);color:var(--tx);font-family:var(--ff-ja);font-weight:600;line-height:1.7;letter-spacing:.02em;overflow-x:hidden}}
/* MVと同じ「ざらついた紙」の質感を全体にかける */
body::before{{content:"";position:fixed;inset:0;z-index:200;pointer-events:none;background:url("{GRAIN}");opacity:.07;mix-blend-mode:screen}}
img,video{{max-width:100%;height:auto;display:block}}
a{{color:inherit;text-decoration:none}}
ul{{list-style:none}}
.en{{font-family:var(--ff-en)}}
.wrap{{width:min(100% - 40px,var(--max));margin:0 auto}}
.sec{{position:relative;padding:96px 0}}
.sec--alt{{background:radial-gradient(ellipse 60% 50% at 12% 15%,rgba(110,52,84,.16),transparent 70%),radial-gradient(ellipse 50% 60% at 88% 85%,rgba(154,58,88,.10),transparent 70%),#1d151c}}
.sec__head{{text-align:center;margin-bottom:48px}}
.sec__ja{{font-weight:800;font-size:clamp(26px,3.6vw,38px);letter-spacing:.16em;line-height:1.2;color:var(--gold)}}
.sec__rule{{display:block;width:96px;height:2px;background:var(--pk);margin:18px auto 12px}}
.sec__en{{font-family:var(--ff-en);font-weight:800;font-size:13px;color:var(--pk);letter-spacing:.32em}}
.box{{background:rgba(37,27,35,.82);border:1px solid var(--line);border-radius:4px}}
.btn{{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:52px;padding:12px 28px;border-radius:3px;font-weight:800;font-size:15px;letter-spacing:.08em;transition:.2s;white-space:nowrap}}
.btn--pri{{background:var(--gold);color:#1a1219}}
.btn--pri:hover{{background:#fff6e2}}
.btn--ghost{{border:2px solid var(--gold);color:var(--gold)}}
.btn--ghost:hover{{background:rgba(241,228,198,.12)}}

/* header */
.topwrap{{position:sticky;top:0;z-index:100;background:rgba(21,16,21,.92);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}}
.header{{display:flex;align-items:center;justify-content:space-between;gap:16px;height:68px}}
.header__logo{{display:flex;flex-direction:column;align-items:center;gap:2px}}
.header__logo img{{height:38px;width:auto}}
.header__logo img.lk{{height:50px}}
.ts{{display:flex;align-items:center;justify-content:center;gap:.4em;color:#fff;font-family:var(--ff-en);font-weight:700;line-height:1}}
.ts img{{width:auto}}
.header__ts{{font-size:9px}}.header__logo .header__ts img{{height:9px}}
.footer__ts{{font-size:20px;margin:0 auto 10px}}.footer__ts img{{height:22px}}
.header__nav{{display:flex;gap:28px;font-weight:700;font-size:14px;letter-spacing:.1em}}
.header__nav a{{position:relative;padding:4px 0}}
.header__nav a::after{{content:"";position:absolute;left:0;bottom:-2px;width:0;height:2px;background:var(--pk);transition:.25s}}
.header__nav a:hover{{color:var(--gold)}}
.header__nav a:hover::after{{width:100%}}
.header__cta{{min-height:40px;padding:8px 22px;font-size:13px}}
.spnav{{display:none}}

/* hero */
.hero{{background:#0f0c10}}
.hero__img{{width:100%;max-width:1920px;margin:0 auto;aspect-ratio:16/9;object-fit:cover}}
@media (max-width:600px){{.hero__img{{aspect-ratio:3/4}}}}
.hero__bar{{border-top:1px solid var(--line);border-bottom:1px solid var(--line);background:#1a1419}}
.hero__bar .wrap{{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:10px 40px;padding:18px 0}}
.hero__date{{font-family:var(--ff-en);font-weight:800;font-size:30px;letter-spacing:.02em;line-height:1;color:var(--gold)}}
.hero__date small,.datecard__d small{{font-size:.5em;margin-left:8px;padding-bottom:3px;border-bottom:2px solid var(--gold);vertical-align:.5em}}
.hero__venue{{font-size:18px;font-weight:800}}
.hero__time{{font-size:14px;color:var(--tx2)}}
.hero__time i{{font-style:normal}}
.hero__time b{{color:var(--tx);margin-left:4px;font-family:var(--ff-en)}}

/* catch */
.catchsec{{position:relative;padding:96px 0 84px;text-align:center;overflow:hidden;background:url("{FW_CATCH}") center/cover no-repeat}}
.catch__lead{{display:inline-block;font-family:var(--ff-min);font-weight:900;font-size:clamp(14px,1.6vw,17px);letter-spacing:.3em;color:var(--tx);padding:6px 0 6px .3em;border-top:1px solid var(--pk);border-bottom:1px solid var(--pk)}}
.catch__ja{{font-family:var(--ff-min);font-weight:900;font-size:clamp(32px,6.2vw,68px);letter-spacing:.16em;line-height:1.5;margin-top:26px;color:var(--gold);text-shadow:0 0 28px rgba(241,228,198,.25)}}
.catch__ja ruby{{ruby-position:over}}
.catch__ja .ib{{display:inline-block}}
.catch__ja rt{{font-size:.32em;letter-spacing:.3em;color:var(--pk)}}

/* info */
.infogrid{{display:grid;grid-template-columns:1.1fr .9fr;gap:28px}}
.card{{padding:32px}}
.card__title{{font-weight:800;letter-spacing:.2em;font-size:14px;color:var(--gold);margin-bottom:18px;padding-bottom:12px;border-bottom:1px solid var(--line)}}
.card__title small{{font-family:var(--ff-en);font-size:10px;margin-left:10px;letter-spacing:.25em}}
.datecard__d{{font-family:var(--ff-en);font-weight:800;font-size:54px;line-height:1;color:var(--gold)}}
.datecard__v{{font-size:22px;font-weight:800;margin:16px 0 4px}}
.datecard__a{{color:var(--tx2);font-size:14px}}
.datecard__t{{display:flex;gap:32px;margin:18px 0 24px;padding-top:18px;border-top:1px solid var(--line)}}
.datecard__t div span{{display:block;font-size:12px;letter-spacing:.2em;color:var(--tx2);white-space:nowrap}}
.datecard__t div b{{font-family:var(--ff-en);font-weight:800;font-size:28px}}
.datecard__btns{{display:flex;gap:12px;flex-wrap:wrap}}
.cre dl{{display:grid;grid-template-columns:auto 1fr;gap:10px 18px;font-size:14px}}
.cre dt{{color:var(--gold);white-space:nowrap;font-weight:800;letter-spacing:.1em;font-size:13px;padding-top:2px}}
.cre dd{{color:var(--tx2);line-height:1.8}}
.cre dd.main{{color:var(--tx);font-size:16px}}
.cre dd a{{color:var(--tx);border-bottom:1px solid var(--gold)}}

/* broadcast */
.bcs{{display:grid;grid-template-columns:repeat(2,1fr);gap:24px}}
.bc{{display:flex;flex-direction:column;overflow:hidden}}
.bc__img{{width:100%;aspect-ratio:16/9;object-fit:cover;border-bottom:1px solid var(--line)}}
.bc__body{{display:flex;flex-direction:column;flex:1;padding:24px 26px 26px}}
.bc__label{{font-family:var(--ff-en);font-weight:800;font-size:11px;letter-spacing:.24em;color:var(--pk)}}
.bc__title{{font-size:21px;font-weight:800;margin-top:6px}}
.bc__note{{color:var(--tx2);font-size:14px;margin:4px 0 20px;flex:1}}

/* match */
.mc{{overflow:hidden;display:flex;flex-direction:column}}
.mc--l{{max-width:960px;margin:0 auto 28px}}
.mcs{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px;max-width:960px;margin:40px auto 0}}
.mc__img{{width:100%;aspect-ratio:16/9;object-fit:cover;border-bottom:1px solid var(--line)}}
.mc__body{{flex:1;padding:20px 18px 22px;text-align:center;display:flex;flex-direction:column;align-items:center}}
.mc--l .mc__body{{padding:28px 32px 30px}}
.mc__no{{font-size:12px;font-weight:800;letter-spacing:.2em;color:var(--pk);margin-bottom:8px}}
.mc__title{{display:inline-block;font-weight:800;letter-spacing:.12em;font-size:14px;color:var(--bg);background:var(--gold);padding:4px 14px 4px calc(14px + .12em)}}
.mc--l .mc__title{{font-size:15px;letter-spacing:.2em;padding:5px 20px 5px calc(20px + .2em)}}
.mc__sub{{font-size:12px;font-weight:700;letter-spacing:.08em;color:var(--gold);margin-top:8px}}
.mc__vs{{width:100%;display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:12px;margin:16px 0 4px}}
.mc--l .mc__vs{{gap:20px;margin:22px 0 10px}}
.mc__p b{{display:block;font-size:17px;line-height:1.45}}
.mc--l .mc__p b{{font-size:24px;line-height:1.4}}
.mc__p small{{display:block;font-family:var(--ff-en);font-size:10px;color:var(--tx2);letter-spacing:.08em;margin-top:3px}}
.mc__role{{display:block;font-size:11px;letter-spacing:.2em;color:var(--pk);margin-bottom:3px}}
.mc__x{{font-weight:800;font-size:20px;color:var(--gold);font-style:italic}}
.mc--l .mc__x{{font-size:28px}}
.mc__names{{font-size:15px;font-weight:700;line-height:1.8;margin-top:14px}}
.mc__names span,.nw{{white-space:nowrap}}
.mc__nh{{font-size:11px;color:var(--tx2);margin-top:12px}}.mc__nh+.mc__names{{margin-top:4px}}.mc__names i{{font-style:normal;color:var(--tx2);margin:0 .15em}}
.mc__text{{font-size:18px;font-weight:800;margin:auto 0}}
.mc__note{{font-size:12px;color:var(--tx2);margin-top:10px}}
.mc--l .mc__note{{font-size:13px}}
.mc__foot{{text-align:center;font-size:12px;color:var(--tx2);margin-top:16px}}
.mc__pt{{width:100%;text-align:left;margin-top:18px;padding-top:16px;border-top:1px solid var(--line)}}
.mc__ptl{{display:inline-block;font-size:11px;font-weight:800;letter-spacing:.22em;color:var(--pk);border:1px solid var(--pk);padding:2px 10px 2px calc(10px + .22em);margin-bottom:10px}}
.mc__pth{{font-size:16px;font-weight:800;line-height:1.6;margin-bottom:10px;text-wrap:balance}}
.mc__pt,.news__title,.video__title{{line-break:strict;overflow-wrap:anywhere}}
.mc__pth span{{display:inline-block;max-width:100%}}
.mc--l .mc__pth{{font-size:18px}}
.mc__ptx{{font-size:14px;font-weight:500;line-height:1.85;color:#E2D8DE;margin-top:10px;text-wrap:pretty}}
.mc--l .mc__ptx{{font-size:15px}}
/* event */
.ev__layout--chart{{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:24px;max-width:1060px;margin:auto;align-items:center}}
.ev__layout--chart .ev{{flex-direction:column}}
.ev__layout--chart .ev__date{{flex:none;flex-direction:row;gap:10px;padding:12px}}
.ev__layout--chart .ev__date b{{font-size:34px}}
.ev__layout--chart .ev__date small{{margin-top:8px}}
.ev__poster{{display:block;width:100%;max-width:540px;margin:auto;text-align:center;color:var(--gold);cursor:zoom-in}}
.ev__poster img{{width:100%;height:auto;border-radius:4px}}
.ev__poster span,.tk__map{{display:inline-block;padding:12px 0;font-size:14px;font-weight:800;color:var(--gold);text-decoration:underline;text-underline-offset:4px}}
.ev__poster:hover span,.tk__map:hover{{color:#fff}}
@media(max-width:900px){{.ev__layout--chart{{grid-template-columns:1fr;max-width:600px;gap:20px}}}}

.ev__img{{display:block;width:100%;max-width:960px;height:auto;margin:0 auto 20px;border-radius:4px}}
.ev{{display:flex;max-width:960px;margin:0 auto;overflow:hidden}}
.ev__date{{flex:0 0 200px;display:flex;flex-direction:column;align-items:center;justify-content:center;background:var(--gold);color:var(--bg);padding:24px}}
.ev__date b{{font-size:48px;line-height:1}}
.ev__date small{{font-weight:800;letter-spacing:.2em;margin-top:6px}}
.ev__body{{padding:28px 32px}}
.ev__free{{display:inline-block;font-size:12px;font-weight:800;letter-spacing:.12em;color:#fff;background:var(--red);padding:3px 12px}}
.ev__title{{font-size:22px;font-weight:800;line-height:1.5;margin:10px 0 4px}}
.ev__place{{color:var(--tx2);font-size:14px;margin-bottom:14px}}
.ev__list li{{position:relative;padding-left:18px;font-size:15px;line-height:1.9}}
.ev__list li::before{{content:"";position:absolute;left:0;top:.72em;width:7px;height:7px;background:var(--pk);transform:rotate(45deg)}}
.ev__link{{display:inline-block;margin-top:16px;color:var(--gold);font-size:14px;font-weight:800;text-decoration:underline;text-underline-offset:4px}}

.day27{{text-align:center;font-size:18px;margin-bottom:20px}}
.day27 small{{font-size:13px;color:var(--tx2);font-weight:500}}
.free27,.grid27,.feature27{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));max-width:960px;margin:0 auto 22px;gap:22px}}
.free27{{max-width:none;align-items:center;text-align:center;padding:20px;gap:8px}}
.free27 strong,.item27 b{{color:var(--gold)}}
.item27{{padding:22px;overflow-wrap:anywhere}}
.item27 h3{{font-size:18px;margin:4px 0 6px;text-wrap:balance}}
.item27 p{{font-size:14px;font-weight:500;line-height:1.85;color:#e2d8de;margin-top:8px}}
.card27,.feature27{{overflow:hidden}}
.feature27{{align-items:center;gap:0}}
.card27 img,.feature27 img{{width:100%;height:auto;display:block}}
.grid27 a:hover,.feature27:hover,.free27:hover{{border-color:var(--gold)}}
@media(max-width:760px){{.grid27,.feature27,.free27{{grid-template-columns:minmax(0,1fr)}}.item27{{padding:17px}}.free27{{font-size:14px}}.day27{{font-size:16px}}}}
/* goods */
.gdn{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px;align-items:center;margin-top:36px;padding:24px;transition:border-color .2s}}
.gdn:hover{{border-color:var(--gold)}}
.gdn__img{{width:100%;height:auto;border-radius:4px;display:block}}
.gdn__label{{font-size:12px;font-weight:800;letter-spacing:.12em;color:var(--pk)}}
.gdn__title{{font-size:21px;font-weight:800;margin:4px 0 8px}}
.gdn__text{{font-size:14px;color:var(--tx2);line-height:1.8;margin-bottom:16px}}
.gd{{max-width:960px;margin:0 auto;padding:32px;text-align:center}}
.gd__text{{font-size:16px;margin-bottom:22px}}
/* news and video archives */
.archive summary{{margin:24px auto 0;display:flex;align-items:center;justify-content:center;gap:12px;list-style:none;cursor:pointer;border:1px solid var(--line);min-height:48px;width:100%;max-width:360px;color:var(--gold);font-weight:700;font-size:14px}}
.archive summary::-webkit-details-marker{{display:none}}
.archive summary:hover,.archive summary:focus-visible{{border-color:var(--gold)}}
.archive summary::after{{content:"";border-right:2px solid;border-bottom:2px solid;width:8px;height:8px;transform:translateY(-2px) rotate(45deg)}}
.archive[open] summary{{margin-bottom:24px}}
.archive[open] summary::after{{transform:translateY(2px) rotate(225deg)}}
.archive[open] summary span:first-child,.archive:not([open]) summary span:last-child{{display:none}}
/* news */
.news{{border-top:1px solid var(--line)}}
.news__item a{{display:flex;align-items:center;gap:22px;padding:22px 6px;border-bottom:1px solid var(--line)}}
.news__item time{{font-family:var(--ff-en);color:var(--gold);font-weight:800;white-space:nowrap}}
.news__title{{flex:1;font-size:15px}}

/* tickets */
.tk__status{{text-align:center;margin-bottom:40px}}
.tk__status span{{display:inline-block;background:var(--red);color:#fff;font-weight:800;padding:7px 28px;letter-spacing:.2em;font-size:14px}}
.tk__h{{font-size:19px;font-weight:800;letter-spacing:.12em;margin:0 0 16px;display:flex;align-items:center;gap:14px}}
.tk__h::after{{content:"";flex:1;height:1px;background:var(--line)}}
.tk__h::before{{content:"";width:10px;height:10px;background:var(--pk);transform:rotate(45deg)}}
.tk__block{{margin-bottom:52px}}
.pgs{{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}}
.pg{{display:flex;flex-direction:column;padding:24px;transition:.2s}}
.pg:hover{{border-color:var(--gold);transform:translateY(-2px)}}
.archive27{{display:flex;flex-wrap:wrap;column-gap:18px}}
.pg__until{{display:block;text-align:center;color:var(--pk);font-size:14px;font-weight:800;margin-top:10px;letter-spacing:0;line-height:1.6}}
.pg__name{{font-size:19px;font-weight:800}}
.pg__note{{font-size:13px;color:var(--tx2);margin:6px 0 18px;flex:1}}
.pg__go{{display:flex;align-items:center;justify-content:center;min-height:48px;border-radius:3px;background:var(--gold);color:#1a1219;font-weight:800;font-size:14px;letter-spacing:.08em}}
.price{{width:100%;border-collapse:collapse;font-size:15px}}
.price th,.price td{{padding:15px 20px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}}
.price thead th{{color:var(--gold);font-size:13px;letter-spacing:.2em;border-bottom:2px solid var(--gold)}}
.price td{{font-family:var(--ff-en);font-weight:700;white-space:nowrap;text-align:right;width:22%}}
.price thead th:not(:first-child){{text-align:right}}
.price tbody th{{font-weight:800}}
.price tbody th small{{display:block;font-size:12px;color:var(--tx2);font-weight:600;margin-top:2px}}
.price tbody tr:last-child th,.price tbody tr:last-child td{{border-bottom:0}}
.tag{{display:inline-block;margin-left:10px;background:var(--red);color:#fff;font-size:11px;padding:2px 9px;vertical-align:2px;letter-spacing:.06em}}
.tag--sold{{background:var(--gold);color:var(--bg)}}
.sales{{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}}
.sales li{{padding:18px 22px;display:flex;flex-direction:column;gap:4px;border-left:3px solid var(--line);background:rgba(37,27,35,.6)}}
.sales li:last-child{{border-left-color:var(--pk);background:rgba(241,228,198,.10)}}
.sale__label{{color:var(--gold);font-size:14px;font-weight:800;letter-spacing:.06em}}
.sale__label a{{border-bottom:1px solid var(--gold)}}
.sale__date{{font-size:17px;font-weight:800}}
.sale__note{{font-size:12px;color:var(--tx2)}}
.notes{{padding:24px 28px}}
.notes + .notes{{margin-top:16px}}
.notes h4{{font-size:14px;font-weight:800;letter-spacing:.12em;color:var(--gold);margin-bottom:10px}}
.notes li{{position:relative;padding-left:16px;font-size:13px;color:var(--tx2);line-height:1.8;margin-bottom:4px}}
.notes li::before{{content:"※";position:absolute;left:0;color:var(--pk)}}

/* video */
.videos{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,460px),1fr));gap:24px}}
.videos--one{{max-width:900px;margin:0 auto;grid-template-columns:1fr}}
.video{{overflow:hidden;padding:0}}
.video__mp4{{width:100%;aspect-ratio:16/9;background:#000}}
.video__frame{{position:relative;display:block;width:100%;aspect-ratio:16/9;padding:0;border:0;cursor:pointer;overflow:hidden;background:#000}}
.video__frame img{{width:100%;height:100%;object-fit:cover}}
.video__play{{position:absolute;left:50%;top:50%;width:76px;height:76px;margin:-38px 0 0 -38px;border-radius:50%;background:var(--gold)}}
.video__play::after{{content:'';position:absolute;left:30px;top:22px;border-style:solid;border-width:16px 0 16px 26px;border-color:transparent transparent transparent #1a1219}}
.video__iframe{{width:100%;aspect-ratio:16/9;border:0;display:block}}
.video__title{{padding:14px 18px;font-size:14px}}

/* access */
.acc{{display:grid;grid-template-columns:1fr 1fr;gap:32px;align-items:start}}
.acc__photo{{width:100%;aspect-ratio:1520/1080;object-fit:cover;border:1px solid var(--line);border-radius:4px;margin-bottom:24px}}
.acc__venue{{font-size:30px;font-weight:800;line-height:1.3}}
.acc__addr{{color:var(--tx2);margin:12px 0 10px;font-size:15px}}
.acc__route li{{font-size:15px;line-height:1.9;padding-left:18px;position:relative}}
.acc__route li::before{{content:"";position:absolute;left:0;top:.72em;width:7px;height:7px;background:var(--pk);transform:rotate(45deg)}}
.acc__map{{margin-top:22px}}
.acc__frame{{aspect-ratio:3/4;border:1px solid var(--line);border-radius:4px;overflow:hidden;background:var(--bg2)}}
.acc__frame iframe{{width:100%;height:100%;border:0}}

/* footer */
.footer{{position:relative;border-top:1px solid var(--line);padding:72px 0 44px;text-align:center;background:url("{FW_FOOT}") center/cover no-repeat,#100c10}}
.footer__logo{{width:min(520px,86%);margin:0 auto 22px}}
.footer__badge{{height:56px;width:auto;margin:0 auto 30px}}
.footer__links{{display:flex;flex-wrap:wrap;justify-content:center;gap:10px 28px;font-size:13px;color:var(--tx2);margin-bottom:24px}}
.footer__links a{{white-space:nowrap}}
.footer__links a:hover{{color:var(--gold)}}
.footer__sns{{display:flex;flex-wrap:wrap;justify-content:center;gap:12px;margin-bottom:30px}}
.footer__sns a{{display:inline-flex;align-items:center;border:1px solid var(--gold);color:var(--gold);border-radius:3px;padding:9px 22px;font-weight:800;font-size:13px;letter-spacing:.06em}}
.footer__sns a:hover{{background:var(--gold);color:#1a1219}}
.footer__copy{{font-family:var(--ff-en);font-size:11px;color:var(--tx2);letter-spacing:.1em}}

/* ---- SP ---- */
@media (max-width:900px){{
  .wrap{{width:min(100% - 32px,var(--max))}}
  .sec{{padding:64px 0}}
  .sec__head{{margin-bottom:32px}}
  .header{{height:56px}}
  .header__logo img{{height:30px}}
  .header__logo img.lk{{height:42px}}
  .header__nav{{display:none}}
  .header__cta{{min-height:36px;padding:6px 14px;font-size:12px}}
  .spnav{{display:flex;gap:22px;overflow-x:auto;white-space:nowrap;padding:0 16px 10px;font-weight:700;font-size:13px;letter-spacing:.06em;scrollbar-width:none}}
  .spnav::-webkit-scrollbar{{display:none}}
  .spnav a{{color:var(--tx2)}}
  .hero__bar .wrap{{gap:8px 18px;padding:16px 0}}
  .hero__date{{font-size:26px}}
  .hero__venue{{font-size:16px}}
  .hero__time{{width:100%;text-align:center}}
  .hero__time i{{display:none}} .hero__time .ht-dk{{display:block;order:3}}
  .hero__time{{display:flex;flex-wrap:wrap;justify-content:center;column-gap:.3em}} .hero__time .ht-dk{{width:100%}}
  .datecard__t{{gap:20px}} .datecard__t div span{{letter-spacing:.06em}} .datecard__t div b{{font-size:25px}}
  .catchsec{{padding:60px 0 56px;background-size:auto 100%}}
  .catch__lead{{letter-spacing:.18em}}
  .catch__ja{{letter-spacing:.08em;margin-top:18px}}
  .infogrid{{grid-template-columns:1fr;gap:16px}}
  .card{{padding:22px 20px}}
  .datecard__d{{font-size:42px}}
  .datecard__v{{font-size:19px}}
  .datecard__btns .btn{{flex:1}}
  .cre dl{{grid-template-columns:1fr;gap:2px}}
  .cre dd{{margin-bottom:10px}}
  .bcs{{grid-template-columns:1fr;gap:16px}}
  .bc__body{{padding:20px}}
  .bc__title{{font-size:18px}}
  .bc .btn{{width:100%;white-space:normal;text-align:center;padding:12px 14px;letter-spacing:.02em;font-size:14px}}
  .bc__label{{letter-spacing:.12em}}
  .mcs{{grid-template-columns:1fr;gap:16px;margin-top:28px}}
  .mcs .mc__vs{{gap:6px}}
  .mcs .mc__p b{{font-size:14.5px}}
  .mc--l{{margin-bottom:16px}}
  .mc--l .mc__body{{padding:22px 18px 24px}}
  .mc--l .mc__p b{{font-size:19px}}
  .mc--l .mc__x{{font-size:22px}}
  .ev{{flex-direction:column}}
  .ev__date{{flex:none;flex-direction:row;gap:10px;padding:14px}}
  .ev__date b{{font-size:34px}}
  .ev__date small{{margin-top:8px}}
  .ev__body{{padding:22px 20px}}
  .ev__title{{font-size:18px}}
  .gdn{{grid-template-columns:1fr;gap:16px;padding:16px}}
  .gdn .btn{{width:100%}}
  .gd{{padding:24px 20px}}
  .gd .btn{{width:100%;white-space:normal}}
  .news__item a{{display:grid;grid-template-columns:1fr auto;gap:4px 12px;padding:16px 2px}}
  .news__arrow{{grid-column:2;grid-row:1;color:var(--gold)}}
  .news__title{{grid-column:1/-1;font-size:14px}}
  .tk__block{{margin-bottom:40px}}
  .pgs{{grid-template-columns:1fr;gap:12px}}
  .pg{{padding:18px 20px}}
  .pg__note{{margin-bottom:12px}}
  .price{{font-size:14px}}
  .price th,.price td{{padding:12px 8px}}
  .price td{{width:auto;font-size:13px}}
  .price .tag{{display:block;width:fit-content;margin:4px 0 0}}
  .sales{{grid-template-columns:1fr;gap:10px}}
  .notes{{padding:20px 18px}}
  .acc{{grid-template-columns:1fr;gap:20px}}
  .acc__frame{{aspect-ratio:4/3}}
  .acc__venue{{font-size:24px}}
  .footer__links{{gap:8px 18px;font-size:12px}}
}}
@media (max-width:374px){{
  .mc--l .mc__vs{{gap:6px}}
  .mc--l .mc__p b{{font-size:16px}}
  .mcs .mc__p b{{font-size:14px}}
  .mcs .mc__vs{{gap:4px}}
  .card{{padding-inline:14px}}
  .datecard__d{{font-size:36px}}
  .datecard__t{{gap:12px}}
  .datecard__t div b{{font-size:22px}}
  .ev__body{{padding-inline:14px}}
  .ev__list li,.ev__link{{font-size:13px}}
}}
'''

# ---------- HTML ----------
HTML = f'''<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  {noindex}<title>{esc(title)}｜プロレスリング・ノア</title>
  <meta name="description" content="{esc(desc)}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{esc(title)}｜プロレスリング・ノア">
  <meta property="og:description" content="{esc(desc)}">
  <meta property="og:site_name" content="{esc(title)}｜プロレスリング・ノア">
  <meta property="og:url" content="{esc(E['lp_url'])}">
  <meta property="og:image" content="{esc(E['lp_url'])}img/ogp.jpg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:site" content="@noah_ghc">
  <meta name="theme-color" content="{T['bg']}">
  <link rel="icon" href="img/noah_badge.png">
  <link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@700;800&display=swap" rel="stylesheet">
  <link href="{MINCHO}" rel="stylesheet">
  <!-- Google Tag Manager -->
  <script>(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);}})(window,document,'script','dataLayer','{GTM}');</script>
  <!-- End Google Tag Manager -->
  <style>{CSS}</style>
</head>
<body>
<!-- Google Tag Manager (noscript) -->
<noscript><iframe src="https://www.googletagmanager.com/ns.html?id={GTM}" height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>
<!-- End Google Tag Manager (noscript) -->

<div class="topwrap">
  <header class="header wrap">
    <a href="#top" class="header__logo">{('<img class="lk" src="'+LG['lockup_s']+'" alt="'+esc(title)+'" width="420" height="145">') if LG.get('lockup_s') else (ts_mark('header__ts')+'<img src="'+LG['pc']+'" alt="'+esc(title)+'" width="'+str(LG['w'])+'" height="'+str(LG['h'])+'">')}</a>
    <nav class="header__nav">{nav_links()}</nav>
    <a class="btn btn--pri header__cta" href="#ticket">チケット購入</a>
  </header>
  <nav class="spnav">{nav_links()}</nav>
</div>

<main id="top">
  <section class="hero">
    <h1><picture><source media="(max-width:600px)" srcset="{KV['sp_tall']}" width="960" height="1280"><img class="hero__img" src="{KV['pc']}" srcset="{KV['sp']} 960w, {KV['pc_1280']} 1280w, {KV['pc']} 1920w" sizes="100vw" alt="{alt}" width="1920" height="1080" fetchpriority="high"></picture></h1>
    <div class="hero__bar"><div class="wrap">
      <div class="hero__date">{esc(E['date_label'])}<small>{esc(E['dow'])}</small></div>
      <div class="hero__venue">{esc(E['venue'])}</div>
      <div class="hero__time"><span class="nw">開場<b>{esc(E['open'])}</b></span>{('<span class="ht-dk"><i> ／ </i><span class="nw">ダークマッチ開始<b>'+esc(E['dark'])+'</b></span></span>') if E.get('dark') else ''} ／ <span class="nw">開始<b>{esc(E['start'])}</b></span></div>
    </div></div>
  </section>

  <section class="catchsec">
    <div class="wrap">{('<p class="catch__lead">'+esc(E['lead'])+'</p>') if E.get('lead') else ''}<p class="catch__ja">{catch_html()}</p></div>
  </section>

{match_section()}
  <section id="info" class="sec sec--alt">
    <div class="wrap">
      {sec_head('大会情報', 'INFORMATION')}
      <div class="infogrid">
        <div class="card box datecard">
          <p class="card__title">日時・会場<small>DATE &amp; VENUE</small></p>
          <p class="datecard__d">{esc(E['date_label'])}<small>{esc(E['dow'])}</small></p>
          <p class="datecard__v">{esc(E['venue'])}</p>
          <p class="datecard__a">{esc(E['address'])}</p>
          <div class="datecard__t"><div><span>開場</span><b>{esc(E['open'])}</b></div>{('<div><span>ダークマッチ開始</span><b>'+esc(E['dark'])+'</b></div>') if E.get('dark') else ''}<div><span>開始</span><b>{esc(E['start'])}</b></div></div>
          <div class="datecard__btns"><a class="btn btn--pri" href="#ticket">チケット情報</a>{official_btn}</div>
        </div>
        <div class="card box cre">
          <p class="card__title">主催・協賛<small>CREDITS</small></p>
          <dl>
            <dt>主催</dt><dd class="main">{esc(E['organizer'])}</dd>
            {credits_ts}<dt>協賛</dt><dd>{esc(E['sponsors'])}</dd>
            <dt>お問合せ</dt><dd><a href="{esc(E['contact_url'])}" target="_blank" rel="noopener">プロレスリング・ノア お問合せフォーム ↗</a><br>{esc(E['contact_note'])}</dd>
          </dl>
        </div>
      </div>
    </div>
  </section>
{broadcast_section()}{event_section()}{news_section()}
  <section id="ticket" class="sec">
    <div class="wrap">
      {sec_head('チケット情報', 'TICKET')}
      <p class="tk__status"><span>{esc(TK['status'])}</span></p>

      <div class="tk__block">
        <h3 class="tk__h">チケットを購入する</h3>
        <div class="pgs">{playguides()}
        </div>
      </div>

      <div class="tk__block">
        <h3 class="tk__h">席種・料金</h3>
        {seat_map}
        <table class="price">
          <thead><tr><th>席種</th><th>前売</th><th>当日</th></tr></thead>
          <tbody>{seat_rows()}
          </tbody>
        </table>
      </div>

{f'''      <div class="tk__block">
        <h3 class="tk__h">発売スケジュール</h3>
        <ul class="sales">{sales_rows()}
        </ul>
      </div>
''' if TK.get('sales') else ''}
      <div class="notes box"><h4>高校生シート・小中学生無料について</h4><ul>{li(TK['youth_notes'])}</ul></div>
      <div class="notes box"><h4>ご観戦にあたってのご注意</h4><ul>{li(TK['notes'])}</ul></div>{guide_block()}
    </div>
  </section>
{goods_section()}{video_section()}
  <section id="access" class="sec">
    <div class="wrap">
      {sec_head('アクセス', 'ACCESS')}
      <div class="acc">
        <div>
          {venue_photo}
          <p class="acc__venue">{esc(E['venue'])}</p>
          <p class="acc__addr">{esc(E['address'])}</p>
          <ul class="acc__route">{li(E['access'])}</ul>
          <p class="acc__map"><a class="btn btn--ghost" href="{map_url}" target="_blank" rel="noopener">Googleマップで見る ↗</a></p>
        </div>
        <div class="acc__frame"><iframe loading="lazy" title="{esc(map_q)} 地図" src="https://www.google.com/maps?q={urllib.parse.quote(map_q)}&output=embed" allowfullscreen referrerpolicy="no-referrer-when-downgrade"></iframe></div>
      </div>
    </div>
  </section>
</main>

<footer class="footer">
  <div class="wrap">
    {('<img class="footer__logo" src="'+LG['lockup']+'" alt="'+esc(title)+'" width="1200" height="414" loading="lazy">') if LG.get('lockup') else (ts_mark('footer__ts')+'<img class="footer__logo" src="'+LG['lg']+'" alt="'+esc(title)+'" width="'+str(LG['lg_w'])+'" height="'+str(LG['lg_h'])+'" loading="lazy">')}
    <img class="footer__badge" src="img/noah_badge.png" alt="PRO WRESTLING NOAH" width="123" height="118" loading="lazy">
    <ul class="footer__links">{footer_links()}</ul>
    <div class="footer__sns">{sns_links()}</div>
    <p class="footer__copy">&copy; CyberFight Inc. All Rights Reserved.</p>
  </div>
</footer>
</body>
</html>
'''
open(args.out, 'w', encoding='utf-8').write(HTML)
print('wrote', args.out, len(HTML.encode()), 'bytes', '(noindex)' if args.noindex else '')
