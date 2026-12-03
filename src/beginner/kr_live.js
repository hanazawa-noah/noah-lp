/* 「後楽園ホールの試合映像」を公式サイト(noah.co.jp)に合わせる部品。
   KRLIB … 公式サイトのページから読み取る部品。prep_korakuen.py(作るとき)と、公開後のページ(下の「動かす部分」)の両方が同じものを使う。
   読むページ: /result/(終わった大会の一覧) → 後楽園ホールの大会の /schedule/<番号>/(試合写真) → トップページの動画一覧(全試合ダイジェスト)。
   動画の題名は YouTube の oEmbed で確かめる(題名に「ダイジェスト」と「M.D後楽園」が入っているものだけを使う)。 */
(function () {
  function tx(e) { return e ? e.textContent.replace(/\s+/g, ' ').trim() : '' }
  var L = {
    /* /result/ → 後楽園ホールの大会を新しい順に [{id, date:'2026-11-28'}] */
    parseResult: function (doc) {
      var out = [];
      [].forEach.call(doc.querySelectorAll('article.c-schedule-item'), function (a) {
        var l = a.querySelector('a[href*="/schedule/"]'), m = l && /\/schedule\/(\d+)\//.exec(l.getAttribute('href'));
        var d = /(\d{4})年(\d{1,2})月(\d{1,2})日/.exec(tx(a));
        if (!m || !d || tx(a).indexOf('後楽園ホール') < 0) return;
        out.push({ id: m[1], date: d[1] + '-' + ('0' + d[2]).slice(-2) + '-' + ('0' + d[3]).slice(-2) });
      });
      out.sort(function (a, b) { return a.date < b.date ? 1 : a.date > b.date ? -1 : 0 });
      return out;
    },
    /* /schedule/<番号>/ → 試合写真のファイル名(ページに出ている順) */
    parsePhotos: function (doc) {
      var out = [];
      [].forEach.call(doc.querySelectorAll('.report-gallery img'), function (i) {
        var m = /\/uploads\/schedule\/([\w.-]+\.(?:jpe?g|png|webp))$/i.exec(i.getAttribute('src') || i.getAttribute('data-src') || '');
        if (m && out.indexOf(m[1]) < 0) out.push(m[1]);
      });
      return out;
    },
    /* トップページ → 動画一覧の YouTube の番号 */
    parseMovies: function (doc) {
      var out = [];
      [].forEach.call(doc.querySelectorAll('a[href*="youtube.com/watch"],a[href*="youtu.be/"]'), function (a) {
        var m = /(?:v=|youtu\.be\/)([\w-]{11})/.exec(a.getAttribute('href'));
        if (m && out.indexOf(m[1]) < 0) out.push(m[1]);
      });
      return out;
    },
    /* その大会の全試合ダイジェストか(題名で見分ける。例「【全試合ダイジェスト】…11.28後楽園まとめ！」) */
    isDigest: function (title, date) {
      var p = date.split('-');
      return /ダイジェスト/.test(title) && new RegExp('(^|[^0-9])' + (+p[1]) + '[.．・/]' + (+p[2]) + '\\s*後楽園').test(title);
    },
    /* 載せる写真を選ぶ。cfg.pick[大会の番号] があればその並びと説明、無ければ後ろから cfg.n 枚(cfg.skip の文字が入るものは外す) */
    pick: function (files, id, cfg) {
      var pk = (cfg.pick || {})[id], out = [];
      if (pk) {
        pk.forEach(function (p) { files.forEach(function (f) { if (f.indexOf('_pos_' + p.f + '_') >= 0) out.push({ f: f, alt: p.alt || cfg.alt }) }) });
        if (out.length >= 3) return out;
        out = [];
      }
      files.forEach(function (f) {
        if ((cfg.skip || []).some(function (s) { return f.indexOf(s) >= 0 })) return;
        out.push({ f: f, alt: cfg.alt });
      });
      return out.slice(-cfg.n);
    },
    cap: function (date, cfg) { var p = date.split('-'); return cfg.cap.replace('{y}', +p[0]).replace('{m}', +p[1]).replace('{d}', +p[2]) },
    thumb: function (f) { return 'https://img.noah.co.jp/lib/image/data/schedule/960x640/' + f }
  };
  window.KRLIB = L;

  /* ---- ここから下は、公開後のページを動かす部分 ---- */
  var C = window.KR_CFG;
  if (!C || !document.querySelector) return;
  var sec = document.querySelector('#korakuen');
  if (!sec) return;
  /* noah.co.jp の上だけ(確認用サイトでは、作った時点の内容を見せる) */
  if (!/(^|\.)noah\.co\.jp$|^localhost$/.test(location.hostname) || !window.fetch || !window.DOMParser) return;

  function show(r) {
    if (!r || !r.v || !r.ph || r.ph.length < 3 || !(r.date > C.snap.date)) return;
    var a = sec.querySelector('a.yt[data-yt]'), cp = sec.querySelector('.vd figcaption span'), ims = sec.querySelectorAll('.phs img');
    if (a && a.getAttribute('data-yt') !== r.v) {
      var im = a.querySelector('img');
      a.href = 'https://youtu.be/' + r.v; a.setAttribute('data-yt', r.v);
      if (im) {
        /* 大きいサムネが無い動画は、小さい方に替える */
        im.onload = function () { if (im.naturalWidth && im.naturalWidth <= 120 && !/hqdefault/.test(im.src)) im.src = 'https://i.ytimg.com/vi/' + r.v + '/hqdefault.jpg' };
        im.src = 'https://i.ytimg.com/vi/' + r.v + '/maxresdefault.jpg';
      }
    }
    if (cp && a) cp.textContent = L.cap(r.date, C);
    [].forEach.call(ims, function (im, i) {
      var p = r.ph[i];
      if (!p) { im.style.display = 'none'; return }
      var u = L.thumb(p.f);
      if (im.getAttribute('src') !== u) { im.loading = 'eager'; im.src = u; im.alt = p.alt }
    });
  }
  function get(u) { return fetch(u, { credentials: 'omit' }).then(function (r) { if (!r.ok) throw 0; return r.text() }).then(function (h) { return new DOMParser().parseFromString(h, 'text/html') }) }
  function title(v) {
    return fetch('https://www.youtube.com/oembed?format=json&url=' + encodeURIComponent('https://www.youtube.com/watch?v=' + v), { credentials: 'omit' })
      .then(function (r) { if (!r.ok) throw 0; return r.json() }).then(function (j) { return j.title || '' }).catch(function () { return '' });
  }
  /* 作った時点より新しい後楽園ホール大会のうち、試合写真と全試合ダイジェストの両方がそろっているものを探す(新しい順に2大会まで) */
  function find(evs, movies) {
    var i = 0, ts = null;
    function next() {
      var e = evs[i++];
      if (!e) return null;
      return get('/schedule/' + e.id + '/').then(function (d) {
        var ph = L.pick(L.parsePhotos(d), e.id, C);
        if (ph.length < 3) return next();
        return (ts ? Promise.resolve(ts) : movies().then(function (x) { return ts = x })).then(function (ts) {
          for (var k = 0; k < ts.length; k++) if (L.isDigest(ts[k].t, e.date)) return { id: e.id, date: e.date, v: ts[k].v, ph: ph };
          return next();
        });
      });
    }
    return next();
  }
  function movies() {
    return get('/').then(function (d) {
      var vs = L.parseMovies(d).slice(0, 10);
      return Promise.all(vs.map(title)).then(function (t) { return vs.map(function (v, k) { return { v: v, t: t[k] } }) });
    });
  }

  /* 同じ人が何度も開いても公式サイトを読みすぎないよう、20分は読んだ内容を使い回す。
     一度見つけた新しい大会は覚えておき、あとで動画がトップページの一覧から外れても、その人には出し続ける */
  var K = 'noah_lp_kr1', mem = null, now = +new Date();
  try { mem = JSON.parse(localStorage.getItem(K)) } catch (e) { }
  if (mem && mem.r && !(mem.r.date > C.snap.date)) mem.r = null;
  if (mem && mem.r) show(mem.r);
  if (mem && now - mem.t < 12e5) return;
  get('/result/').then(function (d) {
    var evs = L.parseResult(d).filter(function (e) { return e.date > C.snap.date && !(mem && mem.r && e.date <= mem.r.date) }).slice(0, 2);
    return evs.length ? find(evs, movies) : null;
  }).then(function (r) {
    if (r) show(r);
    try { localStorage.setItem(K, JSON.stringify({ t: now, r: r || (mem && mem.r) || null })) } catch (e) { }
  }).catch(function () { });
})();
