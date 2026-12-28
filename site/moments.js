// The moments of the page. Each one starts when it is seen, ends by itself, and is over at once when it is clicked or
// scrolled away. One plays at a time. A moment is a function of the seconds since it began, so any point can be drawn.
// Without this script, with Reduce Motion or on paper, every moment is its finished picture.
(() => {
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const inOut = t => t < .5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2;
  const out = t => 1 - (1 - t) ** 3;
  const into = t => t ** 2.4;
  // [[second, value, how it gets there]]: the value at t
  const track = keys => t => {
    let i = 0;
    while (i < keys.length - 1 && t >= keys[i + 1][0]) i++;
    if (i === keys.length - 1 || t <= keys[0][0]) return keys[i][1];
    const [a, b] = [keys[i], keys[i + 1]];
    return a[1] + (b[1] - a[1]) * (b[2] || inOut)((t - a[0]) / (b[0] - a[0]));
  };
  const make = (tag, name, html = '') => Object.assign(document.createElement(tag), { className: name, innerHTML: html });

  // 1. The request scrolls out of the terminal; a line comes down and brings it to Hook.
  function asked(el) {
    const term = el.querySelector('.term'), lines = el.querySelector('.lines'), slot = el.querySelector('.slot'), ask = slot.querySelector('img');
    const request = el.querySelector('.request'), mark = request.querySelector('mark');
    const tackle = make('div', 'tackle', '<i></i><div><img src="img/lake/hook.webp" width="43" height="72" alt=""></div>');
    const slip = make('p', 'slip', `<mark class="lit">${mark.innerHTML}</mark>`), caret = make('i', 'caret'), [cord, rig] = tackle.children;
    tackle.ariaHidden = slip.ariaHidden = caret.ariaHidden = 'true';
    rig.prepend(slip); el.append(tackle); lines.append(caret);
    for (const p of lines.querySelectorAll('p:not(.tool)')) {
      const words = n => n.nodeType === 3
        ? n.replaceWith(...n.textContent.split(/(?<=\s)/).map(w => Object.assign(make('span', 'word'), { textContent: w })))
        : [...n.childNodes].forEach(words);
      const whole = make('span', 'sr', p.textContent), drawn = make('span', ''); drawn.ariaHidden = 'true';      // whole sentences for screen readers
      words(p); drawn.append(...p.childNodes); p.append(whole, drawn);
    }
    el.classList.add('live');

    // what the terminal says, and when
    const items = [...lines.querySelectorAll('.row, p:not(.tool)')].map(e => ({ e, words: [...e.querySelectorAll('.word')] }));
    const last = items.length - 1;
    let t = 0;
    items.forEach((item, i) => {
      const said = item.words.length;
      if (i > 3) t += item.e === request ? .3 : i === 5 ? .6 : i === last ? 0 : said ? .2 : [.12, .08, .15, .07, .1][i % 5];
      item.at = item.first = i < 4 ? -1 : t; item.long = item.e === request ? .9 : said * .009;
      t += i < 4 ? 0 : item.long;
    });
    const talked = t;
    let H, x, y, angle, unfold, END, GRAB, LAND;

    function measure() {
      const at = r => { const b = el.getBoundingClientRect(), c = r.getBoundingClientRect(); return { x: c.left - b.left, y: c.top - b.top, w: c.width, h: c.height }; };
      const T = at(term), S = at(slot), view = term.clientHeight - 2 * lines.offsetTop;
      const box = lines.getBoundingClientRect().top;
      const left = lines.getBoundingClientRect().left, end = n => { const r = document.createRange(); r.selectNodeContents(n); const b = [...r.getClientRects()].pop(); return [b.right - left + 5, b.top - box]; };
      items.forEach(i => { i.low = i.e.getBoundingClientRect().bottom - box; i.ends = (i.words.length ? i.words : [i.e]).map(end); i.up = Math.max(0, Math.round(i.low - view)); });
      items.forEach(i => { i.at = i.first; });
      const gone = items.find(i => i.up > items[4].low + lines.offsetTop + 4) || items[last - 1];
      GRAB = Math.max(2.8, gone.at) + .3;                         // the hook is down, and the request is out of sight
      LAND = GRAB + 2; END = LAND + 1.2;
      items[last].at = LAND + .15;
      items.forEach((i, n) => { if (n > items.indexOf(gone) && n < last) i.at = Math.max(i.at, GRAB + .1 + (n - items.indexOf(gone)) * .22); });

      const side = S.x > T.x + 40;                                 // Hook is beside the terminal, or below it
      slip.style.width = `${side ? Math.min(340, S.w - 24) : 190}px`;
      const tall = slip.offsetHeight, HANG = 116;                  // from the hook's eye down to the slip
      H = { top: el.closest('section').getBoundingClientRect().top - el.getBoundingClientRect().top, S, tall, HANG, w: slip.offsetWidth };
      const x0 = T.x + T.w - H.w / 2 - (side ? 24 : 4), x1 = S.x + S.w / 2;
      const down = T.y - 62, up = T.y - HANG - Math.min(74, tall - 14),       // the torn piece stays below the heading
         rest = S.y + 26 - HANG;
      const over = GRAB + .85, there = over + (side ? .85 : .6);
      x = track([[0, x0], [over - .1, x0], [there, x1], [LAND + .3, x1], [END, x1 + 26, into]]);
      y = side
        ? track([[GRAB - 1, H.top - 150], [GRAB, down, out], [GRAB + .14, down + 10], [GRAB + .3, down - 5], [GRAB + .44, down + 4], [over, up, out], [over + .4, up + 22], [LAND, rest], [LAND + .28, rest], [END, H.top - 150, into]])
        : track([[GRAB - 1, H.top - 150], [GRAB, down, out], [GRAB + .14, down + 10], [GRAB + .3, down - 5], [GRAB + .44, down + 4], [over, up, out], [over + .12, up], [LAND, rest], [LAND + .28, rest], [END, H.top - 150, into]]);
      // the slip swings behind the hook, as a weight on a line does
      angle = []; let a = 0, v = 0; const dt = 1 / 120;
      for (let s = 0; s < END + dt; s += dt) {
        const push = (x(s + dt) - 2 * x(s) + x(s - dt)) / dt / dt;
        v += (push * .002 - 46 * Math.sin(a) - 3.4 * v) * dt; a += v * dt;
        angle.push(s > LAND - .35 ? a * clamp((LAND - s) / .35) : a);
      }
      unfold = track([[LAND, 0], [LAND + .42, 1, out]]);
    }

    function at(t) {
      let n = 0; while (n < last && items[n + 1].at <= t) n++;
      items.forEach((i, k) => {
        if (i.words.length) i.words.forEach((w, j) => { w.style.opacity = k <= n && t >= i.at + i.long * j / i.words.length ? 1 : 0; });
        else i.e.style.opacity = k <= n ? 1 : 0;
      });
      const was = n ? items[n - 1].up : 0, up = Math.round(was + (items[n].up - was) * out(clamp((t - items[n].at) / .1)));
      lines.style.transform = `translateY(${-up}px)`;
      const now = items[n], said = now.words.length ? clamp(Math.floor((t - now.at) / now.long * now.words.length), 0, now.words.length - 1) : 0;
      caret.style.transform = `translate(${now.ends[said].map(Math.round).join('px,')}px)`;
      mark.classList.toggle('lit', t > items[4].at + items[4].long + .12);

      const on = t > GRAB - 1 && t < END, carried = t > GRAB + .3;
      tackle.style.visibility = on ? 'visible' : 'hidden';
      if (on) {
        const X = Math.round(x(t)), Y = Math.round(y(t)), long = Y - H.top, lead = (x(Math.min(t + .1, END)) - X) * long / 900;   // the rod is far above and goes first
        rig.style.transform = `translate(${X}px,${Y}px) rotate(${(angle[Math.round(t * 120)] || 0).toFixed(4)}rad)`;
        cord.style.transform = `translate(${(X + lead).toFixed(1)}px,${H.top}px) rotate(${Math.atan2(lead, long).toFixed(4)}rad) scaleY(${Math.max(0, long).toFixed(1)})`;
        slip.style.visibility = carried && t < LAND + .2 ? 'visible' : 'hidden';
        slip.style.opacity = 1 - clamp((t - LAND) / .16);
        // once it has landed the slip stays where it is and the hook leaves
        slip.style.transform = `translate(${-H.w / 2}px,${H.HANG + (t > LAND ? y(LAND) - Y : 0)}px)`;
      } else slip.style.visibility = 'hidden';
      const u = unfold(t), S = H.S, side = (S.w - H.w) / 2 * (1 - u);
      ask.style.opacity = t >= LAND ? 1 : 0;
      ask.style.clipPath = u < 1 ? `inset(${26 * (1 - u)}px ${side}px ${(S.h - 26 - H.tall) * (1 - u)}px)` : '';
    }
    return { measure, at, get END() { return END; }, get GRAB() { return GRAB; }, get LAND() { return LAND; } };
  }

  // 4. Done: a bite, the reel, the fish out of the water, and from his hand into the bucket in Hook.
  function caught(el) {
    const panel = el.querySelector('.panel'), last = panel.querySelector('img'), lake = window.banks?.all.find(b => b.el.dataset.bank === 'pier');
    const tall = +last.getAttribute('height'), picture = n => { const i = new Image(760, tall); i.dataset.src = last.src.replace('fish-6', `fish-${n}`); i.alt = ''; panel.append(i); return i; };
    const [splash, away, ready] = [5, 2, 1].map(picture), done = make('i', 'press'), fish = make('canvas', 'flying');
    fish.ariaHidden = 'true'; panel.append(done); el.append(fish); el.classList.add('live');
    const PRESS = .4, FLY = 4.15, IN = 4.85, END = 7.1;
    let from = [0, 0], to = [0, 0], size = 2;
    function measure() {
      if (!lake?.ready) return;
      const b = el.getBoundingClientRect(), p = panel.getBoundingClientRect(), k = p.width / 760;
      size = lake.scale; fish.width = 34; fish.height = 57; fish.style.width = `${34 * size}px`;
      lake.fish(fish); const h = lake.hand(); from = [h[0] - b.left, h[1] - b.top]; to = [p.left - b.left + 79 * k, p.top - b.top + (tall - 122) * k];
    }
    function at(t) {
      if (lake) lake.act = t > 0 && t < END - .05 ? t : null;
      ready.style.opacity = t < PRESS + .12 ? 1 : 0; away.style.opacity = t < IN ? 1 : 0; splash.style.opacity = t < IN + .35 ? 1 : 0;
      done.style.opacity = t > PRESS && t < PRESS + .12 ? 1 : 0;
      const u = clamp((t - FLY) / (IN - FLY)), w = 1 - u;
      fish.style.visibility = u > 0 && u < 1 ? 'visible' : 'hidden';
      if (u > 0 && u < 1) {
        const top = from[1] - 150 * size, way = (a, b, c, d) => (w * w * w * a + 3 * w * w * u * b + 3 * w * u * u * c + u * u * u * d).toFixed(1);      // over his hat, not past his face
        fish.style.transform = `translate(${way(from[0], from[0] - 18 * size, to[0] + (to[0] > from[0] ? 75 * size : 0), to[0])}px,${way(from[1], top, top, to[1])}px) rotate(${(Math.sin(u * Math.PI / 2) * 180).toFixed(1)}deg)`;
      }
    }
    const lost = () => !lake || lake.failed;
    // the man and the upper half of the panel are on the screen
    const here = () => {
      const r = panel.getBoundingClientRect(), head = innerWidth > 680 ? 130 : 230;
      return lake?.ready && lake.p > .55 && r.top < Math.max(innerHeight - r.height * .97, head + 40) && r.top > head - 60;
    };
    return { measure, at, lost, here, stage: lake?.el, get END() { return END; } };
  }

  // 2. The steps, in pictures of the app: copied, pasted, ticked, done; and the agent carries on.
  function steps(el) {
    const panel = el.querySelector('.panel'), last = panel.querySelector('img'), list = [...el.querySelectorAll('.steps > li')], [paste, reply] = el.querySelectorAll('.said');
    const shots = [4, 3, 2, 1].map(n => { const i = new Image(760, last.getAttribute('height')); i.dataset.src = last.src.replace('steps-5', `steps-${n}`); i.alt = ''; panel.append(i); return i; }).reverse();
    const slip = make('p', 'copied', paste.innerHTML), done = make('i', 'press'), copy = make('i', 'press copy');
    slip.ariaHidden = 'true'; el.append(slip); panel.append(done, copy); el.classList.add('live');
    const letters = [...reply.textContent].map(c => Object.assign(make('span', ''), { textContent: c })); const drawn = make('span', ''); drawn.ariaHidden = 'true'; drawn.append(...letters);
    reply.replaceChildren(make('span', 'sr', reply.textContent), drawn);
    const COPY = 1.1, PASTE = 2.1, NEXT = [COPY + .06, 2.9, 3.9, 4.6], DONE = 5.3, SAY = 5.6, END = 6.8;
    let a = [0, 0], b = [0, 0];
    function measure() {
      const o = el.getBoundingClientRect(), p = panel.getBoundingClientRect(), q = paste.getBoundingClientRect(), k = p.width / 760;
      slip.style.width = `${q.width}px`; a = [p.left - o.left + 46 * k, p.top - o.top + 808 * k]; b = [q.left - o.left, q.top - o.top];
    }
    function at(t) {
      shots.forEach((i, n) => { i.style.opacity = 1 - clamp((t - NEXT[n]) / .06); });
      copy.style.opacity = t > COPY && t < COPY + .16 ? 1 : 0; done.style.opacity = t > DONE && t < DONE + .16 ? 1 : 0;
      const now = t < .9 ? 0 : t < SAY - .1 ? 1 : 2; list.forEach((l, n) => l.classList.toggle('now', n === now && t < END));
      const u = inOut(clamp((t - COPY - .12) / (PASTE - COPY - .12)));
      slip.style.visibility = u > 0 && u < 1 ? 'visible' : 'hidden';
      slip.style.transform = `translate(${(a[0] + (b[0] - a[0]) * u).toFixed(1)}px,${(a[1] + (b[1] - a[1]) * u - 46 * Math.sin(Math.PI * u)).toFixed(1)}px)`;
      paste.style.opacity = t >= PASTE ? 1 : 0;
      letters.forEach((l, n) => { l.style.opacity = t >= SAY + n * .016 ? 1 : 0; });
    }
    const here = () => { const r = panel.getBoundingClientRect(); return Math.min(r.bottom, innerHeight) - Math.max(r.top, 0) > Math.min(r.height, innerHeight) * .75; };
    const lost = () => { const r = paste.parentElement.getBoundingClientRect(); return !here() && r.top > panel.getBoundingClientRect().bottom && r.bottom > 0 && r.top < innerHeight; };      // coming from below: the words are read first
    return { measure, at, here, lost, get END() { return END; } };
  }

  // 6. An ask comes to one Mac, and the rings carry it to the others.
  function pond(el) {
    const water = window.banks?.all.find(b => b.el === el), posts = [...el.querySelectorAll('li')], notes = posts.map(p => p.querySelector('.note-slip'));
    el.classList.add('live');
    const DROP = .5; let reach = [0, 0, 0], END = 4.6, foot = [];
    function measure() {
      const o = el.getBoundingClientRect(); foot = posts.map(p => { const r = p.querySelector('img').getBoundingClientRect(); return [r.left + r.width / 2 - o.left, r.top + r.height * .7 - o.top]; });
      reach = foot.map(f => Math.hypot(f[0] - foot[0][0], (f[1] - foot[0][1]) / .24 * .3)); END = DROP + 3.2 + .7;
    }
    const when = n => DROP + reach[n] / Math.max(1, reach[2]) * 3.2 * .94;
    function at(t) {
      if (water) water.act = t > 0 && t < END ? { foot, r: Math.max(0, t - DROP) / 3.2 * reach[2], live: t < END, hit: posts.map((p, n) => t - when(n)) } : null;
      notes.forEach((n, i) => { const u = clamp((t - when(i) + (i ? 0 : .3)) / .32), v = out(u); n.style.opacity = u ? 1 : 0; n.style.transform = `translate(-50%,${((1 - v) * (i ? 26 : -60)).toFixed(1)}px)`; });
    }
    return { measure, at, stage: el, here: () => { const r = el.getBoundingClientRect(); return water?.ready && Math.min(r.bottom, innerHeight) - Math.max(r.top, 0) > Math.min(r.height, innerHeight) * .85; }, lost: () => !water || water.failed, get END() { return END; } };
  }

  // 7. What changed in a command, looked at part by part. Quiet.
  function changed(el) {
    const light = make('i', 'spot'), BOX = [[24, 232, 712, 120], [130, 640, 576, 124], [130, 764, 576, 158], [440, 1364, 292, 80]], AT = [.5, 1.9, 3, 4.5], END = 6.4;
    el.append(light); el.classList.add('live');
    function at(t) {
      const k = el.clientWidth / 760; let n = 0; while (n < 3 && t >= AT[n + 1]) n++;
      const u = inOut(clamp((t - AT[n]) / .45)), was = BOX[Math.max(0, n - 1)], v = BOX[n].map((b, i) => (was[i] + (b - was[i]) * u) * k);
      light.style.cssText = `left:${v[0]}px;top:${v[1]}px;width:${v[2]}px;height:${v[3]}px;opacity:${clamp(t / .5) * clamp((END - t) / .5)}`;
    }
    const here = () => { const r = el.getBoundingClientRect(); return Math.min(r.bottom, innerHeight) - Math.max(r.top, 0) > Math.min(r.height * .85, innerHeight * .85); };
    return { measure() {}, at, here, get END() { return END; } };
  }

  // ---- when they play
  const kinds = { asked, steps, caught, pond, changed }, all = [];
  let playing = null, clock = 0;
  const tell = busy => dispatchEvent(new CustomEvent('hook-moment', { detail: busy }));
  const off = () => document.documentElement.dataset.fish === 'off';
  function start(m) {
    if (playing || m.done || document.hidden) return;
    if (off()) return finish(m);
    if (m.late.some(i => !i.complete || !i.src)) return bring(m);         // its pictures first
    playing = m; m.t = 0; m.measure(); tell([m.el, m.stage]); clock = performance.now(); requestAnimationFrame(tick);
  }
  function finish(m) {
    if (m.done) return;
    m.done = true; m.t = m.END; m.at(m.END);
    if (playing === m) { playing = null; tell(null); all.forEach(look); }
  }
  function tick(now) {
    const m = playing;
    if (!m || m.held) return;
    m.t += Math.min(.05, (now - clock) / 1000); clock = now;           // a hidden tab does not count
    if (m.t >= m.END) return finish(m);
    m.at(m.t); requestAnimationFrame(tick);
  }
  function bring(m) {                                                     // the pictures of a moment come when it is near
    m.late.forEach(i => { if (i.src) return; i.onload = i.onerror = () => look(m); i.src = i.dataset.src; });
  }
  function look(m) {
    if (m.done) return;
    const b = m.el.getBoundingClientRect(), seen = Math.min(b.bottom, innerHeight) - Math.max(b.top, 0), room = Math.min(b.height, innerHeight);
    if (playing === m) { if (seen < room * .15) finish(m); }
    else if (m.lost?.()) finish(m);                                       // it cannot play: show how it ends
    else if (m.here ? m.here() : seen > room * .7) start(m);
  }
  if (calm.matches) return;
  for (const el of document.querySelectorAll('[data-moment]')) {
    const m = Object.defineProperties({ el, t: 0 }, Object.getOwnPropertyDescriptors(kinds[el.dataset.moment](el)));
    m.late = [...el.querySelectorAll('img[data-src]')]; m.measure(); m.at(0); all.push(m);
    new IntersectionObserver((list, me) => list.some(e => e.isIntersecting) && (bring(m), me.disconnect()), { rootMargin: '700px 0px' }).observe(el);
    el.addEventListener('pointerdown', () => playing === m && finish(m));
    new IntersectionObserver(() => look(m), { threshold: Array.from({ length: 21 }, (_, i) => i / 20) }).observe(el);
  }
  addEventListener('resize', () => all.forEach(m => { m.measure(); m.at(m.done ? m.END : m.t); }));
  document.fonts?.ready.then(() => all.forEach(m => { if (m !== playing) { m.measure(); m.at(m.done ? m.END : m.t); } }));
  for (const e of ['scroll', 'hook-bank']) addEventListener(e, () => playing || all.forEach(look), { passive: true });
  // the switch: without fish every moment is finished; with them again, those nobody has seen yet come back
  const skip = () => all.forEach(m => { if (m.done) return; m.skipped = m !== playing; finish(m); });
  const back = m => { const b = m.el.getBoundingClientRect(); if (!m.skipped || calm.matches || b.bottom > 0 && b.top < innerHeight) return; m.skipped = m.done = false; m.t = 0; m.measure(); m.at(0); };
  if (off()) skip();
  addEventListener('hook-fish', () => off() ? skip() : all.forEach(back));
  document.addEventListener('visibilitychange', () => document.hidden || playing || all.forEach(look));
  addEventListener('beforeprint', () => all.forEach(finish));
  calm.addEventListener('change', () => calm.matches && all.forEach(finish));
  // for the films: hold a moment and draw one point of it
  window.moments = { all, hold(i) { const m = all[i]; bring(m); playing = null; m.held = true; m.done = true; m.measure(); return m.END; }, at(i, t) { all[i].at(t); } };
})();
