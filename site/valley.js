// The way into the valley: the lake's layers on one canvas, drawn in the art's own pixels and enlarged in
// whole steps. It plays once a visit and after a refresh, by itself; a click, a key or a scroll ends it. Afterwards the lake stays quietly alive.
// Scrolling takes the scene away in layers and slides the panel into the edge, as Hook does; it follows the scroll both ways.
// Without this script, or with Reduce Motion, there is one still picture instead.
(() => {
  const root = document.documentElement;
  const stage = document.querySelector('.stage');
  const canvas = stage.querySelector('canvas');
  const g = canvas.getContext('2d');
  const calm = matchMedia('(prefers-reduced-motion: reduce)'), wide = matchMedia('(min-width: 1081px)');
  const dock = document.querySelector('.dock'), words = stage.querySelector('.air');

  // World numbers in art pixels, from the app's world.json (points times two)
  const SEAT = { x: 1308, y: 170 };          // where he sits
  const FLOAT = { x: 1200, y: 215 };
  const SHORE = 147, FLOOR = 302;            // where the water starts, and the last row of the art
  const TREE = { x: 1399, y: -178 };         // the willow's crown, on top of the art
  const LEAVES = { near: 14, far: 42, words: .22, panel: .6 };      // rows the bank gains and the far shore loses on the way out, how much faster the words go, and after how much of a window the panel is away
  const POSE = { wait: [0, 97, 100, 0, 38], blink: [136, 97, 100, 0, 38], bite: [272, 99, 100, 2, 47] }; // sheet x, anchor, rod tip
  const SKY = [[0, 175, 219, 252], [20, 184, 223, 252], [60, 196, 231, 253], [100, 198, 232, 251]];
  const GLINT = '#f4f6e2', LINE = 'rgba(238,242,228,.62)', MIST = '224,243,240';

  const names = ['far', 'water', 'near', 'crown', 'curtain', 'curtain2', 'man'];
  const art = {};
  let s = 2, w = 0, h = 0, top = 0, end = 0, way = 0;     // CSS px per art px, view in art px, scene's first row, camera
  let mist, veil, sky, cushion;
  let from = 0, done = false, running = 0, seen = true, held = false, busy = false, tree = true, bite = 0, blink = 3;

  let loading;
  const load = () => loading ||= Promise.all(names.map(async n => {
    const image = new Image();
    image.src = `img/lake/${n}.${n === 'far' || n === 'water' ? 'avif' : 'webp'}`;
    await image.decode();
    art[n] = image;
  }));

  // ---- the size of everything
  function fit() {
    const css = getComputedStyle(stage), dpr = devicePixelRatio || 1;
    s = Math.max(1, Math.round(parseFloat(css.getPropertyValue('--s')) * dpr)) / dpr;
    w = Math.ceil(stage.clientWidth / s); h = Math.ceil(stage.clientHeight / s);
    canvas.width = w; canvas.height = h;
    canvas.style.width = `${w * s}px`; canvas.style.height = `${h * s}px`;
    top = h - FLOOR + Math.round(parseFloat(css.getPropertyValue('--sink')));
    end = SEAT.x - Math.round(parseFloat(getComputedStyle(stage, '::before').left) / s);
    tree = !matchMedia('(max-width: 680px)').matches;                // a phone shows the pier without it
    end = Math.max(0, Math.min(end, 2132 - w));                       // a very wide window ends where the art ends
    way = Math.min(Math.round(w * .55) + 260, end);
    makeSky(); makeMist(); makeVeil(); makeCushion();
  }

  function makeSky() {
    sky = document.createElement('canvas'); sky.width = 1; sky.height = SHORE;
    const k = sky.getContext('2d');
    for (let y = 0; y < SHORE; y++) {
      let i = 0;
      while (i < SKY.length - 2 && y > SKY[i + 1][0]) i++;
      const [a, b] = [SKY[i], SKY[i + 1]], t = Math.min(1, (y - a[0]) / (b[0] - a[0]));
      k.fillStyle = `rgb(${[1, 2, 3].map(c => Math.round(a[c] + (b[c] - a[c]) * t))})`;
      k.fillRect(0, y, 1, 1);
    }
  }

  // Mist in the art's manner: long flat runs in a few strengths, thickest in the middle rows
  function makeMist() {
    if (mist) return;
    let seed = 7;
    const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
    const W = 1024, H = 112;
    mist = document.createElement('canvas'); mist.width = W; mist.height = H;
    const k = mist.getContext('2d'), waves = Array.from({ length: 9 }, () =>
      [1 + Math.floor(random() * 7), random() * 6.3, (random() - .5) * .22, .5 + random() * .5]);
    for (let y = 0; y < H; y++) {
      const body = Math.sin(Math.PI * (y + .5) / H) ** 1.4;
      for (let x = 0; x < W;) {
        const run = 5 + Math.floor(random() * 17);
        let v = 0;
        for (const [n, phase, tilt, much] of waves) v += much * Math.sin(n * 2 * Math.PI * x / W + phase + tilt * y);
        const strength = Math.round(Math.max(0, body * (.62 + v * .2)) * 7) / 7;
        if (strength) { k.fillStyle = `rgba(${MIST},${Math.min(.92, strength)})`; k.fillRect(x, y, Math.min(run, W - x), 1); }
        x += run;
      }
    }
  }

  // The haze before the far shore: nothing high in the sky, thick over the trees
  function makeVeil() {
    veil = document.createElement('canvas'); veil.width = 1; veil.height = SHORE + 90;
    const k = veil.getContext('2d');
    for (let y = 0; y < veil.height; y++) { const a = Math.min(1, y / 130); k.fillStyle = `rgba(${MIST},${.82 * a * a * (3 - 2 * a)})`; k.fillRect(0, y, 1, 1); }
  }

  // Mist behind the words, so that they stay readable while branches pass
  function makeCushion() {
    const box = document.querySelector('.pitch').getBoundingClientRect(), base = stage.getBoundingClientRect();
    const right = Math.round((box.right - base.left) / s), bottom = Math.round((box.bottom - base.top) / s) + 8;
    cushion = document.createElement('canvas'); cushion.width = w; cushion.height = Math.min(h, bottom + 56);
    cushion.left = (box.left - base.left) / s; cushion.right = right;
    const k = cushion.getContext('2d'), STEPS = 9, WIDE = 110;
    let drift = 0;
    for (let y = 0; y < cushion.height; y++) {
      drift += (Math.sin(y * 1.7) + Math.sin(y * .53)) * .9;
      const low = Math.max(0, y - bottom) / 56;
      for (let i = 0; i < STEPS; i++) {
        if (i / STEPS < low) continue;
        const to = Math.round(right + 6 + drift + Math.sin(y * .09 + i) * 5 + (STEPS - i) * WIDE / STEPS + (y * 7 + i * 5) % 6);
        k.fillStyle = `rgba(${MIST},.155)`; k.fillRect(0, y, to, 1);
      }
    }
  }

  function sheet(x, y, strength) {
    if (strength <= .01) return;
    g.globalAlpha = strength;
    for (let at = -(((Math.round(x) % 1024) + 1024) % 1024); at < w; at += 1024) g.drawImage(mist, at, Math.round(y));
    g.globalAlpha = 1;
  }

  // ---- one frame: how far we have come (0 to 1) and the seconds since we started
  const soft = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const glints = Array.from({ length: 46 }, (_, i) => {
    const r = n => { const v = Math.sin((i + 1) * n) * 43758.5453; return v - Math.floor(v); };
    const deep = r(12.9) ** .8;
    return { x: r(78.2), y: SHORE + 8 + Math.round(deep * 130), long: 5 + Math.round((.3 + deep) * 13 * (.5 + r(3.3))), wait: 4 + r(9.1) * 6, late: r(5.7) * 10 };
  });

  function draw(p, t) {
    const cam = Math.round(end - way * (1 - p));
    const lift = Math.round((1 - p) * Math.min(64, h * .13));      // we come down to the water
    const y0 = top + lift - Math.round(LEAVES.near * gone), yf = top + lift + Math.round(LEAVES.far * gone);      // the bank, and the far shore behind it
    const x = v => v - cam, tight = (FLOAT.y - SHORE - yf + y0) / (FLOAT.y - SHORE);
    const row = v => v < FLOAT.y ? yf + SHORE + Math.round((v - SHORE) * tight) : y0 + v;      // the water between them draws together

    g.fillStyle = `rgb(${SKY[0].slice(1)})`; g.fillRect(0, 0, w, h);
    g.drawImage(sky, 0, 0, 1, SHORE, 0, yf, w, SHORE);
    g.drawImage(art.far, Math.round(-(3 + .6 * cam)), yf);
    // what lies between us and the far shore
    const thick = 1 - soft(.15, .95, p);
    if (thick) { g.globalAlpha = thick; g.drawImage(veil, 0, yf - 90, w, SHORE + 90); g.globalAlpha = 1; }
    const UPPER = FLOAT.y - SHORE;
    if (tight === 1) g.drawImage(art.water, x(0), y0 + SHORE);
    else { g.drawImage(art.water, cam, 0, w, UPPER, 0, yf + SHORE, w, row(FLOAT.y) - yf - SHORE); g.drawImage(art.water, cam, UPPER, w, 155 - UPPER, 0, y0 + FLOAT.y, w, 155 - UPPER); }
    if (thick) { g.fillStyle = `rgba(${MIST},${.55 * thick})`; g.fillRect(0, yf + SHORE, w, h); }
    for (const l of glints) {
      const beat = ((t + l.late) % l.wait) / l.wait * 5;
      if (beat > 1.5) continue;
      const long = Math.round(l.long * (beat < .3 || beat > 1.2 ? .4 : beat < .5 || beat > 1 ? .75 : 1));
      const gx = Math.round(((l.x * 1400 - cam) % (w + 60) + w + 60) % (w + 60)) - 30;
      g.fillStyle = GLINT; g.globalAlpha = .75 - .5 * thick;
      g.fillRect(gx - (long >> 1), row(l.y), long, l.y > 235 ? 2 : 1);
      g.globalAlpha = 1;
    }
    sheet(.8 * cam + t * 5, yf + SHORE - 66, .42 + .5 * thick);

    g.drawImage(art.near, x(0), y0);
    if (tree) g.drawImage(art.crown, x(TREE.x), y0 + TREE.y);       // the tree goes on above the art
    him(x, y0, t);
    if (thick > .02) { g.fillStyle = `rgba(${MIST},${.42 * soft(.25, 1, thick)})`; g.fillRect(0, 0, w, h); }
    sheet(1.25 * cam + t * 9 + 300, y0 + SHORE - 18, .95 * thick);
    sheet(1.5 * cam + t * 12 + 700, y0 + SHORE + 40, .8 * thick);

    // the branches we come through hang nearer than everything else
    const up = Math.round(p * 60), hang = Math.min(cushion.right + 10, w * .6);
    const branch = (picture, start, away) => {                // from where it starts to out of sight on the left, by the time "away"
      const at = Math.round(start - (start + picture.width) * p / away);
      if (at > -picture.width && at < w) g.drawImage(picture, at, -up);
      return at;
    };
    const first = branch(art.curtain, hang, .74);
    const last = Math.max(first + art.curtain.width, branch(art.curtain2, hang + 470, .86) + art.curtain2.width);
    // the mist behind the words is there for as long as branches are behind them
    const words = soft(-60, 0, cushion.right + 20 - first) * soft(-8, 14, last - cushion.left);
    if (words) { g.globalAlpha = words; g.drawImage(cushion, 0, 0); g.globalAlpha = 1; }
  }

  function him(x, y0, t) {
    const hooked = bite && t < bite + 1.7 && t > bite;
    const pose = hooked ? 'bite' : t % blink < .14 ? 'blink' : 'wait';
    const [sx, ax, ay, tx, ty] = POSE[pose];
    const left = x(SEAT.x) - ax, up = y0 + SEAT.y - ay;
    g.drawImage(art.man, 410, 0, 43, 8, x(SEAT.x) - 19, y0 + SEAT.y - 3, 43, 8);
    g.drawImage(art.man, sx, 0, 134, 134, left, up, 134, 134);
    if (off()) return;
    // line and float
    const bob = Math.round(Math.sin(t * 1.5) * .9);
    const fx = x(FLOAT.x), fy = y0 + FLOAT.y + bob;
    const [px, py] = [left + tx, up + ty], stop = hooked ? fy : fy - 6;
    g.fillStyle = LINE;
    for (let y = py; y < stop; y++) {
      const a = (y - py) / (stop - py);
      g.fillRect(Math.round(px + (fx - px) * a - (hooked ? 0 : 5 * Math.sin(Math.PI * a))), y, 1, 1);
    }
    const rings = hooked ? [t * 9 % 8 + 5, t * 9 % 8 + 13, t * 9 % 8 + 21] : [6 + (t * 4) % 16];
    for (const r of rings) ring(fx, y0 + FLOAT.y + 1, r, (hooked ? .8 : .55) * (1 - r / 32));
    if (hooked) {
      g.fillStyle = 'rgba(244,246,226,.85)';
      const rise = Math.round(Math.abs(Math.sin((t - bite) * 7)) * 4);
      for (const [a, b] of [[-6, -5], [-3, -8], [4, -7], [7, -3], [-9, -2], [1, -5]]) g.fillRect(fx + a, fy + b - rise, 1, 2);
    } else {
      const F = ['...p...', '...p...', '..lrr..', '.llrrd.', '.lrrrd.', '.ppppp.', '..ppp..'], C = { p: '#faf0e1', l: '#f06e56', r: '#d64236', d: '#a82c2c' };
      F.forEach((row, j) => [...row].forEach((c, i) => { if (C[c]) { g.fillStyle = C[c]; g.fillRect(fx - 3 + i, fy - 6 + j, 1, 1); } }));
    }
  }

  function ring(x, y, r, strength) {
    g.fillStyle = `rgba(238,242,228,${Math.max(0, strength)})`;
    for (let i = 0; i < 90; i++) {
      if (i % 18 > 12) continue;
      const a = i / 90 * 6.283;
      g.fillRect(Math.floor(x + r * Math.cos(a)), Math.floor(y + r * .24 * Math.sin(a)), 1, 1);
    }
  }

  // ---- playing it
  const LENGTH = 3.2;                                       // seconds until we are there; the panel follows
  const ease = t => { let lo = 0, hi = 1, m; const X = u => 3 * .32 * u * (1 - u) ** 2 + 3 * .28 * u * u * (1 - u) + u ** 3;
    for (let i = 0; i < 18; i++) { m = (lo + hi) / 2; X(m) < t ? lo = m : hi = m; }
    return 3 * .06 * m * (1 - m) ** 2 + 3 * 1 * m * m * (1 - m) + m ** 3; };
  let shown = 0;

  const off = () => root.dataset.fish === 'off';
  const now = () => performance.now() / 1000 - from;

  function arrive(at) {
    if (done) return;
    done = true;
    root.classList.add('here');
    bite = at + .9;
    try { sessionStorage.setItem('hook-arrived', '1'); } catch {}
  }

  // the way out: 0 at the top of the page, 1 when the first window has been scrolled away
  let gone = 0, moved = false;
  function leave() {
    const high = stage.clientHeight, y = calm.matches ? 0 : Math.min(Math.max(scrollY, 0), high), was = gone;
    gone = y / high; moved ||= gone !== was;
    words.style.translate = y ? `0 ${(-y * LEAVES.words).toFixed(1)}px` : '';
    const u = wide.matches ? Math.min(1, y / innerHeight / LEAVES.panel) : 0;
    dock.style.translate = u ? `${(u * u * (3 - 2 * u) * (dock.offsetWidth + 44)).toFixed(1)}px 0` : '';
    dock.style.visibility = u === 1 ? 'hidden' : '';
  }

  function tick() {
    running = 0;
    if (!seen || held || busy && !moved || document.hidden) return;
    moved = false;
    if (off() || calm.matches) { finish(); running = 0; return draw(1, 0); }      // without fish, or with Reduce Motion, the lake keeps still
    const t = now();
    if (!done) {
      shown = ease(Math.min(1, t / LENGTH));
      if (t > LENGTH - .35) arrive(t);
    } else if (shown < 1) shown = t < LENGTH ? ease(t / LENGTH) : 1;
    draw(shown, t);
    running = shown < 1 ? requestAnimationFrame(tick) : -setTimeout(() => { running = requestAnimationFrame(tick); }, 80);
  }
  const wake = () => { if (running < 0) { clearTimeout(-running); running = 0; } if (!running) running = requestAnimationFrame(tick); };

  const scrolled = () => { leave(); if (moved && root.matches('.alive')) wake(); };

  function finish() {                                       // a click, a key or a scroll: we are there
    if (done) return;
    root.classList.add('at-once');
    from = performance.now() / 1000 - LENGTH; shown = 1; arrive(LENGTH); if (!off() && !calm.matches) wake();
  }

  // Nothing moves: the last frame as a picture, the same one as without this script
  function picture() { canvas.insertAdjacentHTML('beforebegin', stage.querySelector('noscript').textContent); }

  async function begin() {
    if (!calm.matches) root.classList.add('tucks');
    leave(); addEventListener('scroll', scrolled, { passive: true }); addEventListener('resize', scrolled);
    calm.addEventListener('change', () => { root.classList.toggle('tucks', !calm.matches); leave(); });
    if (calm.matches) return picture();
    try { await Promise.race([load(), new Promise((_, no) => setTimeout(no, 4000))]); } catch { root.classList.add('here', 'at-once', 'as-picture'); return picture(); }
    fit();
    root.classList.add('alive');
    from = performance.now() / 1000;
    let been = false;
    try { been = sessionStorage.getItem('hook-arrived'); } catch {}
    if (been) finish();
    for (const e of ['pointerdown', 'keydown', 'wheel', 'touchstart']) addEventListener(e, finish, { passive: true });
    addEventListener('resize', () => { fit(); if (!held) draw(shown, now()); wake(); });      // even while a moment plays elsewhere
    calm.addEventListener('change', wake);
    let hid = document.hidden ? performance.now() : 0;                      // the arrival waits until somebody looks: a hidden tab does not count
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) hid = performance.now();
      else if (hid) { if (!done) from += (performance.now() - hid) / 1000; hid = 0; }
      wake();
    });
    addEventListener('hook-fish', wake);
    addEventListener('hook-moment', e => { busy = e.detail; wake(); });     // one stage moves at a time
    new IntersectionObserver(([e]) => { seen = e.isIntersecting; if (seen) wake(); }).observe(stage);
    wake();
  }
  // for the films and the measuring: draws one moment and nothing else
  function export_(wide, high, withTree) {
    held = true; tree = withTree; w = canvas.width = wide; h = canvas.height = high; top = high - FLOOR; end = SEAT.x - 560;
    gone = 0; makeCushion(); draw(1, 1); return canvas.toDataURL('image/png');
  }
  window.valley = { TREE, leave, picture: export_, get load() { return load(); }, fit, draw(p, t) { draw(p, t); }, ease, LENGTH, set bite(v) { bite = v; }, hold() { held = true; } };
  begin();
})();
