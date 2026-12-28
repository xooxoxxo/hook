// The way along the bank, between the sections: from the pier by day to the house, the market and home again at dawn.
// Scrolling moves the light and the camera. He goes at his own pace. Drawn in the pixels of the app's lake art;
// ground and far shore move at different speeds, the sky does not move. Without this script, and with Reduce Motion,
// each bank is one still picture.
(() => {
  const banks = [...document.querySelectorAll('[data-bank]')], calm = matchMedia('(prefers-reduced-motion: reduce)');
  if (!banks.length) return;

  // Everything in pixels of the art. The world is 3370 wide, the water starts in row 147.
  const CROWN = [1490, -178], SHORE = 147, ROWS = 302, SEAT = [1308, 170], STAND = [1336, 170], FLOAT = [1200, 215];
  const PATH = [[1336, 170], [1592, 170], [1680, 173], [1760, 180], [1840, 186], [1920, 190], [2000, 193], [2096, 194], [2180, 197], [2400, 198], [2500, 196], [2600, 194], [2700, 196]];
  // his poses on the sheet: x, y, width, height, where his feet or his seat are, then the rod's tip, hand, mouth or line
  const POSE = {"walk-00":[0,0,92,140,48,135],"walk-01":[93,0,92,140,48,135],"walk-02":[186,0,92,140,48,135],"walk-03":[279,0,92,140,48,135],"walk-04":[372,0,92,140,48,135],"walk-05":[465,0,92,140,48,135],"walk-06":[558,0,92,140,48,135],"walk-07":[651,0,92,140,48,135],"walk-08":[744,0,92,140,48,135],"walk-09":[837,0,92,140,48,135],"walk-10":[0,141,92,140,48,135],"walk-11":[93,141,92,140,48,135],"walk-12":[186,141,92,140,48,135],"walk-13":[279,141,92,140,48,135],"walk-14":[372,141,92,140,48,135],"walk-15":[465,141,92,140,48,135],"walk-right-00":[558,141,92,140,43,135],"walk-right-01":[651,141,92,140,43,135],"walk-right-02":[744,141,92,140,43,135],"walk-right-03":[837,141,92,140,43,135],"walk-right-04":[0,282,92,140,43,135],"walk-right-05":[93,282,92,140,43,135],"walk-right-06":[186,282,92,140,43,135],"walk-right-07":[279,282,92,140,43,135],"walk-right-08":[372,282,92,140,43,135],"walk-right-09":[465,282,92,140,43,135],"walk-right-10":[558,282,92,140,43,135],"walk-right-11":[651,282,92,140,43,135],"walk-right-12":[744,282,92,140,43,135],"walk-right-13":[837,282,92,140,43,135],"walk-right-14":[0,423,92,140,43,135],"walk-right-15":[93,423,92,140,43,135],"stand":[186,423,59,136,27,129],"stand-right":[246,423,59,136,31,129],"wait":[306,423,129,134,97,100,0,38],"blink":[436,423,129,134,97,100,0,38],"bite":[566,423,134,134,99,100,2,47],"reel":[701,423,153,131,106,98,2,22],"land":[855,423,83,134,47,128,11,37],"rise-0":[0,564,75,129,28,124],"rise-1":[76,564,77,129,38,122],"rise-2":[154,564,56,137,28,133],"stretch":[211,564,94,135,39,129],"mug-low":[306,564,66,135,30,129],"mug":[373,564,70,134,34,128],"landed-carp":[444,564,34,57,13,0,13,0],"water-carp-0":[479,564,47,16,23,7,23,0],"water-carp-1":[527,564,47,16,23,7,23,0],"shadow-feet":[575,564,52,9,25,4],"shadow-seat":[628,564,43,8,19,3]};
  const LIGHT = {
    day: { files: { near: 'near.webp', water: 'water.avif', far: 'far.avif' }, sky: [[0, 175, 219, 252], [20, 184, 223, 252], [60, 196, 231, 253], [147, 198, 232, 251]], near: 0, far: 0, high: '176,219,252', glint: '244,246,226' },
    sunset: { files: { water: 'sunset-water-*.avif', near: 'sunset-near-*.avif', far: 'sunset-far.avif', sky: 'sunset-sky.avif', road: 'sunset-road.webp' }, near: { west: 300, east: 1780 }, far: 0, road: [53, 149], high: '148,89,108', glint: '255,190,120' },
    night: { files: { crown: 'night-crown.avif', water: 'night-water-*.avif', near: 'night-near-*.avif', far: 'night-far.avif', sky: 'night-sky.avif', road: 'night-road.webp' }, near: { east: 1490, pond: 0 }, far: 0, road: [18, 149], high: '18,30,70', glint: '170,205,235' },
    dawn: { files: { crown: 'dawn-crown.avif', water: 'dawn-water-*.avif', near: 'dawn-near-*.avif', far: 'dawn-far.avif', sky: 'dawn-sky.avif' }, near: { east: 1490 }, far: 600, high: '118,132,191', glint: '232,232,250' },
  };
  // where the camera starts and ends for a window this wide, and where he walks
  const PLACE = {
    pier: { from: 'day', to: 'sunset', part: 'west', cam: w => { const end = SEAT[0] - Math.round(w * (w < 420 ? .6 : .44)); return [end - Math.min(220, w * .4), end]; } },
    market: { from: 'sunset', to: 'night', part: 'east', way: w => w < 420 ? [2420, 2776] : [2330, 2650], cam: w => w < 420 ? [2420 - w * .55, 2776 - w * .2] : [Math.max(1780, 2330 - w * .42), Math.min(3370 - w, 2650 - w * .5)] },
    pond: { from: 'night', to: 'night', part: 'pond', cam: w => [Math.max(0, 60 - w * .05), Math.min(1280 - w, 90)] },
    home: { from: 'night', to: 'dawn', part: 'east', way: () => [2440, 2104], cam: (w, him) => { const c = Math.max(1490, 2104 - him); return [c, c]; } },      // the camera stands still: the sign stands beside him
  };
  const FIREFLIES = [[176, 160], [268, 186], [352, 152], [452, 172], [548, 150], [640, 190], [742, 164], [1904, 200], [1970, 192], [2060, 178], [2276, 206], [2450, 150], [2520, 182], [2600, 160], [2658, 204], [2726, 198], [3090, 170], [3180, 188], [3260, 192]];

  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
  const soft = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
  const random = n => { const v = Math.sin(n * 12.9898) * 43758.5453; return v - Math.floor(v); };
  const files = {};
  const load = src => files[src] ||= (async () => { const i = new Image(); i.src = `img/lake/${src}`; await i.decode(); return i; })();
  const pathY = x => { let i = 0; while (i < PATH.length - 2 && x > PATH[i + 1][0]) i++; const [a, b] = [PATH[i], PATH[i + 1]]; return Math.round(mix(a[1], b[1], clamp((x - a[0]) / (b[0] - a[0])))); };

  function bank(el) {
    const place = PLACE[el.dataset.bank], canvas = el.querySelector('canvas'), g = canvas.getContext('2d'), back = document.createElement('canvas'), b = back.getContext('2d');
    const lights = [place.from, place.to], art = {};
    const me = { el, place, act: null, seen: false, ready: false, p: 0, x: null, way: 0, step: 0, since: 0 };
    let s = 2, w = 0, h = 0, top = 0, edge, loading;

    me.load = () => loading ||= Promise.all(lights.map(async name => {
      const L = LIGHT[name], a = art[name] = { ...L, near0: L.near[place.part] ?? L.near };
      await Promise.all([...Object.entries(L.files), ['man', `${name}-man.avif`]].filter(([k]) => (place.part !== 'pond' || k !== 'near' && k !== 'man') && (k !== 'crown' || el.matches('.home')))      // only the last bank is so high that one sees the willow's crown
        .map(async ([k, f]) => { a[k] = await load(f.replace('*', place.part)); }));
      if (L.sky) { const c = a.sky = document.createElement('canvas'), k = c.getContext('2d'); c.width = 1; c.height = SHORE;
        for (let y = 0; y < SHORE; y++) { let i = 0; while (i < 2 && y > L.sky[i + 1][0]) i++; const [m, n] = [L.sky[i], L.sky[i + 1]], t = clamp((y - m[0]) / (n[0] - m[0])); k.fillStyle = `rgb(${[1, 2, 3].map(c => Math.round(mix(m[c], n[c], t)))})`; k.fillRect(0, y, 1, 1); } }
      const c = a.haze = document.createElement('canvas'), k = c.getContext('2d'); c.width = 1; c.height = 30;      // the sky's top colour, thinning out downwards
      for (let y = 0; y < 30; y++) { k.fillStyle = `rgba(${L.high},${1 - soft(0, 30, y)})`; k.fillRect(0, y, 1, 1); }
    })).then(() => { me.ready = true; fit(); });

    function fit() {
      const css = getComputedStyle(el), dpr = devicePixelRatio || 1;
      s = Math.max(1, Math.round(parseFloat(css.getPropertyValue('--s')) * dpr)) / dpr;
      w = Math.ceil(el.clientWidth / s); h = Math.ceil(el.clientHeight / s); top = h - ROWS + (+css.getPropertyValue('--sink') || 14);
      for (const c of [canvas, back]) { c.width = w; c.height = h; }
      canvas.style.width = `${w * s}px`; canvas.style.height = `${h * s}px`;
      el.style.removeProperty('--him'); const sign = el.querySelector('.sign');
      me.cam = place.cam(w, sign && (parseFloat(getComputedStyle(el, '::before').left)) / s).map(Math.round);
      if (sign) el.style.setProperty('--him', `${(place.way()[1] - me.cam[1]) * s}px`);           // where he will really stand
      if (place.way) { place.walk = place.way(w); me.x ??= place.walk[0]; }                 // on a narrow screen he goes right up to the stall
      // the section above ends in mist of its own colour, the one below begins in ragged steps
      edge = document.createElement('canvas'); edge.width = w; edge.height = h;
      const k = edge.getContext('2d'), HIGH = sign ? 84 : Math.max(top + 60, 52);
      k.fillStyle = css.getPropertyValue('--above');
      for (let y = 0; y < HIGH; y++) for (let x = 0, n = 0; x < w; n++) {
        const run = 6 + Math.floor(random(y * 37 + n) * 22), drift = Math.sin(x / 61 + y / 9) * .05 + Math.sin(x / 23 - y / 17) * .035 + (random(y * 91 + n * 7) - .5) * .05;
        const v = Math.round(clamp(1 - soft(.4, 1, y / HIGH) + drift * (y > 4 ? 1 : 0)) * 9) / 9;
        k.globalAlpha = y < 3 ? 1 : v; k.fillRect(x, y, Math.min(run, w - x), 1); x += run;
      }
      k.globalAlpha = 1; k.fillStyle = css.getPropertyValue('--under');
      for (let y = 0; y < 22; y++) for (let x = 0, n = 0; x < w; n++) {
        const run = 8 + Math.floor(random(y * 53 + n * 3) * 26);
        if (random(y * 17 + n * 11) < (y / 21) ** 1.3) k.fillRect(x, h - 22 + y, Math.min(run, w - x), 1);
        x += run;
      }
      k.fillRect(0, h - 1, w, 1);
    }
    me.fit = fit;
    // for the catch: how large one pixel is, his fish on its own, and where on the screen his hand is
    Object.defineProperty(me, 'scale', { get: () => s });
    me.fish = c => { const p = POSE['landed-carp']; c.getContext('2d').drawImage(art[place.to].man, p[0], p[1], p[2], p[3], 0, 0, p[2], p[3]); };
    me.hand = () => { const r = canvas.getBoundingClientRect(), p = POSE.land; return [r.left + (STAND[0] - p[4] + p[6] - (me.now ?? me.cam[1])) * s, r.top + (top + STAND[1] - p[5] + p[7]) * s]; };

    // ---- one light
    function scene(k, L, night, cam, t) {
      const x = v => Math.round(v - cam), y = v => top + v;
      const put = (name, px, py) => { const p = POSE[name]; k.drawImage(L.man, p[0], p[1], p[2], p[3], x(px) - p[4], y(py) - p[5], p[2], p[3]); return p; };
      if (L.sky.width === 1) k.drawImage(L.sky, 0, 0, 1, SHORE, 0, top, w, SHORE); else k.drawImage(L.sky, 0, top);
      if (top > 0) { k.fillStyle = `rgb(${L.high})`; k.fillRect(0, 0, w, top); k.drawImage(L.haze, 0, top, w, 30); }                        // the sky goes on above the art, in one colour
      k.drawImage(L.far, L.far0 ?? LIGHT[L.name].far - Math.round(3 + .6 * cam), top);
      k.drawImage(L.water, x(L.near0), y(SHORE));
      if (L.road) k.drawImage(L.road, L.roadAt[0], y(L.roadAt[1]));
      for (let i = 0; i < 34; i++) {
        const wait = 4 + random(i * 9.1) * 6, beat = ((t + random(i * 5.7) * 10) % wait) / wait * 5;
        if (beat > 1.5) continue;
        const deep = random(i * 12.9) ** .8, long = Math.round((5 + (.3 + deep) * 13 * (.5 + random(i * 3.3))) * (beat < .3 || beat > 1.2 ? .4 : beat < .5 || beat > 1 ? .75 : 1));
        const gx = Math.round((((random(i * 78.2) * 1400 - cam) % (w + 60)) + w + 60) % (w + 60)) - 30;
        k.fillStyle = `rgba(${L.glint},.6)`; k.fillRect(gx - (long >> 1), y(SHORE + 8 + Math.round(deep * 130)), long, deep > .7 ? 2 : 1);
      }
      if (L.near !== 0 && L.near.width) k.drawImage(L.near, x(L.near0), y(0));
      if (L.crown?.width) k.drawImage(L.crown, x(CROWN[0]), y(CROWN[1]));
      if (place.part === 'pond') rings(k); else if (place.walk) walker(k, put, t); else angler(k, L, put, x, y, t);
      if (night) for (const [i, [fx, fy]] of FIREFLIES.entries()) {
        const glow = Math.max(0, Math.sin(t * (.7 + random(i) * .5) + i * 2.1)), px = x(fx + Math.sin(t * .31 + i * 4) * 14), py = y(fy + Math.sin(t * .43 + i) * 9);
        if (glow < .08) continue;
        k.fillStyle = `rgba(255,226,130,${.22 * glow})`; k.fillRect(px - 2, py - 1, 6, 4); k.fillRect(px - 1, py - 2, 4, 6);
        k.fillStyle = `rgba(255,244,190,${glow})`; k.fillRect(px, py, 2, 2);
      }
    }

    // ---- the pond: rings go out from the first post, and small ones answer from the posts they reach
    function rings(k) {
      const a = me.act; if (!a) return;
      const ring = (cx, cy, r, much) => { if (r < 2 || much <= .02) return; k.fillStyle = `rgba(214,232,250,${clamp(much)})`; const n = Math.max(60, Math.round(r * 5)); for (let i = 0; i < n; i++) { if (i % 19 > 13) continue; const v = i / n * 6.283, py = Math.floor(cy + r * .24 * Math.sin(v)); if (py > top + SHORE + 2) k.fillRect(Math.floor(cx + r * Math.cos(v)), py, 2, 1); } };
      const at = a.foot.map(f => [f[0] / s, f[1] / s]), r = a.r / s, far = Math.hypot(at[2][0] - at[0][0], at[2][1] - at[0][1]);
      for (const [n, d] of [0, 9, 22].entries()) ring(...at[0], r - d, (.85 - n * .22) * clamp(1.25 - r / far));
      a.hit.forEach((age, n) => { if (age > 0) for (const d of [0, 8]) ring(...at[n], age * 22 - d, .7 * (1 - age / 1.6)); });
    }

    // ---- him, on the way
    function walker(k, put, t) {
      const x = Math.round(me.x / 4) * 4, y = pathY(x);
      put('shadow-feet', x, y);
      if (me.step) return put(me.step > 0 ? `walk-right-${String(me.way % 16).padStart(2, '0')}` : `walk-${String(me.way % 16).padStart(2, '0')}`, x, y);
      const a = me.act;
      put(a === null ? (me.facing > 0 ? 'stand-right' : 'stand') : a < .5 ? 'stand' : a < 2 ? 'stretch' : a < 2.5 ? 'stand' : a < 3.1 || a > 4.6 && (a - 4.6) % 8 < 6.4 ? 'mug-low' : 'mug', x, y);
    }

    // ---- him, on the pier. act: seconds since the fish came
    function angler(k, L, put, x, y, t) {
      const a = me.act, gone = document.documentElement.dataset.fish === 'off';
      const line = (from, to, slack) => { k.fillStyle = 'rgba(238,242,228,.62)'; for (let i = from[1]; i < to[1]; i++) { const v = (i - from[1]) / (to[1] - from[1]); k.fillRect(Math.round(mix(from[0], to[0], v) - slack * Math.sin(Math.PI * v)), i, 1, 1); } };
      const ring = (cx, cy, r, much) => { k.fillStyle = `rgba(238,242,228,${clamp(much)})`; for (let i = 0; i < 90; i++) if (i % 18 < 13) k.fillRect(Math.floor(cx + r * Math.cos(i / 14.32)), Math.floor(cy + r * .24 * Math.sin(i / 14.32)), 1, 1); };
      const splash = (cx, cy, age) => { k.fillStyle = 'rgba(244,246,226,.9)'; for (let i = 0; i < 12; i++) { const u = (random(i * 3.1) - .5) * 34, v = 26 + random(i * 7.7) * 30, py = v * age - 70 * age * age; if (py > -1) k.fillRect(Math.round(cx + u * age * 1.6), Math.round(cy - py), 1, 2); } };
      const tip = name => { const p = POSE[name]; return [x(SEAT[0]) - p[4] + p[6], y(SEAT[1]) - p[5] + p[7]]; };
      const fx = x(FLOAT[0]), fy = y(FLOAT[1]);
      if (a !== null && a >= 3.55) {                                                      // up on his feet, the fish in his hand
        const n = a < 3.65 || a > 6.85 ? 0 : a < 3.75 || a > 6.7 ? 1 : a < 3.85 || a > 6.55 ? 2 : 3;
        put('shadow-feet', ...STAND);
        const p = put(['rise-0', 'rise-1', 'rise-2', 'land'][n], SEAT[0] + [8, 16, 24, 28][n], STAND[1]);
        const L0 = POSE.land, hand = [STAND[0] - L0[4] + L0[6], STAND[1] - L0[5] + L0[7]], v = soft(3.45, 3.85, a), lift = Math.sin(Math.PI * v) * 16;
        if (!gone && a < 4.15) put('landed-carp', Math.round(mix(1204, hand[0], v)), Math.round(mix(116, hand[1], v) - lift));
        const age = a - 3.05; for (const r of [age * 26, age * 26 - 9]) if (r > 2 && r < 60) ring(x(1218), fy, r, .5 * (1 - r / 60));
        return;
      }
      put('shadow-seat', ...SEAT);
      if (a !== null && a >= 1.75) {                                                       // the fish comes in
        put('reel', ...SEAT);
        const from = tip('reel');
        if (a < 3.05) {
          const v = soft(1.75, 3.05, a), at = Math.round(mix(1096, 1218, v) + Math.sin(a * 9) * 3), p = POSE['water-carp-0'];
          line(from, [x(at), fy - 5], 0); put(`water-carp-${Math.floor(a * 8) % 2}`, at, FLOAT[1]);
          for (const r of [8, 16]) ring(x(at), fy + 2, r + a * 9 % 8, .5 * (1 - r / 34));
          if (a > 1.75) splash(x(at), fy, a * 1.6 % .75);
        } else {
          const v = 1 - (1 - clamp((a - 3.05) / .4)) ** 2, mouth = Math.round(mix(212, 116, v)), fishX = Math.round(mix(1218, 1204, v));
          line(from, [x(fishX), y(mouth)], 0); put('landed-carp', fishX, mouth);
          splash(x(1218), fy, a - 3.05); for (const r of [(a - 3.05) * 26 + 4, (a - 3.05) * 26 + 13]) ring(x(1218), fy, r, .8 * (1 - r / 60));
          if (mouth + 57 > 215) { const over = mouth + 57 - 215; k.drawImage(L.water, 1190 - L.near0, 215 - SHORE, 60, over, x(1190), fy, 60, over); }     // still half in the water
        }
        return;
      }
      const hooked = a !== null && a > .95, pose = hooked ? 'bite' : (t + 1) % 5.3 < .14 ? 'blink' : 'wait';
      put(pose, ...SEAT);
      const from = tip(pose), bob = Math.round(Math.sin(t * 1.5) * .9);
      if (gone) return;
      line(from, [fx, hooked ? fy : fy + bob - 6], hooked ? 0 : 5);
      for (const r of hooked ? [t * 9 % 8 + 5, t * 9 % 8 + 13, t * 9 % 8 + 21] : [6 + t * 4 % 16]) ring(fx, fy + 1, r, (hooked ? .8 : .5) * (1 - r / 32));
      if (hooked) splash(fx, fy, (a - .95) % .75);
      else ['...p...', '...p...', '..lrr..', '.llrrd.', '.lrrrd.', '.ppppp.', '..ppp..'].forEach((row, j) => [...row].forEach((c, i) => { if (c !== '.') { k.fillStyle = { p: '#faf0e1', l: '#f06e56', r: '#d64236', d: '#a82c2c' }[c]; k.fillRect(fx - 3 + i, fy + bob - 6 + j, 1, 1); } }));
    }

    // ---- one frame
    me.draw = t => {
      const [A, B] = lights.map(n => art[n]), light = soft(.3, .62, me.p), cam = me.now = Math.round(mix(...me.cam, soft(.12, .72, me.p)));
      for (const n of lights) { art[n].name = n; art[n].roadAt = LIGHT[n].road; }
      if (light < 1 && A !== B) scene(g, A, lights[0] === 'night', cam, t);
      if (light > 0 || A === B) {
        const whole = light === 1 || A === B, k = whole ? g : b; scene(k, B, lights[1] === 'night', cam, t);
        if (!whole) { g.globalAlpha = light; g.drawImage(back, 0, 0); g.globalAlpha = 1; }
      }
      g.drawImage(edge, 0, 0);
    };

    // how far this bank has been passed: 0 when it comes in from below, 1 when it leaves at the top
    me.wants = () => { const r = el.getBoundingClientRect(), last = el.matches('.home'); return last ? .82 * clamp((innerHeight - r.top) / r.height) : clamp((innerHeight - r.top) / (innerHeight + r.height)); };      // the page ends with the last one in full view
    me.move = dt => {                                                                      // true while something is on its way
      const want = me.wants(), gap = want - me.p;
      me.p = Math.abs(gap) < .0006 ? want : me.p + gap * (1 - Math.exp(-dt * 11));
      if (!place.walk) return me.p !== want;
      const goal = mix(...place.walk, soft(.22, el.dataset.bank === 'home' ? .5 : .66, me.p)), far = goal - me.x;
      if (me.step || Math.abs(far) > 14) {
        const pace = Math.min(108, 46 + Math.abs(far) * .5);
        me.since += dt * pace;
        me.step = Math.abs(far) < 4 ? 0 : Math.sign(far);
        if (me.step) { me.facing = me.step; me.act = null; }
        while (me.since >= 4) { me.since -= 4; if (me.step) { me.x += me.step * Math.min(4, Math.abs(goal - me.x)); me.way++; } }
      }
      if (!me.step && Math.abs(far) <= 14 && el.dataset.bank === 'home' && me.p >= .5) me.act = (me.act ?? 0) + dt; else if (el.dataset.bank === 'home' && !me.step && me.act !== null && me.p < .3) me.act = null;
      return me.p !== want || !!me.step || (el.dataset.bank === 'home' && me.act !== null && me.act < 4.7);
    };
    return me;
  }

  // ---- all of them: only what is on screen is drawn, and nothing in a hidden tab
  const still = el => el.insertAdjacentHTML('afterbegin', el.querySelector('noscript').textContent);
  const all = banks.map(bank);
  function rest(m) {                                                                      // the end of this bank as one picture
    m.p = .82; m.x = m.place.walk?.[1]; m.step = 0; m.facing = 1; m.act = { pier: 4.05, home: 4 }[m.el.dataset.bank] ?? null; m.draw(0);
  }
  if (calm.matches) {
    addEventListener('hook-fish', () => all.forEach(m => m.ready && rest(m)));
    const later = new IntersectionObserver(list => list.forEach(e => { if (!e.isIntersecting) return; later.unobserve(e.target); const m = all.find(m => m.el === e.target); m.load().then(() => { m.el.classList.add('drawn'); rest(m); addEventListener('resize', () => { m.fit(); rest(m); }); }, () => still(m.el)); }), { rootMargin: '1400px 0px' });
    return all.forEach(m => later.observe(m.el));
  }
  let running = 0, before = 0, held = false, busy = null, moved = false;
  const tell = () => dispatchEvent(new Event('hook-bank'));                                // a bank is ready, or has come to rest
  function tick() {
    running = 0;
    const live = all.filter(m => m.seen && m.ready && (!busy || busy.includes(m.el)));
    if (held || document.hidden || !live.length) return;
    if (calm.matches) return live.forEach(rest);                                          // Reduce Motion was turned on
    const now = performance.now() / 1000, dt = Math.min(.1, now - before); before = now;
    const off = document.documentElement.dataset.fish === 'off';
    let moving = false;
    for (const m of live) { moving = m.move(dt) || moving; m.draw(off ? 0 : now); }
    if (moved && !moving) tell();
    moved = moving; moving ||= !!busy;
    running = moving ? requestAnimationFrame(tick) : off ? 0 : -setTimeout(() => { running = requestAnimationFrame(tick); }, 80);
  }
  const wake = () => { if (running < 0) { clearTimeout(-running); running = 0; } if (!running) { before = performance.now() / 1000; running = requestAnimationFrame(tick); } };
  const once = m => { if (!held) calm.matches ? rest(m) : m.draw(document.documentElement.dataset.fish === 'off' ? 0 : performance.now() / 1000); };      // so that it is never empty while a moment plays elsewhere
  const near = new IntersectionObserver(list => list.forEach(e => { if (!e.isIntersecting) return; const m = all.find(m => m.el === e.target); near.unobserve(m.el); m.load().then(() => { m.el.classList.add('drawn'); m.p = m.wants(); once(m); wake(); tell(); }, () => { m.failed = true; still(m.el); tell(); }); }), { rootMargin: '1400px 0px' });
  const seen = new IntersectionObserver(list => { list.forEach(e => { all.find(m => m.el === e.target).seen = e.isIntersecting; }); wake(); });
  for (const m of all) { near.observe(m.el); seen.observe(m.el); }
  addEventListener('scroll', wake, { passive: true });
  addEventListener('resize', () => { all.forEach(m => { if (m.ready) { m.fit(); once(m); } }); wake(); });
  calm.addEventListener('change', () => { if (!calm.matches) all.forEach(m => { m.act = null; }); wake(); });
  document.addEventListener('visibilitychange', wake);
  addEventListener('hook-moment', e => { busy = e.detail || null; wake(); });
  addEventListener('hook-fish', wake);
  window.banks = { all, wake, rest, hold() { held = true; } };
})();
