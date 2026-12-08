
// 접힌명조 견본집 배치와 광학 보정
// 1) 큰 글자: 폭과 높이를 글자 상자가 아닌 잉크 기준으로 맞추고, 왼쪽 잉크 끝을 칸 안쪽 선에 붙인다
// 2) 라벨, 첫 줄, 숫자의 잉크 윗선을 칸 안쪽 윗선에 맞춘다
// 3) 줄 첫머리 여는 문장부호를 내어 건다
// 4) 줄 눈금 숫자를 본문 기준선에 맞춘다
window.layout = () => {
  const PT = 96 / 72, MM = 96 / 25.4, rep = {fits: {}, problems: [], stats: {}, hung: 0};
  const fmt = s => (Math.round(s * 2) / 2).toFixed(1).replace(/\.0$/, '');
  const num = v => parseFloat(v) || 0;
  const cv = document.createElement('canvas').getContext('2d');

  function setCtx(cs) {
    const size = parseFloat(cs.fontSize);
    cv.font = `${cs.fontStyle} ${cs.fontWeight} 100px ${cs.fontFamily}`;
    const ls = parseFloat(cs.letterSpacing);
    cv.letterSpacing = (isNaN(ls) ? 0 : ls * 100 / size) + 'px';
    cv.fontKerning = 'normal'; cv.textAlign = 'left'; cv.textBaseline = 'alphabetic';
    return size / 100;
  }
  function inner(c) { const r = c.getBoundingClientRect(), cs = getComputedStyle(c);
    return {l: r.left + num(cs.paddingLeft) + num(cs.borderLeftWidth), r: r.right - num(cs.paddingRight) - num(cs.borderRightWidth),
            t: r.top + num(cs.paddingTop) + num(cs.borderTopWidth), b: r.bottom - num(cs.paddingBottom) - num(cs.borderBottomWidth)}; }
  // 세로 잉크: 요소 위끝에서 첫 줄 잉크 윗선(top), 마지막 줄 잉크 아랫선(bottom)까지 px
  function ink(el, firstOnly) {
    const cs = getComputedStyle(el), s = setCtx(cs), size = parseFloat(cs.fontSize), L = parseFloat(cs.lineHeight) / size;
    let lines = el.innerText.split('\n').filter(t => t.trim().length);
    if (!lines.length) lines = ['가'];
    if (firstOnly) lines = [lines[0].slice(0, 24)];
    const ms = lines.map(t => cv.measureText(t));
    const A = ms[0].fontBoundingBoxAscent / 100, D = ms[0].fontBoundingBoxDescent / 100, y0 = (L - (A + D)) / 2 + A;
    return {top: (y0 - ms[0].actualBoundingBoxAscent / 100) * size,
            bottom: (y0 + (lines.length - 1) * L + ms[ms.length - 1].actualBoundingBoxDescent / 100) * size,
            box: lines.length * L * size};
  }
  // 가로 잉크: 줄마다 왼쪽, 오른쪽 잉크 끝 (글자 원점 기준 px)
  function hInk(el) {
    const kids = ('lines' in el.dataset) ? [...el.children] : [el];
    const L = kids.map(k => { const s = setCtx(getComputedStyle(k)); const m = cv.measureText(k.innerText.replace(/\n/g, ' '));
      return {k, l: -m.actualBoundingBoxLeft * s, r: m.actualBoundingBoxRight * s}; });
    return {L, width: Math.max(...L.map(o => o.r - o.l)), left: Math.min(...L.map(o => o.l))};
  }
  function applyH(el) {
    if ('box' in el.dataset) return;
    const h = hInk(el);
    if ('lines' in el.dataset) h.L.forEach(o => { o.k.style.marginLeft = (-o.l) + 'px'; });
    else if (getComputedStyle(el).position === 'absolute') el.style.left = (-h.left) + 'px';
    else el.style.marginLeft = (-h.left) + 'px';
  }
  function ok(el, mode) {
    const b = inner(el.parentElement), w = ('box' in el.dataset) ? el.getBoundingClientRect().width : hInk(el).width;
    if (w > (b.r - b.l) + 0.3) return false;
    if (mode === 'wh') { const k = ink(el); if (k.bottom - k.top > (b.b - b.t) + 0.3) return false; }
    return true;
  }
  function fitOne(el, mode) { let lo = +(el.dataset.min || 4), hi = +(el.dataset.max || 400);
    for (let i = 0; i < 26; i++) { const m = (lo + hi) / 2; el.style.fontSize = m + 'pt'; if (ok(el, mode)) lo = m; else hi = m; }
    return Math.floor(lo * 2) / 2; }
  function runFits(mode) { const groups = {};
    document.querySelectorAll(`[data-fit="${mode}"]`).forEach(el => (groups[el.dataset.group] ||= []).push(el));
    for (const [g, els] of Object.entries(groups)) {
      const s = Math.min(...els.map(el => fitOne(el, mode)));
      els.forEach(el => { el.style.fontSize = s + 'pt'; applyH(el); if (mode === 'wh') el.style.top = (-ink(el).top) + 'px'; });
      document.querySelectorAll(`[data-size="${g}"]`).forEach(l => { l.textContent = l.dataset.tpl.replace('{}', fmt(s)); });
      rep.fits[g] = s; } }

  // 줄 첫머리 여는 문장부호 내어 걸기
  const OPEN = '‘“([「『〈《';
  function chars(p) { const out = []; const tw = document.createTreeWalker(p, NodeFilter.SHOW_TEXT); let n;
    while ((n = tw.nextNode())) for (let i = 0; i < n.length; i++) {
      if (/\s/.test(n.data[i])) continue;
      const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1);
      const rc = r.getClientRects()[0]; if (!rc || rc.width === 0) continue;
      out.push({n, i, top: rc.top}); }
    return out; }
  function hang(p) {
    const indent = parseFloat(getComputedStyle(p).textIndent) > 0;
    for (let iter = 0; iter < 12; iter++) {
      let C = chars(p), changed = false;
      // 줄 첫머리에서 밀려난 것은 되돌린다
      for (let j = 0; j < C.length; j++) { const sp = C[j].n.parentElement;
        if (!sp.classList.contains('hang')) continue;
        if (j > 0 && Math.abs(C[j - 1].top - C[j].top) < 3) { sp.style.marginLeft = ''; sp.classList.remove('hang'); delete sp.dataset.note; changed = true; } }
      if (changed) continue;
      for (let j = 0; j < C.length; j++) {
        const start = j === 0 || C[j].top > C[j - 1].top + 3;
        if (!start || (j === 0 && indent)) continue;
        const ch = C[j].n.data[C[j].i];
        if (!OPEN.includes(ch) || C[j].n.parentElement.classList.contains('hang')) continue;
        const node = C[j].n, after = node.splitText(C[j].i); after.splitText(1);
        const sp = document.createElement('span'); after.parentNode.insertBefore(sp, after); sp.appendChild(after);
        const s = setCtx(getComputedStyle(sp));
        sp.classList.add('hang'); sp.style.marginLeft = (-cv.measureText(ch).width * s) + 'px'; sp.dataset.note = '‘“'.includes(ch) ? '내어 건 따옴표' : '내어 건 괄호';
        changed = true; break; }
      if (!changed) break;
    }
    // 마지막 확인: 줄 첫머리가 아닌데 걸려 있는 것은 풀어 둔다
    const C = chars(p);
    for (let j = 1; j < C.length; j++) { const sp = C[j].n.parentElement;
      if (sp.classList.contains('hang') && Math.abs(C[j - 1].top - C[j].top) < 3) { sp.style.marginLeft = ''; sp.classList.remove('hang'); delete sp.dataset.note; } }
    rep.hung += p.querySelectorAll('.hang').length;
  }


  // 줄 끝 고르기: 어절 단위는 지키고 줄 수도 그대로 두되, 문단 끝 줄을 뺀 줄들의 오른쪽 빈칸 제곱합이 가장 작게 줄을 나눈다
  const OPENS = '‘“([「『〈《';
  function flatChars(p) { const out = []; const tw = document.createTreeWalker(p, NodeFilter.SHOW_TEXT); let n;
    while ((n = tw.nextNode())) for (let i = 0; i < n.length; i++) out.push({n, i, ch: n.data[i]}); return out; }
  function rr(a, b) { const r = document.createRange(); r.setStart(a.n, a.i); r.setEnd(b.n, b.i + 1); return r.getBoundingClientRect(); }
  function gaps(p) { // 줄마다 오른쪽 빈칸(px), 마지막 줄 제외
    const cs = getComputedStyle(p), right = p.getBoundingClientRect().right - num(cs.paddingRight);
    const C = flatChars(p).filter(c => c.ch.trim()); const lines = [];
    C.forEach(c => { const r = rr(c, c); if (!r.width) return; const L = lines[lines.length - 1];
      if (!L || r.top > L.top + 3) lines.push({top: r.top, right: r.right}); else L.right = Math.max(L.right, r.right); });
    return lines.slice(0, -1).map(L => right - L.right); }
  function rag(p, key) {
    const cs = getComputedStyle(p), size = parseFloat(cs.fontSize), W = p.getBoundingClientRect().width - num(cs.paddingLeft) - num(cs.paddingRight);
    const indent = parseFloat(cs.textIndent) || 0, before = gaps(p);
    const C = flatChars(p), words = []; let cur = null;
    C.forEach((c, k) => { if (c.ch === ' ' || c.ch === '\n') { if (cur) { words.push(cur); cur = null; } } else if (!cur) cur = {a: k, b: k}; else cur.b = k; });
    if (cur) words.push(cur);
    const n = words.length; if (n < 4) return;
    const ww = words.map(w => rr(C[w.a], C[w.b]).width);
    const sp = [];
    for (let j = 0; j + 1 < n; j++) { const r1 = rr(C[words[j].b], C[words[j].b]), r2 = rr(C[words[j + 1].a], C[words[j + 1].a]);
      if (Math.abs(r1.top - r2.top) < 2) sp.push(r2.left - r1.right); }
    sp.sort((x, y) => x - y); const S = sp.length ? sp[sp.length >> 1] : 0.25 * size;
    const s = setCtx(cs), hangW = words.map(w => OPENS.includes(C[w.a].ch) ? cv.measureText(C[w.a].ch).width * s : 0);
    const pre = [0]; ww.forEach(v => pre.push(pre[pre.length - 1] + v));
    const lineW = (i, j) => pre[j + 1] - pre[i] + (j - i) * S;
    const avail = i => W - (i === 0 ? indent : 0) + hangW[i] + 0.5;
    const lines = before.length + 1;                                   // 브라우저가 짠 줄 수 그대로
    const INF = 1e18, f = Array.from({length: n + 1}, () => new Float64Array(lines + 1).fill(INF)), nx = Array.from({length: n + 1}, () => new Int32Array(lines + 1).fill(-1));
    f[n][0] = 0;
    for (let i = n - 1; i >= 0; i--) for (let m = 1; m <= lines; m++) for (let j = i; j < n; j++) {
      const w = lineW(i, j); if (w > avail(i)) break;
      const last = j === n - 1;
      if (last && m !== 1) continue; if (!last && m === 1) continue;
      if (last && n >= 4 && j - i < 1) continue;                      // 문단 끝에 어절 하나만 남기지 않는다
      const g = (avail(i) - w) / size, cost = (last ? 0 : g ** 4) + f[j + 1][m - 1];   // 큰 빈칸일수록 훨씬 무겁게
      if (cost < f[i][m]) { f[i][m] = cost; nx[i][m] = j; } }
    if (f[0][lines] >= INF) return;
    const breaks = []; for (let i = 0, m = lines; i < n && m > 1; m--) { const j = nx[i][m]; breaks.push(j); i = j + 1; }
    const brs = [];
    for (const j of breaks.slice().reverse()) { const k = words[j].b + 1; if (!C[k]) continue;
      const rest = C[k].n.splitText(C[k].i + 1); const br = document.createElement('br'); rest.parentNode.insertBefore(br, rest); brs.push(br); }
    const after = gaps(p);
    const worse = Math.max(0, ...after) > Math.max(0, ...before) + 0.05 * size;
    if (after.length + 1 !== lines || worse) { brs.forEach(b => b.remove()); p.normalize();
      if (!worse) rep.problems.push(`rag fallback ${key}`); return; }
    rep.stats.rag = rep.stats.rag || {};
    rep.stats.rag[key] = {lines, beforeMaxEm: +(Math.max(0, ...before) / size).toFixed(2), afterMaxEm: +(Math.max(0, ...after) / size).toFixed(2)};
  }
  // 순서: 폭 맞춤 → 위아래 다듬기 → 내어 걸기 → 남은 칸 채우기
  runFits('w');
  document.querySelectorAll('[data-trim]').forEach(el => { const k = ink(el), gap = num(el.dataset.trim) * MM;
    el.style.marginTop = (gap - k.top) + 'px'; el.style.marginBottom = (-(k.box - k.bottom)) + 'px'; });
  document.querySelectorAll('[data-ink]').forEach(applyH);
  document.querySelectorAll('[data-tt]').forEach(el => { const k = ink(el, true); el.style.marginTop = (num(el.dataset.tt) * MM - k.top) + 'px'; });
  document.querySelectorAll('[data-rag]').forEach((p, i) => rag(p, (p.closest('.page') ? [...document.querySelectorAll('.page')].indexOf(p.closest('.page')) + 1 : 0) + '-' + i));
  document.querySelectorAll('[data-hang]').forEach(hang);
  runFits('wh');

  // 크기별 본문: 줄 끝에서 낱말이 잘리지 않게
  document.querySelectorAll('.wf').forEach(line => { const t = line.querySelector('.t');
    let words = t.textContent.split(' ');
    while (words.length > 1 && line.scrollWidth > line.clientWidth + 0.5) { words.pop(); t.textContent = words.join(' '); } });

  // 폭 910 격자: 칸을 가득 채우는 크기와 글자 수
  const grid = document.getElementById('grid'); if (grid) {
    const st = grid.parentElement.getBoundingClientRect(), base = 24 * PT, em = 0.91;
    const cols = Math.floor(st.width / (base * em));
    const size = st.width / (cols * em) / PT;
    grid.style.fontSize = (Math.floor(size * 100) / 100) + 'pt';
    grid.textContent = '가'; const k0 = ink(grid);
    const lh = size * 1.45 * PT, rows = Math.floor((st.height + k0.top + (lh - k0.bottom)) / lh);
    const out = []; for (let r = 0; r < rows; r++) out.push(GRIDSRC.slice(r * cols, (r + 1) * cols));
    grid.textContent = out.join('\n'); grid.style.top = (-k0.top) + 'px';
    const gl = document.getElementById('gridlab');
    gl.innerHTML = `Regular ${fmt(size)}pt<br>폭 910 격자<br>${cols} × ${rows}자`;
    rep.stats.grid = [+size.toFixed(2), cols, rows]; }

  // 문단마다 줄 수와 줄당 글자 수
  function lineStats(p) { const tn = document.createTreeWalker(p, NodeFilter.SHOW_TEXT); const lines = new Map(); let n;
    const firstTop = p.getBoundingClientRect().top;
    while ((n = tn.nextNode())) { for (let i = 0; i < n.length; i++) { const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1);
      const rc = r.getClientRects()[0]; if (!rc || rc.width === 0) continue;
      const key = Math.round((rc.top - firstTop) / 2); lines.set(key, (lines.get(key) || 0) + 1); } }
    return [...lines.entries()].sort((a, b) => a[0] - b[0]).map(e => e[1]); }
  document.querySelectorAll('[data-stat]').forEach(p => { const L = lineStats(p); const full = L.slice(0, -1);
    const cpl = full.reduce((a, b) => a + b, 0) / Math.max(full.length, 1);
    document.getElementById(p.dataset.stat + '-n').textContent = L.length + '줄';
    document.getElementById(p.dataset.stat + '-c').textContent = '줄당 ' + cpl.toFixed(1) + '자';
    rep.stats[p.dataset.stat] = [L.length, +cpl.toFixed(1)]; });

  // 본문 한 쪽: 줄 눈금 숫자를 본문 기준선에 맞추고 설명을 단다
  const tb = document.getElementById('tb'); if (tb) {
    const ruler = document.getElementById('ruler'), rr = ruler.getBoundingClientRect(), tr = tb.getBoundingClientRect(), lh = 17 * PT;
    const p0 = tb.querySelector('p'), sB = setCtx(getComputedStyle(p0)), mB = cv.measureText('가');
    const Ab = mB.fontBoundingBoxAscent * sB, Db = mB.fontBoundingBoxDescent * sB;
    const base0 = tr.top + (lh - (Ab + Db)) / 2 + Ab;                 // 첫 줄 기준선
    const probe = document.createElement('div'); probe.className = 'tick'; ruler.appendChild(probe);
    const sN = setCtx(getComputedStyle(probe)), mN = cv.measureText('1'); probe.remove();
    const An = mN.fontBoundingBoxAscent * sN, Dn = mN.fontBoundingBoxDescent * sN;
    const notes = {};
    tb.querySelectorAll('[data-note]').forEach(el => { const rc = el.getClientRects()[0]; if (!rc) return;
      const li = Math.floor((rc.top - tr.top + 1) / lh) + 1; if (li >= 1 && li <= 28) (notes[li] ||= []).push(el.dataset.note); });
    for (let i = 1; i <= 28; i++) { const d = document.createElement('div'); d.className = 'tick' + (i % 5 === 0 ? ' f' : '');
      d.style.lineHeight = (An + Dn) + 'px'; d.style.top = (base0 + (i - 1) * lh - An - rr.top) + 'px';
      d.innerHTML = `<i>${i}</i>` + (notes[i] ? `<em>← ${notes[i].join(', ')}</em>` : ''); ruler.appendChild(d); }
    let total = 0, cnt = 0;
    tb.querySelectorAll('p').forEach(p => { const L = lineStats(p); const pr = p.getBoundingClientRect();
      const vis = Math.max(0, Math.min(L.length, Math.round((tr.bottom - pr.top) / lh)));
      L.slice(0, Math.min(vis, L.length - 1)).forEach(v => { total += v; cnt += 1; }); });
    document.getElementById('cpl').textContent = '평균 ' + (total / Math.max(cnt, 1)).toFixed(1) + '자';
    const inner_h = [...tb.children].reduce((a, p) => a + p.getBoundingClientRect().height, 0);
    rep.stats.book = {cpl: +(total / Math.max(cnt, 1)).toFixed(1), contentLines: Math.round(inner_h / lh), notes};
    if (inner_h < 28 * lh - 1) rep.problems.push('book underfilled'); }

  // 검사: 쪽 아래 빈 띠, 칸 밖으로 나간 잉크, 왼쪽 잉크 정렬, 윗선 정렬
  document.querySelectorAll('.page').forEach((pg, pi) => {
    const pr = pg.getBoundingClientRect(), cs = getComputedStyle(pg), bottom = pr.bottom - num(cs.paddingBottom);
    let last = pr.top;
    [...pg.children].forEach(ch => { if (ch.classList.contains('foot')) return; last = Math.max(last, ch.getBoundingClientRect().bottom); });
    const gap = (bottom - last) / MM;
    if (Math.abs(gap) > 0.6) rep.problems.push(`page ${pi + 1} bottom gap ${gap.toFixed(1)}mm`);
    pg.querySelectorAll('.fit, [data-trim]').forEach(el => { if (el.id === 'grid') return;
      const cell = el.closest('.row>div'), cr = cell.getBoundingClientRect(), er = el.getBoundingClientRect(), k = ink(el);
      const it = er.top + k.top, ib = er.top + k.bottom;
      if (it < cr.top - 0.5 || ib > cr.bottom + 0.5) rep.problems.push(`page ${pi + 1} ink outside cell: ${el.innerText.slice(0, 10)}`);
      if (!('box' in el.dataset)) { const b = inner(el.parentElement);
        const h = hInk(el); const kids = ('lines' in el.dataset) ? h.L : [{k: el, l: h.left, r: h.left + h.width}];
        kids.forEach(o => { const kr = o.k.getBoundingClientRect(); const left = kr.left + o.l;
          const right = ('lines' in el.dataset) ? kr.left + o.r : er.left + h.L[0].r;
          if (Math.abs(left - b.l) > 0.6) rep.problems.push(`page ${pi + 1} ink left off ${(left - b.l).toFixed(1)}px: ${o.k.innerText.slice(0, 8)}`);
          if (right > b.r + 0.6) rep.problems.push(`page ${pi + 1} ink right over ${(right - b.r).toFixed(1)}px: ${o.k.innerText.slice(0, 8)}`); }); } });
    pg.querySelectorAll('.row>div').forEach(c => { if (c.id === 'ruler' || c.querySelector('.fit, [data-trim], .wf, #tb, .hang')) return;
      if (c.scrollHeight > c.clientHeight + 1 || c.scrollWidth > c.clientWidth + 1) rep.problems.push(`page ${pi + 1} cell overflow: ${c.textContent.slice(0, 24)}`); });
  });
  // 같은 줄 칸끼리 첫 잉크 윗선이 맞는지 (라벨 칸과 본문 칸)
  const tops = [];
  document.querySelectorAll('.row').forEach(row => { const cells = [...row.children]; if (cells.length < 2) return;
    const firsts = cells.map(c => c.querySelector('[data-tt], [data-trim]')).filter(Boolean);
    if (firsts.length < 2) return;
    const ys = firsts.map(el => el.getBoundingClientRect().top + ink(el, true).top);
    const spread = (Math.max(...ys) - Math.min(...ys)) / MM; tops.push(+spread.toFixed(2));
    if (spread > 0.25) rep.problems.push(`row top spread ${spread.toFixed(2)}mm: ${row.textContent.slice(0, 16)}`); });
  rep.stats.maxTopSpreadMm = Math.max(0, ...tops);
  return rep;
};
