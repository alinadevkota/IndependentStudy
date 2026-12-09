/* Interactive toy demos for the lecture pages.
   Everything is analytic (exact scores / velocities of small Gaussian mixtures),
   so nothing is trained and every effect comes from the method itself.
   The Sim object is pure math and can be loaded in Node for testing. */
(function () {
  "use strict";

  // ---------------------------------------------------------------- random
  function rng(seed) {
    let a = seed >>> 0, spare = null;
    const u = () => {
      a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
    const n = () => {
      if (spare !== null) { const v = spare; spare = null; return v; }
      let x, y, r;
      do { x = 2 * u() - 1; y = 2 * u() - 1; r = x * x + y * y; } while (r >= 1 || r === 0);
      const f = Math.sqrt(-2 * Math.log(r) / r);
      spare = y * f;
      return x * f;
    };
    return { u, n };
  }

  // ---------------------------------------------------------------- schedules
  const T = 1000;
  const abarLinear = new Float64Array(T + 1), abarCosine = new Float64Array(T + 1);
  (function () {
    abarLinear[0] = 1; abarCosine[0] = 1;
    let p = 1;
    const f = (t) => Math.pow(Math.cos((t / T + 0.008) / 1.008 * Math.PI / 2), 2);
    for (let t = 1; t <= T; t++) {
      p *= 1 - (1e-4 + (0.02 - 1e-4) * (t - 1) / (T - 1));
      abarLinear[t] = p;
      abarCosine[t] = Math.max(f(t) / f(0), 1e-5);
    }
  })();
  // continuous VP SDE, beta(t) = 0.1 + 19.9 t
  const vpBeta = (t) => 0.1 + 19.9 * t;
  const vpA = (t) => Math.exp(-0.25 * t * t * 19.9 - 0.05 * t);

  // ---------------------------------------------------------------- L1: KL
  const KLX = (function () { const xs = []; for (let i = 0; i <= 800; i++) xs.push(-8 + i * 0.02); return xs; })();
  const LOG2PI = Math.log(2 * Math.PI);
  function logN(x, m, s) { const z = (x - m) / s; return -0.5 * z * z - Math.log(s) - 0.5 * LOG2PI; }
  function logP(x) {
    const a = logN(x, -2, 0.6), b = logN(x, 2, 0.6), mx = Math.max(a, b);
    return mx + Math.log(0.5 * Math.exp(a - mx) + 0.5 * Math.exp(b - mx));
  }
  function klBoth(m, s) {
    let f = 0, r = 0;
    for (const x of KLX) {
      const lp = logP(x), lq = logN(x, m, s);
      f += Math.exp(lp) * (lp - lq);
      r += Math.exp(lq) * (lq - lp);
    }
    return [f * 0.02, r * 0.02];
  }
  // one Adam step on (m, log s) for the chosen direction (0 forward, 1 reverse)
  function klStep(st, dir) {
    const h = 1e-4, f = (m, ls) => klBoth(m, Math.exp(ls))[dir];
    const g = [(f(st.m + h, st.ls) - f(st.m - h, st.ls)) / (2 * h), (f(st.m, st.ls + h) - f(st.m, st.ls - h)) / (2 * h)];
    st.k++;
    const p = ["m", "ls"];
    for (let i = 0; i < 2; i++) {
      st.a[i] = 0.9 * st.a[i] + 0.1 * g[i];
      st.b[i] = 0.999 * st.b[i] + 0.001 * g[i] * g[i];
      const mh = st.a[i] / (1 - Math.pow(0.9, st.k)), vh = st.b[i] / (1 - Math.pow(0.999, st.k));
      st[p[i]] -= 0.05 * mh / (Math.sqrt(vh) + 1e-8);
    }
    st.m = Math.max(-4, Math.min(4, st.m));
    st.ls = Math.max(Math.log(0.2), Math.min(Math.log(3), st.ls));
  }

  // ---------------------------------------------------------------- L2 in 3D: a double helix inside a ring
  // Two curved pipes that spiral around a common axis on opposite sides, like the two strands of DNA,
  // and a thin circular ring around their middle that encloses them without touching. Three clusters
  // with empty gaps between them. Each pipe is a solid volume with a round cross-section that tapers
  // smoothly to a point at both ends and bulges in the middle; the ring has the same thickness all round.
  // u in [0, 0.4) is the first pipe, [0.4, 0.8) the second, [0.8, 1) the ring.
  const KRHO = 0.9, KLEN = 4.6, KTURNS = 1, KRMIN = 0.05, KRMAX = 0.45, KRING = 2.1, KRINGR = 0.12, KSEG = [0, 0.4, 0.8, 1];
  const knotClass = (u) => (u < KSEG[1] ? 0 : u < KSEG[2] ? 1 : 2);
  const knotV = (u) => { const s = knotClass(u); return (u - KSEG[s]) / (KSEG[s + 1] - KSEG[s]); };   // position along its own piece, 0..1
  const knotHalf = (u) => (knotClass(u) === 2 ? KRINGR : KRMIN + (KRMAX - KRMIN) * Math.sin(Math.PI * knotV(u)));   // radius of the cross-section
  // centre point and two unit directions spanning the cross-section
  function knotFrame(u) {
    const s = knotClass(u), v = knotV(u);
    if (s === 2) { const a = 2 * Math.PI * v, ca = Math.cos(a), sa = Math.sin(a); return { c: [KRING * ca, 0, KRING * sa], w: [ca, 0, sa], n: [0, 1, 0] }; }
    const om = 2 * Math.PI * KTURNS, ph = om * (v - 0.5) + (s === 1 ? Math.PI : 0), cp = Math.cos(ph), sp = Math.sin(ph);
    const c = [KRHO * cp, KLEN * (v - 0.5), KRHO * sp], w = [cp, 0, sp];     // w points away from the axis
    let tx = -KRHO * om * sp, ty = KLEN, tz = KRHO * om * cp; const tl = Math.hypot(tx, ty, tz); tx /= tl; ty /= tl; tz /= tl;
    return { c, w, n: [ty * w[2] - tz * w[1], tz * w[0] - tx * w[2], tx * w[1] - ty * w[0]] };
  }
  function swissRoll3(n, R, param) {
    // points filling the two pipes (more of them where a pipe is thicker) and the ring
    const out = new Float64Array(3 * n);
    for (let i = 0; i < n; i++) {
      let u = R.u();
      while (knotClass(u) < 2 && R.u() * KRMAX > knotHalf(u)) u = R.u();
      const f = knotFrame(u), rad = knotHalf(u) * Math.sqrt(R.u()), ph = 2 * Math.PI * R.u(), q = rad * Math.cos(ph), e = rad * Math.sin(ph);
      for (let k = 0; k < 3; k++) out[3 * i + k] = f.c[k] + q * f.w[k] + e * f.n[k];
      if (param) param[i] = u;                                               // position along the pieces
    }
    return out;
  }
  // exact E[x0 | x_t] for a finite dataset, any dimension; reads x from xs at offset o
  function empDenoiseN(data, dim, xs, o, a, s2, out, sd2) {
    sd2 = sd2 || 0;
    const vv = a * a * sd2 + s2, shr = a * sd2 / vv;   // each blob, noised, has variance vv
    const n = data.length / dim;
    const lw = empDenoiseN._lw && empDenoiseN._lw.length >= n ? empDenoiseN._lw : (empDenoiseN._lw = new Float64Array(n));
    let mx = -Infinity;
    for (let i = 0; i < n; i++) {
      let q = 0;
      for (let k = 0; k < dim; k++) { const dd = xs[o + k] - a * data[dim * i + k]; q += dd * dd; }
      lw[i] = -q / (2 * vv);
      if (lw[i] > mx) mx = lw[i];
    }
    let z = 0;
    for (let k = 0; k < dim; k++) out[k] = 0;
    for (let i = 0; i < n; i++) {
      const r = Math.exp(lw[i] - mx);
      z += r;
      for (let k = 0; k < dim; k++) out[k] += r * (data[dim * i + k] + shr * (xs[o + k] - a * data[dim * i + k]));
    }
    for (let k = 0; k < dim; k++) out[k] /= z;
  }
  function ancestralStepN(xs, dim, data, abar, t, s, R, sd2) {
    const at = abar[t], as = abar[s], al = at / as, o = new Float64Array(dim);
    const c0 = Math.sqrt(as) * (1 - al) / (1 - at), ct = Math.sqrt(al) * (1 - as) / (1 - at);
    const sd = Math.sqrt(Math.max((1 - al) * (1 - as) / (1 - at), 0));
    for (let i = 0; i < xs.length / dim; i++) {
      empDenoiseN(data, dim, xs, dim * i, Math.sqrt(at), 1 - at, o, sd2);
      for (let k = 0; k < dim; k++) xs[dim * i + k] = c0 * o[k] + ct * xs[dim * i + k] + sd * R.n();
    }
  }

  // ---------------------------------------------------------------- the shared example
  // Every demo uses the same data distribution: the two pipes, represented as D small Gaussian
  // blobs (width BLOB) centred on points drawn from it. Scores and velocities of that mixture are
  // exact at every noise level, so nothing is trained. Each pipe is one class and the ring is a third.
  const BLOB = 0.09, SD2 = BLOB * BLOB;
  let KN = null;
  function knot() {
    if (KN) return KN;
    const R = rng(7), N = 1900, tpar = new Float64Array(N), data = swissRoll3(N, R, tpar);
    const D = 480, C = data.slice(0, 3 * D), cu = tpar.slice(0, D), cls = new Int32Array(D);
    for (let i = 0; i < D; i++) cls[i] = knotClass(cu[i]);
    const M = 260, curve = new Float64Array(3 * M), wdir = new Float64Array(3 * M), ndir = new Float64Array(3 * M);
    for (let j = 0; j < M; j++) { const f = knotFrame((j + 0.5) / M); curve.set(f.c, 3 * j); wdir.set(f.w, 3 * j); ndir.set(f.n, 3 * j); }
    return (KN = { N, data, tpar, D, C, cu, cls, M, curve, wdir, ndir });
  }
  const _w = new Float64Array(1024);
  // responsibilities of the blobs for the point at xs[o..o+2], when a blob noised to this level has
  // mean a*c and variance vv; cls >= 0 restricts to one class. Fills _w (max-normalised), returns the sum.
  function blobW(K, xs, o, a, vv, cls) {
    const C = K.C; let mx = -Infinity;
    for (let i = 0; i < K.D; i++) {
      if (cls >= 0 && K.cls[i] !== cls) { _w[i] = -Infinity; continue; }
      const dx = xs[o] - a * C[3 * i], dy = xs[o + 1] - a * C[3 * i + 1], dz = xs[o + 2] - a * C[3 * i + 2];
      _w[i] = -(dx * dx + dy * dy + dz * dz) / (2 * vv);
      if (_w[i] > mx) mx = _w[i];
    }
    let z = 0;
    for (let i = 0; i < K.D; i++) { _w[i] = _w[i] === -Infinity ? 0 : Math.exp(_w[i] - mx); z += _w[i]; }
    return z;
  }
  // score of x_t = a x_0 + sqrt(s2) eps
  function blobScore(K, xs, o, a, s2, cls, out) {
    const vv = a * a * SD2 + s2, z = blobW(K, xs, o, a, vv, cls), C = K.C;
    out[0] = out[1] = out[2] = 0;
    for (let i = 0; i < K.D; i++) {
      const r = _w[i]; if (!r) continue;
      out[0] += r * (a * C[3 * i] - xs[o]); out[1] += r * (a * C[3 * i + 1] - xs[o + 1]); out[2] += r * (a * C[3 * i + 2] - xs[o + 2]);
    }
    const k = 1 / (z * vv); out[0] *= k; out[1] *= k; out[2] *= k;
  }
  function classPost(K, xs, o, cls) {
    const z = blobW(K, xs, o, 1, SD2, -1); let num = 0;
    for (let i = 0; i < K.D; i++) if (K.cls[i] === cls) num += _w[i];
    return num / z;
  }
  // share of points lying on the pipes: within 0.2 (or `dist`) of some real data point
  function onPipe(K, xs, dist) {
    const n = xs.length / 3, D = K.data, lim = (dist || 0.2) ** 2; let c = 0;
    for (let i = 0; i < n; i++) {
      const x = xs[3 * i], y = xs[3 * i + 1], z = xs[3 * i + 2];
      for (let j = 0; j < D.length; j += 3) {
        const dx = x - D[j], dy = y - D[j + 1], dz = z - D[j + 2];
        if (dx * dx + dy * dy + dz * dz < lim) { c++; break; }
      }
    }
    return c / n;
  }
  // cross-section spread along the pipe: RMS offset across it and through it, in `bins` stretches
  function crossSection(K, xs, bins) {
    const a = new Float64Array(bins), t = new Float64Array(bins), c = new Float64Array(bins), n = xs.length / 3;
    for (let i = 0; i < n; i++) {
      let best = 1e9, bj = 0;
      for (let j = 0; j < K.M; j++) {
        const dx = xs[3 * i] - K.curve[3 * j], dy = xs[3 * i + 1] - K.curve[3 * j + 1], dz = xs[3 * i + 2] - K.curve[3 * j + 2], q = dx * dx + dy * dy + dz * dz;
        if (q < best) { best = q; bj = j; }
      }
      const dx = xs[3 * i] - K.curve[3 * bj], dy = xs[3 * i + 1] - K.curve[3 * bj + 1], dz = xs[3 * i + 2] - K.curve[3 * bj + 2];
      const pa = dx * K.wdir[3 * bj] + dy * K.wdir[3 * bj + 1] + dz * K.wdir[3 * bj + 2], pt = dx * K.ndir[3 * bj] + dy * K.ndir[3 * bj + 1] + dz * K.ndir[3 * bj + 2];
      const b = Math.min(bins - 1, Math.floor(bj / K.M * bins)); a[b] += pa * pa; t[b] += pt * pt; c[b]++;
    }
    return { across: Array.from(a, (v, i) => Math.sqrt(v / c[i])), through: Array.from(t, (v, i) => Math.sqrt(v / c[i])), radial: Array.from(a, (v, i) => Math.sqrt((v + t[i]) / c[i])) };
  }
  // index of the nearest blob centre for each point (used for colouring)
  function nearest(K, xs) {
    const n = xs.length / 3, out = new Int32Array(n);
    for (let i = 0; i < n; i++) {
      let best = 1e9, bi = 0;
      for (let k = 0; k < K.D; k++) {
        const dx = xs[3 * i] - K.C[3 * k], dy = xs[3 * i + 1] - K.C[3 * k + 1], dz = xs[3 * i + 2] - K.C[3 * k + 2];
        const q = dx * dx + dy * dy + dz * dz;
        if (q < best) { best = q; bi = k; }
      }
      out[i] = bi;
    }
    return out;
  }
  function gauss3(n, R) { const x = new Float64Array(3 * n); for (let i = 0; i < 3 * n; i++) x[i] = R.n(); return x; }

  // ---- reverse-time SDE / probability-flow ODE (VP), one Euler step backwards in time
  function vpReverse3(K, xs, t, dt, ode, R) {
    const a = vpA(t), s2 = 1 - a * a, b = vpBeta(t), sc = [0, 0, 0], sq = Math.sqrt(b * dt), g = ode ? 0.5 * b : b;
    for (let o = 0; o < xs.length; o += 3) {
      blobScore(K, xs, o, a, s2, -1, sc);
      for (let k = 0; k < 3; k++) xs[o + k] += (0.5 * b * xs[o + k] + g * sc[k]) * dt + (ode ? 0 : sq * R.n());
    }
  }

  // ---- flow matching: exact marginal velocity u(x,t) = E[x1 - x0 | x_t = x] for x_t = (1-t) x0 + t x1
  function flowVel3(K, xs, o, t, out) {
    const v = t * t * SD2 + (1 - t) * (1 - t), c = (t * SD2 - (1 - t)) / v, z = blobW(K, xs, o, t, v, -1), C = K.C;
    out[0] = out[1] = out[2] = 0;
    for (let i = 0; i < K.D; i++) {
      const r = _w[i]; if (!r) continue;
      for (let k = 0; k < 3; k++) out[k] += r * (C[3 * i + k] + c * (xs[o + k] - t * C[3 * i + k]));
    }
    out[0] /= z; out[1] /= z; out[2] /= z;
  }
  function flowSample3(K, n, N, seed, track) {
    const xs = gauss3(n, rng(seed)), u = [0, 0, 0], paths = [];
    for (let i = 0; i < track; i++) paths.push([xs[3 * i], xs[3 * i + 1], xs[3 * i + 2]]);
    for (let j = 0; j < N; j++) {
      const t = j / N;
      for (let i = 0; i < n; i++) {
        flowVel3(K, xs, 3 * i, t, u);
        for (let k = 0; k < 3; k++) xs[3 * i + k] += u[k] / N;
        if (i < track) paths[i].push(xs[3 * i], xs[3 * i + 1], xs[3 * i + 2]);
      }
    }
    return { xs, paths, onPipe: onPipe(K, xs) };
  }

  // ---- DDIM / DDPM on the discrete linear schedule
  function ddim3(K, steps, eta, n, seed) {
    const R = rng(seed), xs = gauss3(n, R), sc = [0, 0, 0];
    for (let j = 0; j < steps; j++) {
      const t = Math.round(T * (1 - j / steps)), s = Math.round(T * (1 - (j + 1) / steps));
      const at = abarLinear[t], as = abarLinear[s], a = Math.sqrt(at), st = Math.sqrt(1 - at);
      const sig = eta * Math.sqrt((1 - as) / (1 - at)) * Math.sqrt(1 - at / as);
      const dir = Math.sqrt(Math.max(1 - as - sig * sig, 0)), sa = Math.sqrt(as);
      for (let o = 0; o < 3 * n; o += 3) {
        blobScore(K, xs, o, a, 1 - at, -1, sc);
        for (let k = 0; k < 3; k++) {
          const e = -st * sc[k], x0 = (xs[o + k] - st * e) / a;            // eps = -sigma * score; predicted clean point
          xs[o + k] = sa * x0 + dir * e + (sig > 0 ? sig * R.n() : 0);
        }
      }
    }
    return { xs, onPipe: onPipe(K, xs) };
  }

  // ---- deterministic DDIM in continuous time, optionally guided and optionally started from given points
  // score = s(x) + w [ s(x | cls) - s(x) ];  start + t0 gives SDEdit: noise `start` to time t0, then denoise
  function ddimVP(K, o) {
    const n = o.start ? o.start.length / 3 : o.n, R = rng(o.seed), xs = gauss3(n, R);
    const t0 = o.t0 === undefined ? 1 : o.t0, cls = o.cls === undefined ? -1 : o.cls, w = o.w || 0;
    if (o.start) { const a0 = vpA(t0), s0 = Math.sqrt(1 - a0 * a0); for (let i = 0; i < 3 * n; i++) xs[i] = a0 * o.start[i] + s0 * xs[i]; }
    const su = [0, 0, 0], sc = [0, 0, 0];
    for (let j = 0; j < o.steps; j++) {
      const t = t0 - (t0 - 1e-3) * j / o.steps, tn = t0 - (t0 - 1e-3) * (j + 1) / o.steps;
      const a = vpA(t), s = Math.sqrt(1 - a * a), an = vpA(tn), sn = Math.sqrt(1 - an * an);
      for (let p = 0; p < 3 * n; p += 3) {
        blobScore(K, xs, p, a, s * s, -1, su);
        if (cls >= 0 && w !== 0) blobScore(K, xs, p, a, s * s, cls, sc);
        for (let k = 0; k < 3; k++) {
          const g = cls >= 0 && w !== 0 ? su[k] + w * (sc[k] - su[k]) : su[k], e = -s * g;
          xs[p + k] = an * (xs[p + k] - s * e) / a + sn * e;
        }
      }
    }
    return xs;
  }
  function spreadOf(xs) {
    const n = xs.length / 3, m = [0, 0, 0]; let v = 0;
    for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) m[k] += xs[3 * i + k] / n;
    for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) v += (xs[3 * i + k] - m[k]) ** 2;
    return Math.sqrt(v / n);
  }
  function meanMove(a, b) {
    const n = a.length / 3; let d = 0;
    for (let i = 0; i < n; i++) d += Math.hypot(a[3 * i] - b[3 * i], a[3 * i + 1] - b[3 * i + 1], a[3 * i + 2] - b[3 * i + 2]);
    return d / n;
  }
  // share of points whose nearest blob lies on the middle third of its pipe
  function middleShare(K, xs) {
    const nn = nearest(K, xs); let c = 0;
    for (let i = 0; i < nn.length; i++) { const v = knotV(K.cu[nn[i]]); if (v > 1 / 3 && v < 2 / 3) c++; }
    return c / nn.length;
  }
  // share of points on the outer half of their pipe: the side facing away from the helix axis and the other pipe
  function outerShare(K, xs) {
    const n = xs.length / 3; let c = 0;
    for (let i = 0; i < n; i++) {
      let best = 1e9, bj = 0;
      for (let j = 0; j < K.M; j++) {
        const dx = xs[3 * i] - K.curve[3 * j], dy = xs[3 * i + 1] - K.curve[3 * j + 1], dz = xs[3 * i + 2] - K.curve[3 * j + 2], q = dx * dx + dy * dy + dz * dz;
        if (q < best) { best = q; bj = j; }
      }
      if ((xs[3 * i] - K.curve[3 * bj]) * K.wdir[3 * bj] + (xs[3 * i + 1] - K.curve[3 * bj + 1]) * K.wdir[3 * bj + 1] + (xs[3 * i + 2] - K.curve[3 * bj + 2]) * K.wdir[3 * bj + 2] > 0) c++;
    }
    return c / n;
  }
  function meanPost(K, xs, cls) { let p = 0; const n = xs.length / 3; for (let i = 0; i < n; i++) p += classPost(K, xs, 3 * i, cls); return p / n; }
  // a straight "sketch" through the shape
  function sketchLine(n) {
    const x = new Float64Array(3 * n);
    for (let i = 0; i < n; i++) { const f = i / (n - 1); x[3 * i] = -2.6 + 5.0 * f; x[3 * i + 1] = 0.9 - 1.6 * f; x[3 * i + 2] = -1.6 + 3.4 * f; }
    return x;
  }

  // ---- KL between the data distribution p (the blob mixture) and one round Gaussian q = N(m, s^2 I)
  function logP3(K, x, y, z) {
    const C = K.C; let mx = -Infinity;
    for (let i = 0; i < K.D; i++) {
      const dx = x - C[3 * i], dy = y - C[3 * i + 1], dz = z - C[3 * i + 2];
      _w[i] = -(dx * dx + dy * dy + dz * dz) / (2 * SD2);
      if (_w[i] > mx) mx = _w[i];
    }
    let s = 0;
    for (let i = 0; i < K.D; i++) s += Math.exp(_w[i] - mx);
    return mx + Math.log(s) - Math.log(K.D) - 1.5 * (LOG2PI + Math.log(SD2));
  }
  // mean of p, its total variance E|x - mean|^2, and its entropy (estimated once from samples of p)
  function klStats(K) {
    if (K._kl) return K._kl;
    const mu = [0, 0, 0]; let tv = 3 * SD2;
    for (let i = 0; i < K.D; i++) for (let k = 0; k < 3; k++) mu[k] += K.C[3 * i + k] / K.D;
    for (let i = 0; i < K.D; i++) for (let k = 0; k < 3; k++) tv += (K.C[3 * i + k] - mu[k]) ** 2 / K.D;
    const R = rng(31), n = 3000; let h = 0;
    for (let j = 0; j < n; j++) {
      const i = Math.min(K.D - 1, Math.floor(R.u() * K.D));
      h -= logP3(K, K.C[3 * i] + BLOB * R.n(), K.C[3 * i + 1] + BLOB * R.n(), K.C[3 * i + 2] + BLOB * R.n()) / n;
    }
    return (K._kl = { mu, tv, H: h });
  }
  const klDist2 = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;
  // KL(p || q): exact given the moments and entropy of p
  function klForward3(K, m, s) {
    const S = klStats(K);
    return -S.H + 1.5 * (LOG2PI + 2 * Math.log(s)) + (S.tv + klDist2(S.mu, m)) / (2 * s * s);
  }
  // KL(q || p): averaged over the fixed standard-normal draws in eps
  function klReverse3(K, m, s, eps) {
    const n = eps.length / 3; let e = 0;
    for (let j = 0; j < n; j++) e += logP3(K, m[0] + s * eps[3 * j], m[1] + s * eps[3 * j + 1], m[2] + s * eps[3 * j + 2]) / n;
    return -1.5 * (LOG2PI + 1 + 2 * Math.log(s)) - e;
  }
  // one Adam step on (mean, log width) for the chosen direction (0 forward, 1 reverse); st = { m, ls, a, b, k }
  function klStep3(K, st, dir, eps) {
    const s = Math.exp(st.ls), g = [0, 0, 0, 0];
    if (dir === 0) {
      const S = klStats(K);
      for (let k = 0; k < 3; k++) g[k] = (st.m[k] - S.mu[k]) / (s * s);
      g[3] = 3 - (S.tv + klDist2(S.mu, st.m)) / (s * s);
    } else {
      const n = eps.length / 3, x = [0, 0, 0], sc = [0, 0, 0]; g[3] = -3;
      for (let j = 0; j < n; j++) {
        for (let k = 0; k < 3; k++) x[k] = st.m[k] + s * eps[3 * j + k];
        blobScore(K, x, 0, 1, 0, -1, sc);
        for (let k = 0; k < 3; k++) { g[k] -= sc[k] / n; g[3] -= s * sc[k] * eps[3 * j + k] / n; }
      }
    }
    st.k++;
    for (let i = 0; i < 4; i++) {
      st.a[i] = 0.9 * st.a[i] + 0.1 * g[i];
      st.b[i] = 0.999 * st.b[i] + 0.001 * g[i] * g[i];
      const up = 0.03 * (st.a[i] / (1 - Math.pow(0.9, st.k))) / (Math.sqrt(st.b[i] / (1 - Math.pow(0.999, st.k))) + 1e-8);
      if (i < 3) st.m[i] = Math.max(-3, Math.min(3, st.m[i] - up)); else st.ls = Math.max(Math.log(0.1), Math.min(Math.log(3), st.ls - up));
    }
  }

  const Sim = { logP3, klStats, klForward3, klReverse3, klStep3, rng, T, abarLinear, abarCosine, vpA, vpBeta, klBoth, klStep, swissRoll3, empDenoiseN, ancestralStepN,
    BLOB, knot, blobScore, classPost, onPipe, nearest, gauss3, vpReverse3, flowVel3, flowSample3, ddim3, ddimVP,
    spreadOf, meanMove, meanPost, sketchLine, crossSection, knotFrame, knotClass, middleShare, outerShare };
  if (typeof module !== "undefined" && module.exports) module.exports = Sim;
  if (typeof document === "undefined") return;

  // ================================================================= UI
  const ALIAS = { card: "d-card", sunk: "d-sunk", ink: "d-ink", "ink-2": "d-ink-2", "ink-3": "d-ink-3",
    rule: "d-rule", "rule-2": "d-rule-2", accent: "d-accent" };
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue("--" + (ALIAS[name] || name)).trim();
  function el(tag, attrs, kids) {
    const e = document.createElement(tag);
    for (const k in attrs || {}) {
      if (k === "text") e.textContent = attrs[k];
      else if (k.startsWith("on")) e.addEventListener(k.slice(2), attrs[k]);
      else e.setAttribute(k, attrs[k]);
    }
    for (const c of kids || []) e.appendChild(c);
    return e;
  }
  let uid = 0;
  function slider(label, min, max, step, value, fmt, oninput) {
    const id = "w" + (++uid);
    const out = el("output", { for: id, text: fmt(value) });
    const inp = el("input", { type: "range", id, min, max, step, value });
    inp.addEventListener("input", () => { out.textContent = fmt(+inp.value); oninput(+inp.value); });
    const node = el("div", { class: "w-slider" }, [el("label", { for: id, text: label }), inp, out]);
    return { node, inp, set(v) { inp.value = v; out.textContent = fmt(+inp.value); } };
  }
  function button(text, onclick, primary) {
    return el("button", { type: "button", class: "w-btn" + (primary ? " primary" : ""), text, onclick });
  }
  function stat(label) {
    const v = el("span", { class: "v", text: "–" });
    return { node: el("div", { class: "w-stat" }, [el("span", { class: "k", text: label }), v]), set(t) { v.textContent = t; } };
  }
  function choice(label, options, value, onchange) {
    const btns = options.map(([val, text]) => {
      const b = el("button", { type: "button", class: "w-seg", "aria-pressed": String(val === value), text });
      b.addEventListener("click", () => { btns.forEach((x) => x.setAttribute("aria-pressed", String(x === b))); onchange(val); });
      return b;
    });
    return el("div", { class: "w-choice", role: "group", "aria-label": label }, [el("span", { class: "lab", text: label }), el("div", { class: "segs" }, btns)]);
  }
  // responsive canvas; draw(ctx, W, H) is called in CSS pixels
  function canvas(parent, aspect, draw, label) {
    const cv = el("canvas", { class: "w-canvas", role: "img", "aria-label": label });
    cv.style.aspectRatio = String(aspect);
    parent.appendChild(cv);
    const ctx = cv.getContext("2d");
    const paint = () => {
      const dpr = window.devicePixelRatio || 1, W = cv.clientWidth, H = cv.clientHeight;
      if (!W || !H) return;
      if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      draw(ctx, W, H);
    };
    if (window.ResizeObserver) { const ro = new ResizeObserver(paint); ro.observe(cv); OBSERVERS.push(ro); }
    const mo = new MutationObserver(paint); mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] }); OBSERVERS.push(mo);
    paint.cv = cv;
    return paint;
  }
  // square world [-L, L]^2 centred in a W x H canvas
  function view(W, H, L) {
    const s = Math.min(W, H) / (2 * L);
    return { X: (x) => W / 2 + x * s, Y: (y) => H / 2 - y * s, s };
  }
  const PATH_COLORS = ["c1", "c2", "c3", "walker", "c1", "c2", "c3", "walker"];
  const pct = (x) => Math.round(100 * x) + "%";
  const reduced = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const WIDGETS = {};

  // (the KL explorer is defined further down, after the 3D scene helpers)

  // ================================================================= shared 3D scene
  const HUES = 6, HUE_PAL = [];
  for (let h = 0; h < HUES; h++) HUE_PAL.push("hsl(" + Math.round(265 - 235 * h / (HUES - 1)) + ",72%,52%)");
  const hueIdx = (u) => Math.min(HUES - 1, Math.floor(u * HUES));
  // position along the shape: one colour family per piece (first pipe blue, second pipe orange, ring green),
  // shading from light to dark along the piece
  const POS_SHADES = 5, POS_PAL = [];
  for (const h of [215, 22, 140]) for (let k = 0; k < POS_SHADES; k++) POS_PAL.push("hsl(" + h + ",75%," + Math.round(70 - 36 * k / (POS_SHADES - 1)) + "%)");
  const posIdx = (u) => knotClass(u) * POS_SHADES + Math.min(POS_SHADES - 1, Math.floor(knotV(u) * POS_SHADES));
  const CLASS_NAMES = ["A", "B", "C"];
  const classPal = () => [css("c1"), css("c2"), css("c3")];

  // One camera can drive several canvases (they rotate together) and one animation loop.
  const CAMS = [], OBSERVERS = [];   // kept so a page change can stop every animation and observer
  function camera() { const c = { yaw: 0.5, pitch: 0.6, spin: !reduced(), dragging: false, paints: [], raf: 0, step: null }; CAMS.push(c); return c; }
  function camPaint(cam) { cam.paints.forEach((p) => p()); }
  function camRun(cam) {
    cancelAnimationFrame(cam.raf);
    const tick = () => {
      let busy = false;
      if (cam.spin && !cam.dragging) { cam.yaw += 0.004; busy = true; }
      if (cam.step && cam.step()) busy = true;
      camPaint(cam);
      if (busy) cam.raf = requestAnimationFrame(tick);
    };
    tick();
  }
  function spinButton(cam) {
    const b = button(cam.spin ? "Stop rotating" : "Rotate", () => { cam.spin = !cam.spin; b.textContent = cam.spin ? "Stop rotating" : "Rotate"; camRun(cam); });
    return b;
  }
  // render(g, ctx, W, H) draws with g.grid(), g.cloud(...), g.path(...)
  function scene3(parent, cam, aspect, label, render) {
    const g = { v: null, ctx: null };
    // rotate about the vertical axis, then tilt; mild perspective
    g.project = (x, y, z, out) => {
      const cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw), cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);
      const x1 = cy * x + sy * z, z1 = -sy * x + cy * z, y2 = cp * y - sp * z1, z2 = sp * y + cp * z1, k = 16 / (16 + z2);
      out[0] = g.v.X(x1 * k); out[1] = g.v.Y(y2 * k); out[2] = z2;
    };
    // Every point is drawn identically: same size and same opacity wherever it is, so nothing
    // changes as the shape turns. idx picks a colour from pal per point.
    g.cloud = (pts, pal, idx, base, size) => {
      const n = pts.length / 3, pr = [0, 0, 0], G = pal.length, groups = [], ctx = g.ctx;
      for (let k = 0; k < G; k++) groups.push([]);
      for (let i = 0; i < n; i++) {
        g.project(pts[3 * i], pts[3 * i + 1], pts[3 * i + 2], pr);
        groups[idx ? idx[i] : 0].push(pr[0], pr[1]);
      }
      const r = 1.6 * (size || 1);
      ctx.globalAlpha = Math.min(1, 0.8 * base);
      for (let h = 0; h < G; h++) {
        const q = groups[h];
        if (!q.length) continue;
        ctx.fillStyle = pal[h];
        for (let i = 0; i < q.length; i += 2) { ctx.beginPath(); ctx.arc(q[i], q[i + 1], r, 0, 6.2832); ctx.fill(); }
      }
      ctx.globalAlpha = 1;
    };
    g.path = (p, color, width, alpha) => {
      const pr = [0, 0, 0], ctx = g.ctx;
      ctx.beginPath();
      for (let k = 0; k < p.length; k += 3) { g.project(p[k], p[k + 1], p[k + 2], pr); k ? ctx.lineTo(pr[0], pr[1]) : ctx.moveTo(pr[0], pr[1]); }
      ctx.strokeStyle = color; ctx.lineWidth = width || 1.2; ctx.globalAlpha = alpha === undefined ? 0.85 : alpha; ctx.stroke(); ctx.globalAlpha = 1;
    };
    // a floor grid under the data, for orientation
    g.grid = () => {
      const a = [0, 0, 0], b = [0, 0, 0], y = -2.2, L = 3, ctx = g.ctx;
      ctx.strokeStyle = css("rule-2"); ctx.lineWidth = 1; ctx.globalAlpha = 0.55; ctx.beginPath();
      for (let k = -L; k <= L + 1e-9; k += L / 2) {
        g.project(k, y, -L, a); g.project(k, y, L, b); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]);
        g.project(-L, y, k, a); g.project(L, y, k, b); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]);
      }
      ctx.stroke(); ctx.globalAlpha = 1;
    };
    // the data distribution, faint, coloured along the pipe
    g.target = (K, alpha) => g.cloud(K.C, POS_PAL, K._hue || (K._hue = Int32Array.from(K.cu, posIdx)), alpha === undefined ? 0.4 : alpha, 0.9);
    const paint = canvas(parent, aspect, (ctx, W, H) => {
      g.ctx = ctx; g.v = view(W, H, 4.0);
      render(g, ctx, W, H);
      ctx.fillStyle = css("ink-3"); ctx.font = "11px ui-sans-serif,system-ui,sans-serif"; ctx.textAlign = "left";
      ctx.fillText("drag to rotate", 10, H - 10);
    }, label + " Drag to rotate.");
    cam.paints.push(paint);
    // drag to rotate (horizontal drags only on touch, so the page can still scroll)
    const cv = paint.cv; let px = 0, py = 0;
    cv.style.cursor = "grab"; cv.style.touchAction = "pan-y";
    cv.addEventListener("pointerdown", (e) => { cam.dragging = true; px = e.clientX; py = e.clientY; cv.setPointerCapture(e.pointerId); cv.style.cursor = "grabbing"; });
    cv.addEventListener("pointermove", (e) => {
      if (!cam.dragging) return;
      cam.yaw += (e.clientX - px) * 0.01;
      if (e.pointerType !== "touch") cam.pitch = Math.max(-1.3, Math.min(1.3, cam.pitch + (e.clientY - py) * 0.01));
      px = e.clientX; py = e.clientY; camPaint(cam);
    });
    const end = () => { cam.dragging = false; cv.style.cursor = "grab"; };
    cv.addEventListener("pointerup", end); cv.addEventListener("pointercancel", end);
    return paint;
  }
  // colour indices for arbitrary points: the hue, or the class, of the nearest part of the pipe
  function hueOf(K, xs) { const nn = nearest(K, xs), out = new Int32Array(nn.length); for (let i = 0; i < nn.length; i++) out[i] = posIdx(K.cu[nn[i]]); return out; }

  // ---------------------------------------------------------------- diffusion forward / reverse
  WIDGETS.diffusion = function (root) {
    const K = knot(), N = K.N, data = K.data, STEPS = 250, D = 450, train = data.slice(0, 3 * D);
    const R = rng(21), eps = gauss3(N, R), dataHue = Int32Array.from(K.tpar, posIdx);
    let t = 0, sched = "linear", mode = "forward", rev = null, revJ = STEPS, R2 = null;
    const cam = camera();
    const abar = () => (sched === "linear" ? abarLinear : abarCosine);
    const sT = stat("timestep t"), sA = stat("signal kept ᾱ"), sM = stat("showing");
    scene3(root, cam, 1.25, "The two pipes at the current noise level, with an inset of the noise schedule.", (g, ctx, W, H) => {
      const a = abar()[t];
      g.grid();
      if (mode === "forward") {
        const xs = new Float64Array(3 * N), sa = Math.sqrt(a), sn = Math.sqrt(1 - a);
        for (let i = 0; i < 3 * N; i++) xs[i] = sa * data[i] + sn * eps[i];
        g.cloud(xs, POS_PAL, dataHue, 1);
      } else {
        g.cloud(rev, POS_PAL, hueOf(K, rev), 1.1);        // coloured by the part of the pipe each sample is nearest to
      }
      const iw = Math.min(150, W * 0.3), ih = iw * 0.55, ix = W - iw - 10, iy = 10;
      ctx.fillStyle = css("card"); ctx.globalAlpha = 0.9; ctx.fillRect(ix - 4, iy - 4, iw + 8, ih + 22); ctx.globalAlpha = 1;
      for (const [name, arr] of [["linear", abarLinear], ["cosine", abarCosine]]) {
        ctx.beginPath();
        for (let k = 0; k <= T; k += 10) { const px = ix + k / T * iw, py = iy + (1 - arr[k]) * ih; k ? ctx.lineTo(px, py) : ctx.moveTo(px, py); }
        ctx.strokeStyle = name === sched ? css("accent") : css("rule-2"); ctx.lineWidth = name === sched ? 2 : 1.2; ctx.stroke();
      }
      ctx.fillStyle = css("accent"); ctx.beginPath(); ctx.arc(ix + t / T * iw, iy + (1 - a) * ih, 4, 0, 6.2832); ctx.fill();
      ctx.fillStyle = css("ink-3"); ctx.font = "11px ui-sans-serif,system-ui,sans-serif"; ctx.textAlign = "center";
      ctx.fillText("ᾱ over t (" + sched + ")", ix + iw / 2, iy + ih + 14);
    });
    const stats = () => {
      sT.set(String(t)); sA.set(abar()[t].toFixed(3));
      sM.set(mode === "forward" ? "forward: data + noise" : "reverse: noise → data");
    };
    const st = slider("timestep t", 0, T, 1, 0, (v) => String(v), (v) => { mode = "forward"; revJ = STEPS; t = v; stats(); camPaint(cam); });
    cam.step = () => {
      if (mode !== "reverse" || revJ >= STEPS) return false;
      // as many steps as fit in about 14 ms, so the animation stays smooth on slower machines
      const t0 = performance.now(), all = reduced();
      do {
        const tt = Math.round(T * (1 - revJ / STEPS)), ss = Math.round(T * (1 - (revJ + 1) / STEPS));
        ancestralStepN(rev, 3, train, abar(), tt, ss, R2, SD2); t = ss; revJ++;
      } while (revJ < STEPS && (all || performance.now() - t0 < 14));
      st.set(t); stats();
      return true;
    };
    root.appendChild(el("div", { class: "w-row" }, [st.node]));
    root.appendChild(el("div", { class: "w-row" }, [
      choice("Schedule", [["linear", "Linear"], ["cosine", "Cosine"]], sched, (v) => { sched = v; mode = "forward"; revJ = STEPS; stats(); camPaint(cam); }),
      button("Run the reverse process", () => { R2 = rng(11 + Math.floor(Math.random() * 1e6)); rev = gauss3(N, R2); mode = "reverse"; revJ = 0; camRun(cam); }, true),
      spinButton(cam),
    ]));
    root.appendChild(el("div", { class: "w-row" }, [sT.node, sA.node, sM.node]));
    stats(); camRun(cam);
  };

  // ---------------------------------------------------------------- KL explorer: one round Gaussian q against the 3D data
  WIDGETS.kl = function (root) {
    const K = knot(), cam = camera(), eps = gauss3(256, rng(12)), draw = gauss3(350, rng(13)), cloud = new Float64Array(draw.length);
    const STARTS = [["first pipe", knotFrame(0.2).c], ["second pipe", knotFrame(0.6).c], ["ring", knotFrame(0.9).c], ["centre", [0, 0, 0]]];
    let m = STARTS[0][1].slice(), s = 0.3, st = null, dir = 0, it = 0;
    const fwd = stat("KL(p‖q) · forward"), rev = stat("KL(q‖p) · reverse");
    scene3(root, cam, 1.25, "The 3D data in grey and the single Gaussian q as an orange cloud.", (g, ctx) => {
      g.grid();
      g.cloud(K.data, [css("ink-3")], null, 0.45, 0.8);
      for (let i = 0; i < draw.length; i++) cloud[i] = m[i % 3] + s * draw[i];
      g.cloud(cloud, [css("c2")], null, 0.9, 1.1);
      ctx.font = "12px ui-sans-serif,system-ui,sans-serif"; ctx.textAlign = "left";
      ctx.fillStyle = css("ink-2"); ctx.fillText("grey: the data, target p", 8, 16);
      ctx.fillStyle = css("c2"); ctx.fillText("orange: the model q, one round Gaussian", 8, 32);
    });
    const refresh = () => { fwd.set(klForward3(K, m, s).toFixed(2) + " nats"); rev.set(klReverse3(K, m, s, eps).toFixed(2) + " nats"); };
    const stop = () => { st = null; };
    const ss = slider("width σ", 0.1, 3, 0.01, s, (v) => v.toFixed(2), (v) => { stop(); s = v; refresh(); camPaint(cam); });
    const STEPS = 400;
    cam.step = () => {
      if (!st) return false;
      const t0 = performance.now(), all = reduced();
      do { klStep3(K, st, dir, eps); it++; } while (it < STEPS && (all || performance.now() - t0 < 12));
      m = st.m.slice(); s = Math.exp(st.ls); ss.set(s); refresh();
      if (it >= STEPS) st = null;
      return true;
    };
    const descend = (d) => { dir = d; it = 0; st = { m: m.slice(), ls: Math.log(s), a: [0, 0, 0, 0], b: [0, 0, 0, 0], k: 0 }; camRun(cam); };
    const place = (i) => { stop(); m = STARTS[i][1].slice(); refresh(); camPaint(cam); };
    root.appendChild(el("div", { class: "w-row" }, [choice("Put q on", STARTS.map((o, i) => [i, o[0]]), 0, place), ss.node]));
    root.appendChild(el("div", { class: "w-row" }, [
      button("Minimize forward KL", () => descend(0), true), button("Minimize reverse KL", () => descend(1), true), spinButton(cam),
    ]));
    root.appendChild(el("div", { class: "w-row" }, [fwd.node, rev.node]));
    refresh(); camRun(cam);
  };

  // ---------------------------------------------------------------- KL explorer in one dimension: density curves
  WIDGETS.kl1d = function (root) {
    let m = 0.7, s = 1.0, raf = 0;
    const fwd = stat("KL(p‖q) · forward"), rev = stat("KL(q‖p) · reverse");
    const paint = canvas(root, 1.45, (ctx, W, H) => {
      // top panel: the two densities; bottom panel: where each KL charges its cost (its area is the KL value)
      const H1 = Math.round(H * 0.56), B1 = H1 - 16, T2 = H1 + 30, B2 = H - 16, CAP = 2;
      const X = (x) => (x + 6) / 12 * W, Y = (p) => B1 - p / 0.75 * (B1 - 40), Y2 = (v) => B2 - Math.max(-0.25, Math.min(CAP, v)) / CAP * (B2 - T2);
      ctx.strokeStyle = css("rule-2"); ctx.lineWidth = 1;
      for (const y of [B1, B2]) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
      ctx.fillStyle = css("ink-3"); ctx.font = "11px ui-sans-serif,system-ui,sans-serif"; ctx.textAlign = "center";
      for (let x = -4; x <= 4; x += 2) { ctx.fillText(String(x), X(x), B1 + 12); ctx.fillText(String(x), X(x), B2 + 12); }
      ctx.beginPath(); ctx.moveTo(X(-6), Y(0));
      for (let x = -6; x <= 6.001; x += 0.04) ctx.lineTo(X(x), Y(Math.exp(logP(x))));
      ctx.lineTo(X(6), Y(0)); ctx.closePath();
      ctx.fillStyle = css("c1"); ctx.globalAlpha = 0.28; ctx.fill(); ctx.globalAlpha = 1;
      ctx.beginPath();
      for (let x = -6; x <= 6.001; x += 0.04) { const y = Y(Math.min(Math.exp(logN(x, m, s)), 0.8)); x === -6 ? ctx.moveTo(X(x), y) : ctx.lineTo(X(x), y); }
      ctx.strokeStyle = css("c2"); ctx.lineWidth = 2.5; ctx.stroke();
      const cost = (f, color) => {
        ctx.beginPath(); ctx.moveTo(X(-6), Y2(0));
        for (let x = -6; x <= 6.001; x += 0.04) ctx.lineTo(X(x), Y2(f(logP(x), logN(x, m, s))));
        ctx.lineTo(X(6), Y2(0)); ctx.closePath();
        ctx.fillStyle = color; ctx.globalAlpha = 0.3; ctx.fill(); ctx.globalAlpha = 1; ctx.strokeStyle = color; ctx.lineWidth = 1.5; ctx.stroke();
      };
      cost((lp, lq) => Math.exp(lp) * (lp - lq), css("c1"));
      cost((lp, lq) => Math.exp(lq) * (lq - lp), css("c2"));
      ctx.textAlign = "left"; ctx.font = "12px ui-sans-serif,system-ui,sans-serif";
      ctx.fillStyle = css("c1"); ctx.fillText("blue: the data p, two clusters", 8, 16);
      ctx.fillStyle = css("c2"); ctx.fillText("orange: the model q, one bell curve", 8, 32);
      ctx.fillStyle = css("c1"); ctx.fillText("blue: where forward KL charges · data the model fails to cover", 8, T2 - 18);
      ctx.fillStyle = css("c2"); ctx.fillText("orange: where reverse KL charges · model mass where there is no data", 8, T2 - 3);
    }, "Top: a two-cluster data density and the bell curve being fitted to it. Bottom: where along the axis each direction of KL charges its cost.");
    const refresh = () => { const k = klBoth(m, s); fwd.set(k[0].toFixed(2) + " nats"); rev.set(k[1].toFixed(2) + " nats"); paint(); };
    const sm = slider("mean", -4, 4, 0.05, m, (v) => v.toFixed(2), (v) => { stop(); m = v; refresh(); });
    const ss = slider("width σ", 0.2, 3, 0.01, s, (v) => v.toFixed(2), (v) => { stop(); s = v; refresh(); });
    function stop() { cancelAnimationFrame(raf); }
    function descend(dir) {
      stop();
      const st = { m, ls: Math.log(s), a: [0, 0], b: [0, 0], k: 0 };
      let it = 0;
      const tick = () => {
        const per = reduced() ? 700 : 10;
        for (let i = 0; i < per && it < 700; i++, it++) klStep(st, dir);
        m = st.m; s = Math.exp(st.ls); sm.set(m); ss.set(s); refresh();
        if (it < 700) raf = requestAnimationFrame(tick);
      };
      tick();
    }
    root.appendChild(el("div", { class: "w-row" }, [sm.node, ss.node]));
    root.appendChild(el("div", { class: "w-row" }, [
      button("Minimize forward KL", () => descend(0), true), button("Minimize reverse KL", () => descend(1), true),
      button("Reset", () => { stop(); m = 0.7; s = 1; sm.set(m); ss.set(s); refresh(); }),
    ]));
    root.appendChild(el("div", { class: "w-row" }, [fwd.node, rev.node]));
    refresh();
  };

  // ---------------------------------------------------------------- VAE with a 1D latent (trained offline)
  // vae-data.js holds the result of _tools/train_vae_knot.py: the decoder's mean curve over a grid of z,
  // the encoder mean for some data points, and the learned decoder noise.
  WIDGETS.vae = function (root) {
    const V = window.VAE_KNOT;
    if (!V) { root.textContent = "The VAE data did not load."; return; }
    const K = knot(), cam = camera(), pts = Float64Array.from(V.pts), curve = Float64Array.from(V.curve), nz = V.zs.length;
    const zBin = (z) => Math.max(0, Math.min(HUES - 1, Math.floor((z + 2.4) / 4.8 * HUES)));
    const ptHue = Int32Array.from(V.z, zBin);
    // decoder mean at any z, by interpolating the exported curve
    function decode(z, out, o) {
      const f = Math.max(0, Math.min(nz - 1.001, (z - V.zs[0]) / (V.zs[nz - 1] - V.zs[0]) * (nz - 1))), i = Math.floor(f), r = f - i;
      for (let k = 0; k < 3; k++) out[o + k] = curve[3 * i + k] * (1 - r) + curve[3 * (i + 1) + k] * r;
    }
    const R = rng(5), n = 900, sm = new Float64Array(3 * n), smMean = new Float64Array(3 * n), smHue = new Int32Array(n);
    for (let i = 0; i < n; i++) {
      const z = R.n(); smHue[i] = zBin(z);
      decode(z, smMean, 3 * i);
      for (let k = 0; k < 3; k++) sm[3 * i + k] = smMean[3 * i + k] + V.sigma * R.n();
    }
    // the part of the curve that a standard normal z actually uses
    const lo = V.zs.findIndex((z) => z >= -2.6), hi = V.zs.findIndex((z) => z >= 2.6), seg = curve.subarray(3 * lo, 3 * hi);
    // three views side by side, sharing one camera so they rotate together
    const wrap = el("div", { class: "w-trio" });
    const mk = (title, note, label, render) => {
      const box = el("div", {}, [el("div", { class: "w-cap", text: title })]);
      scene3(box, cam, 1, label, (g) => { g.grid(); render(g); });
      box.appendChild(el("p", { class: "w-note", text: note }));
      wrap.appendChild(box);
    };
    mk("Encoder: latent z", "The real data: two pipes, thin at the ends and thick in the middle, inside a thin ring, with empty space between all three. Each point is coloured by the single number z the encoder turns it into.",
      "The data coloured by the latent value the encoder assigns.",
      (g) => g.cloud(pts, HUE_PAL, ptHue, 1));
    mk("Decoder mean", "Orange: the one point the decoder outputs for each z, traced as z changes. It is one unbroken curve, so it has to cross the empty gaps. Grey: the data.",
      "The decoder's mean as z runs from minus 2.6 to 2.6, over the faint data.",
      (g) => { g.cloud(K.data, [css("ink-3")], null, 0.45, 0.8); g.path(seg, css("c2"), 2.6, 1); });
    mk("Samples", "New points made by the VAE: pick a random z, take the decoder's point, add its noise. The same thickness everywhere, with no taper, and a few points in the gap.",
      "Samples from the VAE, coloured by z.",
      (g) => g.cloud(sm, HUE_PAL, smHue, 1));
    root.appendChild(wrap);

    // cross-section along the pipe: how wide it is and how thick it is, for the data and for the samples
    const BINS = 30;
    const big = new Float64Array(3 * 3000), tmp = [0, 0, 0], R3 = rng(8);
    for (let i = 0; i < 3000; i++) { decode(R3.n(), tmp, 0); for (let k = 0; k < 3; k++) big[3 * i + k] = tmp[k] + V.sigma * R3.n(); }
    const pData = crossSection(K, K.data, BINS), pVae = crossSection(K, big, BINS);
    root.appendChild(el("div", { class: "w-cap", text: "Thickness along the two pipes and the ring", style: "margin-top:14px" }));
    canvas(root, 3.2, (ctx, W, H) => {
      const L = 34, Rm = 10, Tm = 26, Bm = 22, X = (i) => L + (i + 0.5) / BINS * (W - L - Rm), Y = (v) => H - Bm - v / 0.45 * (H - Tm - Bm);
      ctx.strokeStyle = css("rule-2"); ctx.lineWidth = 1; ctx.fillStyle = css("ink-3"); ctx.font = "11px ui-sans-serif,system-ui,sans-serif";
      for (const v of [0, 0.1, 0.2, 0.3, 0.4]) { ctx.globalAlpha = 0.6; ctx.beginPath(); ctx.moveTo(L, Y(v)); ctx.lineTo(W - Rm, Y(v)); ctx.stroke(); ctx.globalAlpha = 1; ctx.textAlign = "right"; ctx.fillText(v.toFixed(1), L - 6, Y(v) + 4); }
      const cut = (f) => L + f * (W - L - Rm), lab = (text, f0, f1) => ctx.fillText(text, (cut(f0) + cut(f1)) / 2, H - 5);
      for (const f of [0.4, 0.8]) { ctx.beginPath(); ctx.moveTo(cut(f), Tm); ctx.lineTo(cut(f), H - Bm); ctx.stroke(); }
      ctx.textAlign = "center"; lab("along the first pipe →", 0, 0.4); lab("along the second pipe →", 0.4, 0.8); lab("around the ring →", 0.8, 1);
      const line = (p, color, dash) => { ctx.setLineDash(dash ? [5, 4] : []); ctx.beginPath(); p.forEach((v, i) => (i ? ctx.lineTo(X(i), Y(v)) : ctx.moveTo(X(i), Y(v)))); ctx.strokeStyle = color; ctx.lineWidth = 2.2; ctx.stroke(); ctx.setLineDash([]); };
      line(pData.radial, css("c1"), false); line(pVae.radial, css("c2"), false);
      // legend
      ctx.textAlign = "left"; ctx.font = "12px ui-sans-serif,system-ui,sans-serif";
      let x = L + 6; const y = 14;
      const key = (text, color) => {
        ctx.strokeStyle = color; ctx.lineWidth = 2.2; ctx.beginPath(); ctx.moveTo(x, y - 4); ctx.lineTo(x + 22, y - 4); ctx.stroke();
        ctx.fillStyle = color; ctx.fillText(text, x + 28, y); x += 36 + ctx.measureText(text).width + 14;
      };
      key("real data", css("c1")); key("VAE samples", css("c2"));
    }, "Line chart: each real pipe is thin at its ends and thick in the middle and the ring is thin all round; the VAE samples are about equally thick everywhere.");
    const sS = stat("decoder noise σ"), sK = stat("KL term"), sR = stat("reconstruction term"), sG = stat("samples in the gap");
    sG.set((100 * (1 - onPipe(K, big, 0.4))).toFixed(1) + "%");
    sS.set(V.sigma.toFixed(2)); sK.set(V.kl.toFixed(2) + " nats"); sR.set((-V.rec).toFixed(2) + " nats");
    root.appendChild(el("div", { class: "w-row" }, [sS.node, sK.node, sR.node, sG.node, spinButton(cam)]));
    camRun(cam);
  };

  // ---------------------------------------------------------------- reverse SDE vs ODE
  WIDGETS.sdeode = function (root) {
    const K = knot(), n = 450, track = 4, STEPS = 300, cam = camera();
    let seed = 3, j = STEPS, t = 1, S, O, pS, pO, R;
    const sTime = stat("time t");
    function init() {
      S = gauss3(n, rng(seed)); O = S.slice(); R = rng(seed + 99); j = 0; t = 1; pS = []; pO = [];
      for (let i = 0; i < track; i++) { pS.push([S[3 * i], S[3 * i + 1], S[3 * i + 2]]); pO.push([O[3 * i], O[3 * i + 1], O[3 * i + 2]]); }
    }
    const wrap = el("div", { class: "w-pair" });
    const mk = (title, get, getP, label) => {
      const box = el("div", {}, [el("div", { class: "w-cap", text: title })]);
      scene3(box, cam, 1, label, (g) => {
        g.grid(); g.target(K, 0.3);
        g.cloud(get(), [css("ink")], null, 0.85);
        getP().forEach((p, i) => {
          g.path(p, css(PATH_COLORS[i]), 1.6);
          g.cloud(p.slice(p.length - 3), [css(PATH_COLORS[i])], null, 2, 2.2);
        });
      });
      wrap.appendChild(box);
    };
    mk("Reverse-time SDE (noise at every step)", () => S, () => pS, "Particles following the stochastic reverse process toward the two pipes and the ring.");
    mk("Probability-flow ODE (deterministic)", () => O, () => pO, "The same particles following the deterministic ODE.");
    root.appendChild(wrap);
    cam.step = () => {
      if (j >= STEPS) return false;
      const t0 = performance.now(), all = reduced(), dt = (1 - 1e-3) / STEPS;
      do {
        const tc = 1 - (1 - 1e-3) * j / STEPS;
        vpReverse3(K, S, tc, dt, false, R); vpReverse3(K, O, tc, dt, true, R); t = tc - dt; j++;
        for (let k = 0; k < track; k++) { pS[k].push(S[3 * k], S[3 * k + 1], S[3 * k + 2]); pO[k].push(O[3 * k], O[3 * k + 1], O[3 * k + 2]); }
      } while (j < STEPS && (all || performance.now() - t0 < 12));
      sTime.set(t.toFixed(2));
      return true;
    };
    root.appendChild(el("div", { class: "w-row" }, [
      button("Play", () => { init(); camRun(cam); }, true),
      button("New noise", () => { seed++; init(); j = STEPS; sTime.set("1.00"); camPaint(cam); }),
      spinButton(cam), sTime.node,
    ]));
    init(); j = STEPS; sTime.set("1.00"); camRun(cam);
  };

  // ---------------------------------------------------------------- flow matching: Euler steps
  WIDGETS.flow = function (root) {
    const K = knot(), NS = [1, 2, 4, 8, 16, 32, 64], cam = camera();
    let idx = 2, res, hue;
    const sOn = stat("samples on the data"), sN = stat("network evaluations");
    scene3(root, cam, 1.25, "Samples and their Euler paths from a noise ball to the two pipes and the ring.", (g) => {
      g.grid(); g.target(K, 0.25);
      res.paths.forEach((p, i) => g.path(p, css(PATH_COLORS[i % 4]), 1, 0.6));
      g.cloud(res.xs, POS_PAL, hue, 1);
    });
    const refresh = () => { res = flowSample3(K, 450, NS[idx], 5, 26); hue = hueOf(K, res.xs); sOn.set(pct(res.onPipe)); sN.set(String(NS[idx])); camPaint(cam); };
    const s = slider("Euler steps", 0, NS.length - 1, 1, idx, (v) => String(NS[v]), (v) => { idx = v; refresh(); });
    root.appendChild(el("div", { class: "w-row" }, [s.node, spinButton(cam)]));
    root.appendChild(el("div", { class: "w-row" }, [sN.node, sOn.node]));
    refresh(); camRun(cam);
  };

  // ---------------------------------------------------------------- DDIM sampler
  WIDGETS.sampler = function (root) {
    const K = knot(), NS = [5, 10, 20, 50, 100], cam = camera();
    let idx = 2, eta = 0, res, hue, pending = 0;
    const sOn = stat("samples on the data"), sN = stat("network evaluations");
    scene3(root, cam, 1.25, "Samples on the two pipes at the chosen step count.", (g) => {
      g.grid(); g.target(K, 0.2);
      g.cloud(res.xs, POS_PAL, hue, 1);
    });
    const compute = () => { res = ddim3(K, NS[idx], eta, 400, 4); hue = hueOf(K, res.xs); sOn.set(pct(res.onPipe)); sN.set(String(NS[idx])); camPaint(cam); };
    const refresh = () => { clearTimeout(pending); pending = setTimeout(compute, 0); };   // let the slider repaint first
    const s1 = slider("sampling steps", 0, NS.length - 1, 1, idx, (v) => String(NS[v]), (v) => { idx = v; refresh(); });
    const s2 = slider("η (noise per step)", 0, 1, 0.05, eta, (v) => v.toFixed(2) + (v === 0 ? " · DDIM" : v === 1 ? " · DDPM" : ""), (v) => { eta = v; refresh(); });
    root.appendChild(el("div", { class: "w-row" }, [s1.node, s2.node]));
    root.appendChild(el("div", { class: "w-row" }, [sN.node, sOn.node, spinButton(cam)]));
    compute(); camRun(cam);
  };

  // ---------------------------------------------------------------- guidance scale
  WIDGETS.guidance = function (root) {
    const K = knot(), cam = camera(), dataCls = Int32Array.from(K.tpar, knotClass);
    let cls = 0, w = 1, xs, pending = 0;
    const sIn = stat("mean p(requested class | x)"), sSp = stat("samples on the outer half of the shape");
    scene3(root, cam, 1.25, "The two pipes and the ring, one class each, with guided samples drawn on top.", (g, ctx) => {
      g.grid();
      g.cloud(K.data, classPal(), dataCls, 0.3, 0.85);
      g.cloud(xs, [css("ink")], null, 1.25, 1.15);
      ctx.font = "12px ui-sans-serif,system-ui,sans-serif"; ctx.textAlign = "left";
      ctx.fillStyle = css("ink-2"); ctx.fillText("faint: data by class · dark: guided samples", 8, 16);
    });
    const compute = () => { xs = ddimVP(K, { n: 400, steps: 40, seed: 6, cls, w }); sIn.set(meanPost(K, xs, cls).toFixed(2)); sSp.set(pct(outerShare(K, xs))); camPaint(cam); };
    const refresh = () => { clearTimeout(pending); pending = setTimeout(compute, 0); };
    const s = slider("guidance scale w", 0, 8, 0.25, w, (v) => v.toFixed(2) + (v === 0 ? " · unconditional" : v === 1 ? " · exact conditional" : ""), (v) => { w = v; refresh(); });
    root.appendChild(el("div", { class: "w-row" }, [
      choice("Requested class", CLASS_NAMES.map((nme, i) => [i, nme]), cls, (v) => { cls = v; refresh(); }), s.node,
    ]));
    root.appendChild(el("div", { class: "w-row" }, [sIn.node, sSp.node, spinButton(cam)]));
    compute(); camRun(cam);
  };

  // ---------------------------------------------------------------- SDEdit
  WIDGETS.sdedit = function (root) {
    const K = knot(), cam = camera(), sketch = sketchLine(300);
    let t0 = 0.2, xs, hue, pending = 0;
    const sOn = stat("samples on the data"), sMv = stat("mean distance from the sketch");
    scene3(root, cam, 1.25, "A straight-line sketch through the two pipes, and the SDEdit output.", (g, ctx) => {
      g.grid(); g.target(K, 0.22);
      g.path(sketch, css("ink"), 2, 0.9);
      g.cloud(xs, POS_PAL, hue, 1.1, 1.1);
      ctx.font = "12px ui-sans-serif,system-ui,sans-serif"; ctx.textAlign = "left";
      ctx.fillStyle = css("ink-2"); ctx.fillText("dark line: the sketch · dots: the output", 8, 16);
    });
    const compute = () => { xs = ddimVP(K, { start: sketch, t0, steps: 40, seed: 9 }); hue = hueOf(K, xs); sOn.set(pct(onPipe(K, xs))); sMv.set(meanMove(xs, sketch).toFixed(2)); camPaint(cam); };
    const refresh = () => { clearTimeout(pending); pending = setTimeout(compute, 0); };
    const s = slider("starting time t₀", 0.02, 1, 0.02, t0, (v) => v.toFixed(2), (v) => { t0 = v; refresh(); });
    root.appendChild(el("div", { class: "w-row" }, [s.node, spinButton(cam)]));
    root.appendChild(el("div", { class: "w-row" }, [sOn.node, sMv.node]));
    compute(); camRun(cam);
  };

  function boot() {
    document.querySelectorAll("[data-demo]").forEach((root) => {
      const f = WIDGETS[root.getAttribute("data-demo")];
      if (!f) return;
      root.textContent = "";
      try { f(root); } catch (e) { root.textContent = "This demo could not start: " + e.message; }
    });
  }
  // stop everything the current page's demos started (used when the page content is swapped in place)
  function teardown() {
    CAMS.forEach((c) => { cancelAnimationFrame(c.raf); c.spin = false; c.step = null; c.paints = []; });
    CAMS.length = 0;
    OBSERVERS.forEach((o) => o.disconnect()); OBSERVERS.length = 0;
  }
  window.Demos = { boot, teardown };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
