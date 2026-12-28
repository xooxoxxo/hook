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

  // 1. The agent asks for something in the middle of its work, and works on. The visitor looks for it: by hand, or with
  // "Where?". Then the words leave the terminal, Hook comes in from the left edge, and they are an item in its queue.
  // The terminal's text is a moment; what the visitor does with it comes after that and waits for him or her.
  function asked(el) {
    const term = el.querySelector('.term'), roll = el.querySelector('.roll'), lines = el.querySelector('.lines'), request = el.querySelector('.request'), mark = request.querySelector('mark');
    const tuck = el.querySelector('.tuck'), item = tuck.querySelector('.item'), project = tuck.querySelector('.project'), told = el.querySelector('.tell'), words = mark.textContent;
    const req = make('button', 'req'), state = make('span', 'state'), find = make('div', 'find', '<p role="status"></p><button type="button" class="btn go">Where?</button>');
    const none = make('p', 'none', 'Nothing waiting'), shut = make('button', 'shut'), slip = make('p', 'slip', `<mark>${mark.innerHTML}</mark>`), [says, press] = find.children;
    req.type = shut.type = 'button'; shut.ariaLabel = 'Put Hook away'; state.ariaHidden = slip.ariaHidden = none.ariaHidden = 'true';
    mark.replaceWith(req); req.append(mark); term.querySelector('h3').append(state); term.after(find); tuck.append(none, shut); el.append(slip);

    // each line: when it comes, and the words it says one after the other. Screen readers get whole sentences
    const say = e => {
      const text = e.textContent, drawn = make('span', ''), all = text.split(/(?<=\s)/).map(w => Object.assign(make('span', 'word'), { textContent: w }));
      drawn.ariaHidden = 'true'; drawn.append(...all); e.replaceChildren(make('span', 'sr', text), drawn); return all;
    };
    const lead = make('span', ''); lead.append(request.firstChild); request.prepend(lead);
    const PACE = { you: [.1, .05], think: [.24, .022], run: [.15, .03], out: [.06], edit: [.14], cut: [.06], add: [.06], say: [.3, .045] };
    let t = .45;
    const rows = [...lines.children].map(e => {
      const [gap, each] = PACE[e.classList[0]], said = !each ? [] : e === request ? [...say(lead), ...say(mark)] : say(e), from = t + gap; t = from + said.length * (each || 0) + (e === request ? .7 : 0);
      return { e, said, from, long: said.length * (each || 0) };
    });
    const LONG = 7.4, k = (LONG - .95) / (t - .45); for (const r of rows) { r.from = .45 + (r.from - .45) * k; r.long *= k; }      // all of it in about seven seconds, however many lines there are
    const END = LONG; let shown = -2, mine = false, set = 0, step = 'ask', at0 = 0, moving = 0, ahead = 0;
    el.classList.add('live');

    const bottom = () => roll.scrollHeight - roll.clientHeight;
    roll.addEventListener('scroll', () => { if (Math.abs(roll.scrollTop - set) > 3) mine = roll.scrollTop < bottom() - 6; }, { passive: true });
    const roller = y => { roll.scrollTop = y; set = roll.scrollTop; };
    function at(t) {
      let n = -1; while (n < rows.length - 1 && rows[n + 1].from <= t) n++;
      if (n !== shown) rows.forEach((r, i) => { r.e.classList.toggle('yet', i > n); if (i < n) r.said.forEach(w => { w.style.opacity = 1; }); });
      if (n >= 0) { const r = rows[n]; r.said.forEach((w, j) => { w.style.opacity = t >= r.from + r.long * j / r.said.length ? 1 : 0; }); }
      if (n !== shown && !mine) roller(bottom());
      shown = n;
      const o = out(clamp(t / .4)); term.style.clipPath = o < 1 ? `inset(${46 * (1 - o)}% -4px)` : ''; term.style.opacity = clamp(t / .12);
      state.textContent = t < END - .4 ? 'working' : 'waiting for you';
      const over = t >= END - .01; find.classList.toggle('on', over); if (over && step === 'ask') tell('Your agent asked you to do something.', 'Where?');
    }
    function tell(text, label) { if (says.textContent !== text) says.textContent = text; press.textContent = label; }

    // ---- what the visitor does. play: a short film of its own, over at once with Reduce Motion
    const play = (long, draw) => new Promise(done => {
      const me = ++moving, start = performance.now();
      const tick = now => { if (me !== moving) return; const t = calm.matches ? long : Math.max(0, (now - start) / 1000); draw(Math.min(t, long)); t < long ? requestAnimationFrame(tick) : done(); };
      tick(start);
    });
    const middle = () => clamp(roll.scrollTop + req.getBoundingClientRect().top - roll.getBoundingClientRect().top - (roll.clientHeight - req.offsetHeight) / 2, 0, bottom());
    async function seek() { const from = roll.scrollTop, to = middle(); mine = true; await play(Math.abs(to - from) < 4 ? 0 : .8, t => roller(from + (to - from) * inOut(clamp(t / .8)))); }
    function found() { if (step !== 'ask') return; step = 'found'; req.classList.add('lit'); tell('There it was, all along.', 'Try with Hook'); }
    const wide = () => tuck.offsetWidth + 60, slide = x => { tuck.style.translate = x ? `${x.toFixed(1)}px 0` : ''; tuck.style.visibility = x > 1 - wide() ? 'visible' : 'hidden'; };
    const veil = v => { const a = tuck.offsetWidth + 20 > told.getBoundingClientRect().left ? v : 1; told.style.opacity = find.style.opacity = a === 1 ? '' : a; find.style.pointerEvents = a < .5 ? 'none' : ''; };      // words that Hook would half cover go while it is there
    async function lift() {
      step = 'lifting'; const typed = [press, req].includes(document.activeElement), r = req.getBoundingClientRect(), v = roll.getBoundingClientRect();
      if (r.top < v.top || r.bottom > v.bottom) await seek();
      const o = el.getBoundingClientRect(), a = req.getBoundingClientRect(), from = [a.left - o.left, a.top - o.top]; slip.style.width = `${a.width}px`;
      el.classList.add('taken'); let x = -wide(); item.style.opacity = project.style.opacity = 0;
      await play(2.1, t => {
        x = -wide() * (1 - out(clamp((t - .1) / .65))); slide(x); veil(1 - clamp((t - .1) / .3));
        const o = el.getBoundingClientRect(), b = item.lastElementChild.getBoundingClientRect(), u = inOut(clamp((t - .45) / 1)), k = 1 + (b.width / a.width - 1) * u, land = clamp((t - 1.4) / .22);
        slip.style.visibility = t < 1.7 ? 'visible' : 'hidden'; slip.style.opacity = 1 - land;
        slip.style.transform = `translate(${(from[0] + (b.left - x - o.left - from[0]) * u).toFixed(1)}px,${(from[1] + (b.top - o.top - from[1]) * u - 70 * Math.sin(Math.PI * u) - 10 * out(clamp(t / .35)) * (1 - u)).toFixed(1)}px) scale(${k.toFixed(4)})`;
        none.style.opacity = 1 - clamp((t - 1.2) / .2); project.style.opacity = clamp((t - 1.25) / .15); item.style.opacity = land; item.style.transform = land < 1 ? `scale(${.94 + .06 * out(land)})` : '';
      });
      none.remove(); step = 'landed'; at0 = el.getBoundingClientRect().top; tell('It is in Hook now.', 'Open it'); if (typed) item.focus({ preventScroll: true });
    }
    const onward = () => { const to = document.getElementById('steps'); to.scrollIntoView({ behavior: calm.matches ? 'auto' : 'smooth' }); to.tabIndex = -1; to.focus({ preventScroll: true }); };
    async function open() {
      if (step === 'open') return onward(); if (step !== 'landed') return; step = 'opening';
      const n = document.documentElement.dataset.fish === 'off' ? 'ask-plain' : 'ask-new', i = new Image(); i.src = `img/app/${n}.webp`; i.className = 'open'; i.alt = 'The same request as an ask: Rotate the staging deploy key, with four steps';
      await i.decode().catch(() => {}); const r = item.getBoundingClientRect(), b = tuck.getBoundingClientRect(); shut.before(i);
      await play(.4, t => { const u = 1 - out(t / .4); i.style.clipPath = u ? `inset(${(r.top - b.top) * u}px ${8 * u}px ${Math.max(0, i.offsetHeight - r.bottom + b.top) * u}px ${60 * u}px)` : ''; });
      await play(.6, () => {}); step = 'open';
      onward();
    }
    // Hook goes back into the edge as one scrolls on, and comes out again on the way back
    const there = () => ['landed', 'opening', 'open'].includes(step);
    const follow = () => { if (!there()) return; const u = clamp((Math.abs(el.getBoundingClientRect().top - at0) - 40) / (innerHeight * .45)), v = u * u * (3 - 2 * u); slide(-wide() * v); veil(v); };
    const put = async away => { const old = step; if (away ? !there() : step !== 'away') return; step = 'moving'; await play(.35, t => { const u = away ? inOut(t / .35) : 1 - out(t / .35); slide(-wide() * u); veil(u); }); if (away) { step = 'away'; ahead = old; tell('Hook is at the edge of your screen.', 'Show it'); press.focus({ preventScroll: true }); } else { step = ahead === 'opening' ? 'open' : ahead; at0 = el.getBoundingClientRect().top; tell('It is in Hook now.', 'Open it'); } };
    addEventListener('scroll', follow, { passive: true }); addEventListener('resize', () => { if (there()) at0 = el.getBoundingClientRect().top; follow(); });
    addEventListener('keydown', e => { if (e.key === 'Escape' && there() && tuck.style.visibility === 'visible') put(true); });
    req.addEventListener('focus', () => { if (!req.matches(':focus-visible')) return; mine = true; el.dispatchEvent(new Event('hook-end')); roller(middle()); });      // reached with Tab: no waiting for the text
    req.addEventListener('pointerdown', () => { mine = true; });                               // a click while the text still runs must not lose its place
    req.addEventListener('click', () => step === 'ask' ? found() : step === 'found' ? lift() : step === 'away' && put(false));
    press.addEventListener('click', async () => { if (step === 'ask') { step = 'seeking'; await seek(); step = 'ask'; found(); } else if (step === 'found') lift(); else if (step === 'away') put(false); else open(); });
    item.addEventListener('click', e => { e.preventDefault(); open(); });
    shut.addEventListener('click', () => put(true));
    const here = () => { const r = term.getBoundingClientRect(); return Math.min(r.bottom, innerHeight) - Math.max(r.top, 0) > Math.min(r.height, innerHeight) * .6; };
    return { measure() {}, at, here, get END() { return END; }, get step() { return step; } };
  }

  // 4. Done: a bite, the reel, the fish out of the water, and from his hand into the bucket in Hook.
  function caught(el) {
    const panel = el.querySelector('.panel'), last = panel.querySelector('img'), lake = window.banks?.all.find(b => b.el.dataset.bank === 'pier');
    const tall = +last.getAttribute('height'), picture = n => { const i = new Image(760, tall); i.dataset.src = last.src.replace('fish-6', `fish-${n}`); i.alt = ''; panel.append(i); return i; };
    const [splash, away, ready] = [5, 2, 1].map(picture), done = make('i', 'press'), fish = make('canvas', 'flying');
    fish.ariaHidden = 'true'; panel.append(done); el.append(fish); el.classList.add('live');
    const PRESS = .4, FLY = 4.15, IN = 4.85, END = 7.1;
    let from = [0, 0], to = [0, 0], size = 2, flies = false;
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
      if (u > 0 && !flies) measure(); flies = u > 0;                                       // the camera may have gone on since the start: where is his hand now?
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
      return lake?.ready && lake.p > .44 && r.top < Math.max(innerHeight - r.height * .97, head + 40) && r.top > head - 60;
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
    el.addEventListener('pointerdown', () => playing === m && finish(m)); el.addEventListener('hook-end', () => finish(m));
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
