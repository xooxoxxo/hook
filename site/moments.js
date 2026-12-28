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
      words(p);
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
    const picture = n => { const i = new Image(760, 1240); i.src = last.src.replace('fish-6', `fish-${n}`); i.alt = ''; panel.append(i); return i; };
    const [ready, away, splash] = [1, 2, 5].map(picture), done = make('i', 'press'), fish = make('canvas', 'flying');
    fish.ariaHidden = 'true'; panel.append(done); el.append(fish); el.classList.add('live');
    const PRESS = .4, FLY = 4.15, IN = 4.85, END = 7.1;
    let from = [0, 0], to = [0, 0], size = 2;
    function measure() {
      if (!lake?.ready) return;
      const b = el.getBoundingClientRect(), p = panel.getBoundingClientRect(), k = p.width / 760;
      size = lake.scale; fish.width = 34; fish.height = 57; fish.style.width = `${34 * size}px`;
      lake.fish(fish); const h = lake.hand(); from = [h[0] - b.left, h[1] - b.top]; to = [p.left - b.left + 79 * k, p.top - b.top + 1118 * k];
    }
    function at(t) {
      if (lake) lake.act = t > 0 && t < END - .05 ? t : null;
      ready.style.opacity = t < PRESS + .12 ? 1 : 0; away.style.opacity = t < IN ? 1 : 0; splash.style.opacity = t < IN + .35 ? 1 : 0;
      done.style.opacity = t > PRESS && t < PRESS + .12 ? 1 : 0;
      const u = clamp((t - FLY) / (IN - FLY)), v = u * u * .35 + u * .65;
      fish.style.visibility = u > 0 && u < 1 ? 'visible' : 'hidden';
      if (u > 0 && u < 1) {
        const high = Math.max(70, Math.abs(to[0] - from[0]) * .3), x = from[0] + (to[0] - from[0]) * u, y = from[1] + (to[1] - from[1]) * v * v - high * 4 * u * (1 - u);
        fish.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) rotate(${(inOut(u) * 180).toFixed(1)}deg)`;
      }
    }
    // the man and the upper half of the panel are on the screen
    const here = () => { const r = panel.getBoundingClientRect(); return lake?.ready && r.top < innerHeight - Math.min(r.height * .68, innerHeight * .47) && r.top > 60; };
    return { measure, at, here, stage: lake?.el, get END() { return END; } };
  }

  // ---- when they play
  const kinds = { asked, caught }, all = [];
  let playing = null, clock = 0;
  const tell = busy => dispatchEvent(new CustomEvent('hook-moment', { detail: busy }));
  function start(m) {
    if (playing || m.done || document.hidden) return;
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
  function look(m) {
    if (m.done) return;
    const b = m.el.getBoundingClientRect(), seen = Math.min(b.bottom, innerHeight) - Math.max(b.top, 0), room = Math.min(b.height, innerHeight);
    if (playing === m) { if (seen < room * .15) finish(m); }
    else if (m.here ? m.here() : seen > room * .7) start(m);
  }
  if (calm.matches) return;
  for (const el of document.querySelectorAll('[data-moment]')) {
    const m = Object.defineProperties({ el, t: 0 }, Object.getOwnPropertyDescriptors(kinds[el.dataset.moment](el)));
    m.measure(); m.at(0); all.push(m);
    el.addEventListener('pointerdown', () => playing === m && finish(m));
    new IntersectionObserver(() => look(m), { threshold: Array.from({ length: 21 }, (_, i) => i / 20) }).observe(el);
  }
  addEventListener('resize', () => all.forEach(m => { m.measure(); m.at(m.done ? m.END : m.t); }));
  document.fonts?.ready.then(() => all.forEach(m => { if (m !== playing) { m.measure(); m.at(m.done ? m.END : m.t); } }));
  addEventListener('beforeprint', () => all.forEach(finish));
  calm.addEventListener('change', () => calm.matches && all.forEach(finish));
  // for the films: hold a moment and draw one point of it
  window.moments = { all, hold(i) { const m = all[i]; playing = null; m.held = true; m.done = true; m.measure(); return m.END; }, at(i, t) { all[i].at(t); } };
})();
