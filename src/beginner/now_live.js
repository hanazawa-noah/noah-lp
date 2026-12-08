/* 「NOAHの今」を公式サイトに合わせる仕組み。build.py がこのままページに埋め込む。
   NOWLIB = 公式サイトのページ(選手紹介 /profile/・大会 /schedule/<番号>/)から、王者・ユニット・対戦カードを読み取る部品。
            prep_now.py も同じ部品で読むので、作った時点の内容と、公開後に読み直した内容は同じ形になる。
   後半  = ページを開いたとき、noah.co.jp の上なら公式サイトを読み直して表示を入れ替える。
            読めない・公式ページの作りが変わった、というときは作った時点の内容のままにする(壊さない)。 */
var NOWLIB = window.NOWLIB = (function () {
  function tx(e) { return e ? e.textContent.replace(/ /g, ' ').replace(/\s+/g, ' ').trim() : '' }
  function pid(a) { var m = a && (a.getAttribute('href') || '').match(/\/profile\/(\d+)/); return m ? +m[1] : 0 }
  function src(e) { var i = e && e.querySelector('img'); return i ? i.getAttribute('src') || '' : '' }

  /* 選手紹介ページ → 王者(belts)と、区分ごとの選手(groups) */
  function parseProfile(d) {
    var belts = [], groups = [], cur = null;
    d.querySelectorAll('dl.c-champ-item').forEach(function (dl) {
      var m = tx(dl.querySelector('.c-champ-term-ja')).match(/^(第\d+代)?(.+?)王者$/), who = [];
      if (!m) return;
      dl.querySelectorAll('a.c-champ-link').forEach(function (a) {
        if (pid(a)) who.push({ id: pid(a), name: a.getAttribute('aria-label') || tx(a.querySelector('.c-champ-name-ja')), photo: src(a) });
      });
      if (who.length) belts.push({ name: m[2], gen: m[1] || '', who: who });
    });
    d.querySelectorAll('section.wrestler .wrestler-item').forEach(function (el) {
      if (el.classList.contains('-team')) { groups.push(cur = { name: tx(el.querySelector('.wrestler-name')), members: [] }); return }
      if (cur && pid(el)) cur.members.push({ id: pid(el), name: tx(el.querySelector('.wrestler-name')), photo: src(el) });
    });
    return { belts: belts, groups: groups };
  }

  /* 大会ページ → 対戦カード。view は公式ページの「詳細を見る」に書かれている文 */
  function parseCards(d) {
    var out = [];
    d.querySelectorAll('section.match-card .c-match-wrap').forEach(function (w) {
      var sides = [], view = [], v = w.querySelector('.accordion-single-content');
      w.querySelectorAll('.c-match-item').forEach(function (it) {
        var s = [];
        it.querySelectorAll('.c-match-person').forEach(function (p) {
          var n = tx(p.querySelector('.c-match-person-name'));
          if (n) s.push({ id: pid(p.querySelector('a')), name: n, photo: src(p) });
        });
        if (s.length) sides.push(s);
      });
      if (v) { var ps = v.querySelectorAll('p'); (ps.length ? [].slice.call(ps) : [v]).forEach(function (p) { var t = tx(p); if (t) view.push(t) }) }
      if (sides.length > 1) out.push({ name: tx(w.querySelector('.c-match-name')), sides: sides, view: view });
    });
    return out;
  }

  /* 載せるユニットだけにして並べ、王者の印を付ける。C は data.json の now(skip・units・last・color・tags) */
  function shape(p, C) {
    var by = {}, units = [], extra = [], tagOf = {}, unitOf = {}, li = -1, O = C.out || {}, outs = [];
    /* 載せない選手(skip_ids)を先に外す。公式の選手紹介には出ているが、LPには載せないと依頼者が決めた選手 */
    var hide = C.skip_ids || [], G = p.groups.map(function (g) { return { name: g.name, members: g.members.filter(function (m) { return hide.indexOf(m.id) < 0 }) } });
    /* 手で区分を移す選手(move)。公式の選手紹介の区分がまだ古いときに使う(依頼者の指示)。
       その選手が from の区分にいるときだけ to の区分へ移す。公式が直ったら(from にいなくなったら)何もしない */
    (C.move || []).forEach(function (x) {
      var a = null, b = null, m = null;
      G.forEach(function (g) { if (g.name === x.from) a = g; if (g.name === x.to) b = g });
      if (!a || !b) return;
      a.members = a.members.filter(function (y) { if (y.id === x.id) { m = y; return false } return true });
      if (m) b.members.push(m);
    });
    p = { belts: p.belts, groups: G };
    p.groups.forEach(function (g) {
      if (g.name === O.name) outs = g.members;
      else if (C.skip.indexOf(g.name) < 0 && g.members.length) by[g.name] = g;
    });
    /* 設定に ids があるもの(情熱MAX など)は、公式では last の区分(NOAH)に入っているタッグチーム。
       その選手が2人以上 last の区分にいるときだけ、別の枠に分ける(他のユニットへ移った・1人になった、というときは分けない)。
       off が付いているものは、枠を分けない(依頼者に見せて決まるまで出さない枠) */
    var team = {}, src = by[C.last] ? by[C.last].members : [];
    C.units.forEach(function (u) {
      if (!u.ids || u.off) return;
      var ms = src.filter(function (m) { return u.ids.indexOf(m.id) >= 0 });
      if (ms.length > 1) { team[u.name] = ms; by[u.name] = { members: ms } }
    });
    if (by[C.last]) by[C.last] = { members: src.filter(function (m) { for (var k in team) if (team[k].indexOf(m) >= 0) return false; return true }) };
    C.units.forEach(function (u) { if (by[u.name]) { units.push({ name: u.name, yomi: u.yomi || '', color: u.color, x: u.x || '', members: by[u.name].members.slice() }); delete by[u.name] } });
    p.groups.forEach(function (g) { if (by[g.name]) extra.push({ name: g.name, yomi: '', color: C.color, x: '', members: g.members.slice() }) });  // 設定にない新しいユニット
    units.forEach(function (u, i) { if (u.name === C.last) li = i });
    units = li < 0 ? units.concat(extra) : units.slice(0, li).concat(extra, units.slice(li));
    /* 手で欠場中にした選手(out.ids)。公式の選手紹介ではまだ「欠場中」の区分に入っていない選手を、今いる枠の最後へ回して印を付ける */
    units.forEach(function (u) {
      var a = [], z = [];
      u.members.forEach(function (m) { if ((O.ids || []).indexOf(m.id) >= 0) z.push({ id: m.id, name: m.name, photo: m.photo, out: true }); else a.push(m) });
      u.members = a.concat(z);
    });
    /* 欠場中の選手は、設定(out.units)か、欠場する前にいたユニット(seen)の枠の最後に入れる。どちらも無ければ last の枠 */
    outs.forEach(function (m) {
      var want = (O.units || {})[m.id] || (C.seen || {})[m.id] || C.last, to = null, fb = null;
      units.forEach(function (u) { if (u.name === want) to = u; if (u.name === C.last) fb = u });
      to = to || fb; if (!to) return;
      to.members.push({ id: m.id, name: m.name, photo: m.photo, out: true });
    });
    /* 並び順(依頼者の指定): リーダー(設定の lead)が先頭 → ほかの選手はあいうえお順 → 欠場中の選手(あいうえお順)が最後。
       読みは C.kana(prep_now.py が公式の各選手ページから取る)。読みが分からない選手は、欠場中でない選手の最後に置く */
    var K = C.kana || {};
    function kn(m) { return (K[m.id] || '').split(' ').join('').split('　').join('').split('・').join('') }  /* 空白と「・」は無いものとして比べる */
    function byKana(a, b) { var x = kn(a), y = kn(b); return x && y ? x.localeCompare(y, 'ja') : x ? -1 : y ? 1 : 0 }
    units.forEach(function (u) {
      var L = 0, head = [], rest = [], z = [];
      C.units.forEach(function (c) { if (c.name === u.name && c.lead) L = c.lead });
      u.members.forEach(function (m) { (m.out ? z : m.id === L ? head : rest).push(m) });
      u.members = head.concat(rest.sort(byKana), z.sort(byKana));
    });
    units.forEach(function (u) {
      u.wide = u.members.length > 5 || u.name === C.last;
      u.members.forEach(function (m) { unitOf[m.id] = { name: u.name, color: u.color } });
    });
    var belts = p.belts.map(function (b) {
      var t = C.tags[b.name] || b.name.replace(/^GHC/, '') + '王者';
      return { name: b.name, gen: b.gen, tag: t, who: b.who.map(function (w) { tagOf[w.id] = t; return { id: w.id, name: w.name, photo: w.photo, unit: unitOf[w.id] || null } }) };
    });
    units.forEach(function (u) {
      var S = null; C.units.forEach(function (c) { if (c.name === u.name && c.sub) S = c.sub });  /* 枠の中の小さなチーム(J2KX など)の印 */
      u.members = u.members.map(function (m) { return { id: m.id, name: m.name, photo: m.photo, tag: tagOf[m.id] || '', out: !!m.out, sub: S && S.ids.indexOf(m.id) >= 0 ? S.label : '' } });
    });
    return { belts: belts, units: units };
  }
  return { parseProfile: parseProfile, parseCards: parseCards, shape: shape };
})();

(function () {
  var C = window.NOW_CFG; if (!C) return;
  var PR = 'https://www.noah.co.jp/profile/', cur = C.snap.now, ev = null, list = null;
  function $(s) { return document.querySelector(s) }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c] }) }
  function ymd(n) { return n.getFullYear() + '-' + ('0' + (n.getMonth() + 1)).slice(-2) + '-' + ('0' + n.getDate()).slice(-2) }
  /* 手元に同じ写真があればそれを、なければ公式サイトの画像を使う */
  function pic(kind, id, photo, alt) {
    var f = (photo || '').split('/').pop(), loc = f && C[kind][id] === f;
    return '<img src="' + (loc ? 'img/' + kind + '_' + id + '.webp' : esc(photo)) + '" alt="' + esc(alt) + '" loading="lazy">';
  }
  function nm(m) { var b = C.nb[m.id]; return b ? b.split('|').map(function (x) { return '<i>' + esc(x) + '</i>' }).join('') : esc(m.name) }
  function mb(m, uc) {
    var a = m.id ? ['<a href="' + PR + m.id + '/" target="_blank" rel="noopener">', '</a>'] : ['<span>', '</span>'];
    return '<li class="mb"' + (uc ? ' style="--uc:' + uc + '"' : '') + '>' + a[0] + '<span class="mb__ph">' + (m.photo ? pic('pf', m.id, m.photo, m.name) : '<i class="mb__no"></i>') + (m.sub ? '<em class="mb__sub">' + esc(m.sub) + '</em>' : '') + (m.out ? '<em class="mb__out">' + esc(C.out.label) + '</em>' : m.tag ? '<em class="mb__tag">' + esc(m.tag) + '</em>' : '') + '</span><b>' + nm(m) + '</b>' + a[1] + '</li>';
  }
  function champs(s) {
    return s.belts.map(function (b) {
      return '<li class="cb' + (b.who.length > 1 ? ' cb--tag' : '') + '"><p class="cb__b"><b>' + esc(b.name) + '</b><span>' + esc(b.gen) + '王者</span></p><div class="cb__ws">' + b.who.map(function (w) {
        return '<a class="cb__w" href="' + PR + w.id + '/" target="_blank" rel="noopener">' + pic('ch', w.id, w.photo, w.name) + '<b>' + esc(w.name) + '</b>' + (w.unit ? '<span class="cb__u"><i style="background:' + w.unit.color + '"></i>' + esc(w.unit.name) + '</span>' : '') + '</a>';
      }).join('') + '</div></li>';
    }).join('');
  }
  function units(s) {
    return s.units.map(function (u) {
      return '<section class="un' + (u.wide ? ' un--wide' : '') + '" style="--uc:' + u.color + ';--n:' + u.members.length + '"><h4 class="un__n' + (u.yomi ? ' un__n--y' : '') + '">' + (u.yomi ? '<b>' + esc(u.name) + '</b>' : esc(u.name)) + (u.yomi ? '<small>' + esc(u.yomi) + '</small>' : '') + '</h4>' + (u.x ? '<p class="un__x">' + esc(u.x) + '</p>' : '') + '<ul class="mbs">' + u.members.map(function (m) { return mb(m) }).join('') + '</ul></section>';
    }).join('');
  }

  /* 対戦カード。ユニットの色と王者の印は、上の「ユニットと選手」と同じものを使う */
  function cards() {
    var a = $('#mc'); if (!a) return;
    if (!ev || !list || !list.length) { a.hidden = true; return }
    var unitOf = {}, tagOf = {}, subOf = {};
    cur.units.forEach(function (u) { u.members.forEach(function (m) { unitOf[m.id] = u; if (m.tag) tagOf[m.id] = m.tag; if (m.sub) subOf[m.id] = m.sub }) });
    cur.belts.forEach(function (b) { b.who.forEach(function (w) { tagOf[w.id] = b.tag }) });
    function names(s) { return s.map(function (m) { return m.name }).join('と') }
    function side(s, any) {
      var u = unitOf[s[0].id], n = s.length;
      s.forEach(function (m) { if (unitOf[m.id] !== u) u = null });
      return '<div class="mc__s" style="--c:' + (n <= 5 ? n : n <= 6 ? 3 : n <= 8 ? 4 : 5) + ';--cs:' + (n <= 4 ? n : n <= 6 ? 3 : 4) + '">'
        + (u ? '<p class="mc__un" style="--uc:' + u.color + '">' + esc(u.name) + '</p>' : any ? '<p class="mc__un mc__un--no">&nbsp;</p>' : '')
        + '<ul class="mc__ps">' + s.map(function (m) { var x = unitOf[m.id]; return mb({ id: m.id, name: m.name, photo: m.photo, tag: tagOf[m.id] || '', sub: subOf[m.id] || '' }, x && x.color) }).join('') + '</ul></div>';
    }
    $('.mc__ev').innerHTML = '<b>' + esc(ev.md) + '</b><i>' + esc(ev.dow) + '</i><span>' + esc(ev.title) + '</span><small>開場 ' + esc(ev.open) + '／試合開始 ' + esc(ev.start) + '</small>';
    $('.mc__btn').href = ev.url;
    $('.mcs').innerHTML = list.map(function (c) {
      var any = c.sides.some(function (s) { var u = unitOf[s[0].id]; return u && s.every(function (m) { return unitOf[m.id] === u }) });
      var title = c.name.indexOf('選手権') >= 0, pt = '', belt = null;
      /* タイトルマッチは「王者の○○に、△△が挑戦する！」を自動で付ける(王者がどちらか分かるときだけ) */
      cur.belts.forEach(function (b) { if (c.name.indexOf(b.name + '選手権') >= 0) belt = b });
      if (belt && c.sides.length === 2) {
        var k = -1; c.sides.forEach(function (s, i) { if (belt.who.every(function (w) { return s.some(function (m) { return m.id === w.id }) })) k = i });
        if (k >= 0) pt = belt.name + '王者の' + names(c.sides[k]) + 'に、' + names(c.sides[1 - k]) + 'が挑戦する！';
      }
      /* 注目ポイント(data.json の now.points)。大会・試合名・出る選手が合うものを、上から順に探す */
      var pv = '', all = {}, noView = false;
      c.sides.forEach(function (s) { s.forEach(function (m) { all[m.id] = 1 }) });
      (C.points || []).some(function (p) {
        if ((p.ev && p.ev !== ev.id) || (p.name && c.name.indexOf(p.name) < 0) || (p.ids && !p.ids.every(function (i) { return all[i] }))) return false;
        pv = '<div class="mc__pv"><p class="mc__pvh"><em>' + esc(C.points_label) + '</em><b>' + esc(p.h) + '</b></p>' + p.x.map(function (t) { return '<p>' + esc(t) + '</p>' }).join('') + '</div>';
        noView = !!p.no_view;
        return true;
      });
      /* 公式の大会ページにある説明文。注目ポイントと中身が重なるとき(no_view)は出さない */
      var of = '';
      if (c.view.length && !noView) of ='<div class="mc__of"><p>' + esc(c.view[0]) + '</p>' + (c.view.length > 1 ? '<details><summary>続きを読む</summary>' + c.view.slice(1).map(function (t) { return '<p>' + esc(t) + '</p>' }).join('') + '</details>' : '') + '</div>';
      return '<li class="mc"><h4 class="mc__n">' + (title ? '<em>タイトルマッチ</em>' : '') + esc(c.name) + '</h4><div class="mc__b">'
        + c.sides.map(function (s) { return side(s, any) }).join('<span class="mc__vs">VS</span>') + '</div>' + (pt ? '<p class="mc__pt">' + esc(pt) + '</p>' : '') + pv + of + '</li>';
    }).join('');
    a.hidden = false;
  }

  var now = new Date(), t = ymd(now);
  C.events.forEach(function (e) { if (!ev && e.date >= t) ev = e });
  list = ev && C.snap.cards[ev.id];
  cards();

  /* ここから先は noah.co.jp の上だけ(確認用サイトでは、作った時点の内容を見せる) */
  if (!/(^|\.)noah\.co\.jp$|^localhost$/.test(location.hostname) || !window.fetch || !window.DOMParser) return;
  function ok(s) { var n = 0; s.units.forEach(function (u) { n += u.members.length }); return s.belts.length >= 3 && s.units.length >= 2 && n >= 15 }
  function apply(s, l) {
    if (s && ok(s)) {
      if (JSON.stringify(s) !== JSON.stringify(cur)) { cur = s; $('.cbs').innerHTML = champs(s); $('.uns').innerHTML = units(s) }
      [].forEach.call(document.querySelectorAll('.nw__asof'), function (e) { e.textContent = now.getFullYear() + '年' + (now.getMonth() + 1) + '月' + now.getDate() + '日' });
    }
    if (l && l.length) list = l;
    cards();
  }
  function get(u) { return fetch(u, { credentials: 'omit' }).then(function (r) { if (!r.ok) throw 0; return r.text() }).then(function (h) { return new DOMParser().parseFromString(h, 'text/html') }) }
  /* 同じ人が何度も開いても公式サイトを読みすぎないよう、20分は読んだ内容を使い回す */
  var K = 'noah_lp_now2', mem = null;
  try { mem = JSON.parse(localStorage.getItem(K)) } catch (e) { }
  if (mem && now - mem.t < 12e5 && mem.ev === (ev ? ev.id : 0)) { apply(mem.s, mem.l); return }
  var S = null, L = null;
  get('/profile/').then(function (d) { S = NOWLIB.shape(NOWLIB.parseProfile(d), C) }).catch(function () { })
    .then(function () { return ev ? get('/schedule/' + ev.id + '/').then(function (d) { L = NOWLIB.parseCards(d) }) : 0 }).catch(function () { })
    .then(function () {
      apply(S, L);
      if (S && ok(S)) try { localStorage.setItem(K, JSON.stringify({ t: +now, ev: ev ? ev.id : 0, s: S, l: L })) } catch (e) { }
    });
})();
