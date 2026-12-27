// RefactorIA Live. The scene is the state of the conversation:
//   beard  = identity: always there, moved by the wind. It breathes: slower and
//            deeper while the agent works, and one long breath after a compaction;
//   graph  = the context: its size is the tokens held, its shape how full the
//            window is; a compaction folds it into its root and rebuilds it clean;
//   wind   = the work: one wind moves the beard, the dust and the motes of light
//            it carries off the beard; it picks up while tokens come in;
//   spark  = the one amber accent (DS: about 2% of any piece);
//   motto  = the signature, typed once.
// DS rules: violet-black and quiet, nothing bounces or spins, light carries the feedback.
// Engine note: translucent paths that overlap show their bounding boxes in the app,
// so the beard is one path, the edges are one path, and everything else is
// rects, circles and glows.
const DEMO = false;   // install.sh --demo builds a copy with true: it plays every state in 60 s
const VIOLET = '#7127ff', VLIGHT = '#a477ff', LAV = '#c7a6ff', SPARK = '#ffb547', INK = '#f2effa';
const MOTTO = '> Modernize with engineering judgment. No hype.', ACCENT_AT = 40;
const expo = k => k >= 1 ? 1 : 1 - Math.pow(2, -10 * k);

// The beard mark, flattened from refactoria-mark-light.svg (height 1, width .777).
const BEARD = [0.0562,0.0208,0.0432,0.0484,0.0337,0.0853,0.0329,0.1195,0.0389,0.1561,0.0306,0.1499,0.0118,0.1305,0.0149,0.1617,0.0204,0.182,0.0288,0.2025,0.0458,0.2335,0.0159,0.2245,0.0155,0.2266,0.023,0.2424,0.0385,0.2627,0.067,0.2862,0.0482,0.3097,0.0375,0.3281,0.0295,0.3473,0.0235,0.3753,0.024,0.406,0.0325,0.4438,0.0447,0.4029,0.0568,0.3787,0.0617,0.3728,0.0506,0.4893,0.038,0.531,0.0494,0.5238,0.0716,0.5053,0.0649,0.5414,0.0642,0.5698,0.0669,0.5958,0.0776,0.6247,0.0831,0.5963,0.0902,0.5788,0.0963,0.5696,0.1083,0.6514,0.1109,0.717,0.1165,0.7419,0.1185,0.7469,0.1296,0.717,0.1405,0.6977,0.1513,0.7874,0.151,0.8109,0.1475,0.8279,0.1616,0.8195,0.1718,0.8095,0.1815,0.7977,0.1935,0.7775,0.1955,0.8157,0.198,0.8327,0.2018,0.8474,0.2097,0.8653,0.2133,0.8482,0.2165,0.8413,0.2221,0.8693,0.2325,0.8871,0.2361,0.8576,0.2465,0.8325,0.2518,0.8666,0.2563,0.8811,0.2624,0.8948,0.2754,0.9142,0.2899,0.929,0.2967,0.9337,0.293,0.904,0.305,0.9205,0.3156,0.9316,0.37,0.9724,0.3824,0.9873,0.3911,0.9799,0.4033,0.9656,0.4169,0.9415,0.4146,0.9649,0.4337,0.944,0.4257,0.9707,0.4335,0.9655,0.4447,0.9546,0.4563,0.9397,0.4703,0.9125,0.4717,0.9246,0.4689,0.9485,0.4769,0.9431,0.4886,0.9312,0.5014,0.9145,0.5121,0.8963,0.5202,0.8775,0.5267,0.8539,0.5317,0.8794,0.5293,0.9071,0.5422,0.8918,0.5492,0.8764,0.5535,0.8612,0.5554,0.866,0.5561,0.8865,0.5648,0.8723,0.5749,0.844,0.5788,0.8181,0.5803,0.7838,0.596,0.8129,0.6048,0.8463,0.6124,0.823,0.6155,0.7915,0.6234,0.8217,0.6334,0.7936,0.6398,0.7585,0.6405,0.6978,0.6726,0.7468,0.6847,0.6343,0.685,0.6126,0.6822,0.5691,0.6939,0.5915,0.7039,0.6237,0.7094,0.6035,0.7121,0.5824,0.7128,0.5482,0.7101,0.5131,0.7306,0.5266,0.7402,0.5306,0.728,0.4877,0.7215,0.4057,0.7167,0.3731,0.7254,0.3871,0.7353,0.41,0.7444,0.4439,0.7515,0.409,0.7538,0.3752,0.7494,0.3456,0.7382,0.3194,0.711,0.2862,0.7394,0.2629,0.7549,0.2426,0.7625,0.2265,0.7622,0.2244,0.7322,0.2336,0.7506,0.1997,0.7589,0.1768,0.7635,0.1569,0.765,0.1305,0.7394,0.1567,0.7453,0.1183,0.7451,0.0953,0.7428,0.0775,0.7339,0.0456,0.716,0.0115,0.7126,0.0642,0.7024,0.1009,0.6855,0.1348,0.655,0.1742,0.6672,0.1745,0.6824,0.1723,0.6693,0.1911,0.6561,0.2052,0.6419,0.2175,0.6228,0.2305,0.6347,0.2337,0.6595,0.2338,0.6407,0.2483,0.625,0.2571,0.5957,0.2656,0.6197,0.2811,0.6192,0.2822,0.5775,0.283,0.5503,0.2772,0.5215,0.2637,0.4673,0.2286,0.445,0.2195,0.4319,0.2181,0.4121,0.2217,0.3887,0.2347,0.3749,0.2254,0.3647,0.2212,0.3435,0.2182,0.331,0.22,0.318,0.2248,0.2505,0.2673,0.23,0.2764,0.2075,0.2822,0.1596,0.2827,0.1589,0.2815,0.1828,0.2654,0.1623,0.2602,0.1496,0.255,0.1374,0.2481,0.1195,0.2345,0.1463,0.2331,0.1573,0.2308,0.1365,0.2177,0.1236,0.2069,0.1118,0.1945,0.0965,0.1732,0.124,0.1742,0.1002,0.1454,0.081,0.1115,0.0713,0.0844,0.0652,0.0558,0.062,0.012];
const GAP = [0.3993,0.3233,0.4257,0.3444,0.4548,0.3572,0.457,0.3574,0.4513,0.3444,0.4906,0.362,0.5122,0.3691,0.534,0.3736,0.5705,0.3766,0.534,0.3896,0.5035,0.395,0.4837,0.3953,0.4648,0.393,0.4465,0.388,0.4194,0.3752,0.4073,0.367,0.3887,0.3502,0.3685,0.3693,0.3525,0.3796,0.3347,0.3877,0.3158,0.3931,0.3015,0.395,0.2682,0.3941,0.242,0.3889,0.2065,0.3762,0.24,0.3743,0.2642,0.3696,0.2871,0.3624,0.3269,0.3445,0.3202,0.358,0.3229,0.3574,0.3538,0.3437,0.3699,0.3316,0.3888,0.3131];

// One outline for the whole mark: the moustache gap is joined to the contour by a
// slit, so the beard is a single path. Overlapping translucent paths show their
// bounding boxes in the app, so nothing else is drawn as a path over it.
const MARK = (() => {
  const area = p => { let a = 0; for (let i = 0, n = p.length; i < n; i += 2) a += p[i] * p[(i + 3) % n] - p[(i + 2) % n] * p[i + 1]; return a; };
  let gap = GAP;
  if (area(BEARD) * area(GAP) > 0) { gap = []; for (let i = GAP.length - 2; i >= 0; i -= 2) gap.push(GAP[i], GAP[i + 1]); }
  let bi = 0, gi = 0, bd = 9;
  for (let i = 0; i < BEARD.length; i += 2) for (let j = 0; j < gap.length; j += 2) {
    const dx = BEARD[i] - gap[j], dy = BEARD[i + 1] - gap[j + 1], d = dx * dx + dy * dy;
    if (d < bd) { bd = d; bi = i; gi = j; }
  }
  return BEARD.slice(0, bi + 2).concat(gap.slice(gi), gap.slice(0, gi + 2), BEARD.slice(bi));
})();

// How much the wind moves each point of the mark: more the lower and the further
// out it is; the moustache line stays put.
const sway = y => { const low = smoothstep(.34, 1, y); return low * low + (y < .34 ? smoothstep(.3, 0, y) * .45 : 0); };
const MARK_SWAY = [];
for (let i = 0; i < MARK.length; i += 2) MARK_SWAY.push(sway(MARK[i + 1]));

// The graph, laid out clean: layers fanning up from one root at the bottom left,
// over the sidebar and the empty margin beside the conversation.
const LAYERS = [1, 2, 3, 4, 5, 6, 7, 8, 8, 8], NODES = [];
for (let l = 0, first = 0; l < LAYERS.length; first += LAYERS[l], l++) {
  for (let k = 0; k < LAYERS[l]; k++) {
    const i = NODES.length, u = .14 + .005 * l + (LAYERS[l] > 1 ? (k / (LAYERS[l] - 1) - .5) * .04 * (LAYERS[l] - 1) : 0) + .012 * (hash(i, 1) - .5);
    let parent = -1, best = 9;
    for (let j = first - (l ? LAYERS[l - 1] : 0); j < first; j++) {
      const d = Math.abs(NODES[j].u - u);
      if (d < best) { best = d; parent = j; }
    }
    NODES.push({
      u, v: .92 - l * .088 + .012 * (hash(i, 2) - .5), layer: l, parent,
      // a second, far link: it only shows past half the context, and it crosses the others
      far: Math.floor(hash(i, 3) * i * .7), farAt: .5 + .4 * hash(i, 4),
      r: 1.3 + 1.6 * hash(i, 5), ph: hash(i, 6) * 100, x: 0, y: 0, a: 0, lit: 0, seen: -99,
    });
  }
}
const NN = NODES.length;

// What the scene reads: the app's state, or a 60 s loop of every state.
// Calm until 4 s, filling to 18 s, at the limit to 40 s, compacting to 46 s, refactored after.
const demoContext = c => c < 4 ? .1 : c < 18 ? lerp(.1, .94, (c - 4) / 14) : c < 46 ? .94 : .12;
function appState(g, t) {
  if (!DEMO) return g.app;
  const c = t % 60;
  return {
    context: demoContext(c), tokens: demoContext(c) * 200000, window: 200000,
    compacting: c >= 40 && c < 46,
    compactions: Math.floor(t / 60) + (c >= 46 ? 1 : 0),
  };
}

let last = -1, ctx = .15, size = .15, gather = 0, rebuilt = -99;
let seenC = 0, compAt = -99;
let cur = 0, nxt = 0, prog = 0, hops = 0;
let windX = 0, pulseT = 0, act = 0, lastTok = null;   // wind travelled, pulse clock, activity
let breathT = 0, focus = 0;                           // breath phase, how absorbed in the work

// Points on the lower beard where motes of light come loose.
const TIPS = [];
for (let i = 0; i < BEARD.length; i += 2) if (BEARD[i + 1] > .6 && (i / 2) % 5 === 0) TIPS.push(BEARD[i], BEARD[i + 1]);
const ND = 90, NM = 16;


// The spark's next stop: one of the three nearest shown nodes it hasn't just visited.
function pickNext(from, t) {
  const a = NODES[from], best = [-1, -1, -1], bd = [1e12, 1e12, 1e12];
  for (let i = 0; i < NN; i++) {
    const b = NODES[i];
    if (i === from || b.a < .5 || t - b.seen < 8) continue;
    const dx = a.x - b.x, dy = a.y - b.y, d = dx * dx + dy * dy;
    for (let k = 0; k < 3; k++) if (d < bd[k]) {
      for (let m = 2; m > k; m--) { bd[m] = bd[m - 1]; best[m] = best[m - 1]; }
      bd[k] = d; best[k] = i; break;
    }
  }
  const pick = best[Math.floor(hash(hops, 7) * 3)];
  return pick >= 0 ? pick : best[0] >= 0 ? best[0] : from ? NODES[from].parent : 1;
}

// Adds the link from a toward b to the one path that holds every edge; `k` is how
// much of it is drawn, so links grow out instead of fading in.
function edge(p, a, b, bend, k) {
  if (k < .03) return;
  const ex = lerp(a.x, b.x, k), ey = lerp(a.y, b.y, k), dx = a.x - ex, dy = a.y - ey;
  p.moveTo(a.x, a.y).quadTo((a.x + ex) / 2 + dy * bend, (a.y + ey) / 2 - dx * bend, ex, ey);
}

SCENES['refactoria-live'] = {
  draw(g, t) {
    const W = g.width, H = g.height, A = appState(g, t);
    const raw = t - last, jump = last < 0 || raw < 0 || raw > 1, dt = clamp(raw, 0, .1); last = t;
    const ease = r => jump ? 1 : 1 - Math.exp(-r * dt);     // frame-rate independent; snaps after a gap

    // ---------- state
    ctx = lerp(ctx, A.context == null ? .15 : A.context, ease(1.5));
    // How much there is, apart from how full the window is: a 1M window at 11%
    // already holds 110k tokens, and the graph should show that.
    size = lerp(size, A.tokens == null ? ctx : Math.max(ctx, 1 - Math.exp(-A.tokens / 150000)), ease(1.5));
    // Activity: tokens coming in mean the agent is working; it fades in a few seconds.
    if (A.tokens != null && lastTok != null && A.tokens > lastTok && !jump) act = Math.min(1, act + .5);
    lastTok = A.tokens;
    act *= Math.exp(-dt / 5);
    if (A.compacting) compAt = t;
    if (A.compactions !== seenC) {
      // Only a compaction seen running counts: a tab switch also changes the count.
      if (A.compactions === seenC + 1 && t - compAt < 5) rebuilt = t;
      seenC = A.compactions;
    }
    gather = lerp(gather, A.compacting ? 1 : 0, ease(2));
    const since = t - rebuilt, s2 = since - 1.4;
    // the reward (glow-lg): it reaches the beard after the wave, rises in a second and fades
    const glowUp = s2 > 0 && s2 < 12 ? smoothstep(0, 1.2, s2) * Math.exp(-s2 * .45) * 1.6 : 0;

    // One wind for everything: slow gusts, stronger while the agent works, still while compacting.
    const gust = (.6 + .4 * noise(t * .11, 3)) * (1 - .7 * gather) + .35 * act;
    if (jump) { windX = t; pulseT = t; }
    windX += dt * (.5 + gust);
    pulseT += dt * (1 + 1.5 * act);
    // The breath: a 5 s cycle at rest; absorbed in work it slows to 9 s and deepens.
    // After a compaction it lets out one long breath with the glow.
    focus = lerp(focus, act > .15 ? 1 : 0, ease(.4));
    breathT += dt * lerp(1.25, .7, focus);
    const breath = Math.sin(breathT), deep = .005 + .005 * focus + .008 * Math.min(1, glowUp);

    const bh = Math.min(H * .58, W * .46), bx = W * .82 - bh * .3885, by = H * .5 - bh * .5;
    const cx = W * .82, cy = H * .5, rx = W * NODES[0].u, ry = H * NODES[0].v;

    // ---------- light
    g.glow(W * (.1 + .04 * noise(1, t * .03)), H * (.3 + .06 * noise(2, t * .025)), Math.max(W, H) * .32, VIOLET, .1 + .07 * ctx);
    g.glow(cx + W * .03 * noise(3, t * .03), cy + bh * .2 * Math.sin(t * .12), bh * .75, VIOLET, .14 + (.03 + .03 * focus) * breath + .2 * gather);
    if (glowUp > .01) g.glow(cx, cy, bh * .8, VIOLET, .3 * glowUp);
    if (since > 0 && since < 2.6) {                          // the refactor's wave: light from the root to the beard
      const k = since / 2.6, e = k * k * (3 - 2 * k);
      g.glow(lerp(rx, cx, e), lerp(ry, cy, e), H * .3, VLIGHT, .16 * Math.sin(k * Math.PI));
    }

    // ---------- dust: three depths of braille-sized dots on the wind
    const spanX = W + 40;
    for (let i = 0; i < ND; i++) {
      const d = hash(i, 21), sz = 1 + 1.8 * d;
      const x = W + 20 - (hash(i, 22) * spanX + windX * (8 + 40 * d)) % spanX;
      const y = (hash(i, 23) * H + 14 * Math.sin(t * (.04 + .05 * hash(i, 24)) + i * 1.7) + windX * (1 + 3 * d)) % H;
      const a = (.07 + .2 * d) * (.6 + .4 * Math.sin(t * (.3 + hash(i, 24)) + i));
      g.rect(x, y, sz, sz, i % 45 === 7 ? SPARK : d > .6 ? LAV : VLIGHT, a, sz / 2);
    }

    // ---------- the beard, leaning with the wind
    const amp = bh * .028 * gust, lean = (gust - .6) * 1.4;
    const wind = (x, y) => amp * (noise(x * 3 + t * .35, y * 2.2 - t * .22) * 1.3 + .5 * Math.sin(t * .5 + y * 3) - lean);
    // breathing swells the mark from the moustache line: mostly down, a little wide
    const sx = bh * (1 + deep * .5 * breath), sy = bh * (1 + deep * breath), ox = bx + .3885 * (bh - sx), oy = by + .34 * (bh - sy);
    const mark = g.path();
    for (let i = 0; i < MARK.length; i += 2) {
      const x = MARK[i], y = MARK[i + 1], k = MARK_SWAY[i >> 1];
      const px = ox + x * sx + (k > 0 ? k * wind(x, y) : 0), py = oy + y * sy;
      i ? mark.lineTo(px, py) : mark.moveTo(px, py);
    }
    mark.close().fillGradient(180, '#e1cfff', VIOLET, .4 + .1 * ctx + .1 * glowUp);

    // motes: specks of light the wind takes off the beard and carries toward the graph
    const nt = TIPS.length / 2;
    for (let i = 0; i < NM; i++) {
      const per = 7 + 6 * hash(i, 31), u = t / per + hash(i, 32), k = u - Math.floor(u);
      const tip = Math.floor(hash(i, Math.floor(u)) * nt) * 2, tx = TIPS[tip], ty = TIPS[tip + 1];
      const far = W * (.14 + .2 * hash(i, 33)) * k * (.5 + gust);
      const x = ox + tx * sx + sway(ty) * wind(tx, ty) - far;
      const y = oy + ty * sy + 30 * k * k + 18 * noise(i * 7, t * .3) * k;
      g.circle(x, y, 1 + .8 * hash(i, 34), INK, .4 * Math.sin(Math.min(1, k * 1.15) * Math.PI) * (1 - gather));
    }

    // ---------- the graph. Its size follows the tokens held. How full the window
    // is sets its shape: a clean tree up to half, tangling from there, restless
    // and lighting amber where the spark lands past 80%. A compaction folds it
    // into its root; then it grows back layer by layer.
    const shown = .1 + .9 * size, mess = smoothstep(.5, .95, ctx), hot = smoothstep(.8, .92, ctx), fold = gather * .88;
    for (let i = 0; i < NN; i++) {
      const n = NODES[i], was = n.a;
      const grow = smoothstep(0, .3, since - n.layer * .14);
      n.a = smoothstep(0, .05, shown - i / NN) * grow * (i ? 1 - .6 * gather : 1);
      if (was < .5 && n.a >= .5 && !jump) n.lit = 1;                           // a node comes into focus
      n.x = lerp(W * n.u + (5 + 50 * mess) * noise(n.ph, t * .04) + 5 * hot * noise(n.ph, t * .7), rx, i ? fold : 0);
      n.y = lerp(H * n.v + (5 + 40 * mess) * noise(n.ph + 7, t * .04) + 5 * hot * noise(n.ph + 7, t * .7), ry, i ? fold : 0);
      n.lit *= Math.exp(-dt * 2.2);
    }
    // the root is the session: it breathes, brightens with work, and holds everything while compacting
    g.glow(NODES[0].x, NODES[0].y, 26 + 30 * gather, VIOLET, .2 + .06 * Math.sin(t * .8) + .2 * act + .3 * gather);
    const links = g.path();
    for (let i = 1; i < NN; i++) {
      const n = NODES[i];
      if (n.a < .01) continue;
      const p = NODES[n.parent];
      edge(links, p, n, -.1, n.a);
      if (n.far !== n.parent) edge(links, n, NODES[n.far], .22, n.a * NODES[n.far].a * smoothstep(n.farAt, n.farAt + .12, ctx));
      if (hash(i, 8) < .3 + .4 * ctx + .3 * act) {                             // a data pulse toward the root
        const k = (pulseT * (.2 + .2 * hash(i, 9)) + hash(i, 10)) % 1;
        g.circle(lerp(n.x, p.x, k), lerp(n.y, p.y, k), 1.5, LAV, .6 * n.a * Math.sin(k * Math.PI));
      }
    }
    links.stroke(VLIGHT, .26 * (1 - .5 * gather), 1);
    for (let i = 0; i < NN; i++) {
      const n = NODES[i];
      if (n.a < .01) continue;
      const r = i ? n.r : 3.4;
      if (n.lit > .3) g.glow(n.x, n.y, 12, hot > .5 ? SPARK : VLIGHT, .3 * n.lit * n.a);
      g.circle(n.x, n.y, r + 3, VIOLET, (.16 + .4 * n.lit) * n.a);
      g.circle(n.x, n.y, r, n.lit > .2 ? (hot > .5 ? SPARK : INK) : LAV, (.5 + .5 * n.lit) * n.a);
    }

    // ---------- the spark: hops between neighbours, quicker as the context fills
    prog += dt / (3 - 1.4 * ctx) * (1 + .6 * act);
    if (prog >= 1 || NODES[nxt].a < .3) {
      prog = 0; hops++;
      if (NODES[nxt].a >= .3) cur = nxt; else if (NODES[cur].a < .3) cur = 0;
      NODES[cur].seen = t;
      nxt = pickNext(cur, t);
    }
    const a = NODES[cur], b = NODES[nxt], e = expo(prog * 1.6), sa = 1 - .8 * gather;
    if (prog > .55) b.lit = Math.max(b.lit, 1);
    g.glow(lerp(a.x, b.x, e), lerp(a.y, b.y, e), 18, SPARK, .4 * sa);
    g.circle(lerp(a.x, b.x, e), lerp(a.y, b.y, e), 2, SPARK, sa);

    // ---------- the motto: typed once, then only the amber cursor blinks
    const sz = Math.max(11, Math.min(13, W / 100)), cw = sz * .6;
    const n = Math.floor(clamp((t - 1) / 3.2, 0, 1) * MOTTO.length), mx = W * .04, my = H * .965;
    if (n > 0) {
      const head = MOTTO.slice(0, Math.min(n, ACCENT_AT));
      g.text(mx + head.length * cw / 2, my, head, INK, .45, sz);
      if (n > ACCENT_AT) {
        const tail = MOTTO.slice(ACCENT_AT, n);
        g.text(mx + ACCENT_AT * cw + tail.length * cw / 2, my, tail, VLIGHT, .85, sz);
      }
    }
    if (t % 1.1 < .55) g.rect(mx + n * cw + 2, my + sz * .45, cw, 2, SPARK, .85);
  },
};
