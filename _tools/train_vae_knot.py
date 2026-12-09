"""Train a small VAE (1D latent) on the two pipes used across the site and export what the
VAE demo needs to vae-data.js: the decoder's mean curve, encoder means for some data points,
and the learned decoder noise.

    python3 _tools/train_vae_knot.py        # writes vae-data.js in the site root
"""
import json, math, os, sys
import numpy as np
import torch
import torch.nn as nn

torch.manual_seed(0); np.random.seed(0)
KRHO, KLEN, KTURNS, KRMIN, KRMAX, KRING, KRINGR = 0.9, 4.6, 1, 0.05, 0.45, 2.1, 0.12
KSEG = np.array([0, 0.4, 0.8, 1.0])


def seg(u):
    return np.where(u < KSEG[1], 0, np.where(u < KSEG[2], 1, 2))


def pos(u):
    s = seg(u); return (u - KSEG[s]) / (KSEG[s + 1] - KSEG[s])


def radius(u):
    return np.where(seg(u) == 2, KRINGR, KRMIN + (KRMAX - KRMIN) * np.sin(np.pi * pos(u)))


def frames(u):
    """Centre line and two directions spanning the cross-section. Same construction as knotFrame in
    demos.js: two strands spiralling around a common axis on opposite sides, like DNA, and a thin
    ring around their middle. u in [0, 0.4) is the first pipe, [0.4, 0.8) the second, [0.8, 1) the ring."""
    u = np.asarray(u); s = seg(u); v = pos(u); om = 2 * np.pi * KTURNS
    ph = om * (v - 0.5) + np.where(s == 1, np.pi, 0.0); cp, sp, z = np.cos(ph), np.sin(ph), np.zeros_like(ph)
    c = np.stack([KRHO * cp, KLEN * (v - 0.5), KRHO * sp], -1)
    a = np.stack([cp, z, sp], -1)
    t = np.stack([-KRHO * om * sp, KLEN + z, KRHO * om * cp], -1); t /= np.linalg.norm(t, axis=1, keepdims=True)
    b = np.cross(t, a)
    ang = 2 * np.pi * v; ca, sa = np.cos(ang), np.sin(ang); ring = (s == 2)[:, None]
    c = np.where(ring, np.stack([KRING * ca, z, KRING * sa], -1), c)
    a = np.where(ring, np.stack([ca, z, sa], -1), a)
    b = np.where(ring, np.stack([z, z + 1, z], -1), b)
    return c, a, b


def knot(n):
    """Same construction as swissRoll3 in demos.js: two solid pipes with a round cross-section that
    tapers to a point at both ends and bulges in the middle, plus a thin ring enclosing them."""
    u = np.random.rand(4 * n); u = u[(seg(u) == 2) | (np.random.rand(4 * n) * KRMAX <= radius(u))][:n]
    assert len(u) == n
    c, wdir, ndir = frames(u)
    rad = radius(u) * np.sqrt(np.random.rand(n)); ph = 2 * np.pi * np.random.rand(n)
    x = c + (rad * np.cos(ph))[:, None] * wdir + (rad * np.sin(ph))[:, None] * ndir
    return torch.tensor(x, dtype=torch.float32), u


class VAE(nn.Module):
    def __init__(self, h=192):
        super().__init__()
        self.enc = nn.Sequential(nn.Linear(3, h), nn.SiLU(), nn.Linear(h, h), nn.SiLU(), nn.Linear(h, h), nn.SiLU(), nn.Linear(h, 2))
        self.dec = nn.Sequential(nn.Linear(1, h), nn.SiLU(), nn.Linear(h, h), nn.SiLU(), nn.Linear(h, h), nn.SiLU(), nn.Linear(h, 3))
        self.log_sigma_x = nn.Parameter(torch.tensor(-0.5))

    def terms(self, x):
        mu, logvar = self.enc(x).chunk(2, 1)
        z = mu + torch.exp(0.5 * logvar) * torch.randn_like(mu)          # reparameterization
        xh = self.dec(z)
        rec = (-0.5 * ((x - xh) ** 2).sum(1) / torch.exp(2 * self.log_sigma_x) - 3 * self.log_sigma_x - 1.5 * math.log(2 * math.pi))
        kl = 0.5 * (mu ** 2 + logvar.exp() - 1 - logvar).sum(1)
        return rec, kl


steps = int(sys.argv[1]) if len(sys.argv) > 1 else 12000
vae = VAE(); opt = torch.optim.Adam(vae.parameters(), 1e-3)
for i in range(steps):
    x, _ = knot(512)
    rec, kl = vae.terms(x)
    beta = min(1.0, (i + 1) / 3000)                                       # KL warm-up
    loss = (beta * kl - rec).mean()
    opt.zero_grad(); loss.backward(); opt.step()
    if i == int(steps * 0.7):
        for g in opt.param_groups: g["lr"] = 3e-4
    if (i + 1) % 2000 == 0:
        print(f"step {i+1}: -rec {-rec.mean().item():.3f}  kl {kl.mean().item():.3f}  sigma_x {vae.log_sigma_x.exp().item():.3f}", flush=True)

with torch.no_grad():
    x, u = knot(6000)
    rec, kl = vae.terms(x)
    mu, logvar = vae.enc(x).chunk(2, 1)
    zs = torch.linspace(-3.2, 3.2, 260)[:, None]
    curve = vae.dec(zs)
    sig = vae.log_sigma_x.exp().item()
    # how far the decoder's curve is from the pipes' centre lines, and how much of them it covers
    ug = (np.arange(800) + 0.5) / 800; cg, wg, ng = frames(ug)
    cl = torch.tensor(cg, dtype=torch.float32)
    d_curve = torch.cdist(curve, cl).min(1).values
    covered = (torch.cdist(cl, curve).min(1).values < 0.45).float().mean().item()
    inside = (zs[:, 0].abs() < 2)
    print(f"final: -rec {-rec.mean().item():.3f} kl {kl.mean().item():.3f} sigma_x {sig:.3f}")
    print(f"curve->centre line mean dist (|z|<2): {d_curve[inside].mean().item():.3f}; share of centre line within 0.45 of the curve: {covered:.3f}")
    print(f"posterior std mean {torch.exp(0.5*logvar).mean().item():.3f}; z mean {mu.mean().item():.3f} std {mu.std().item():.3f}")
    # which pipe each stretch of z decodes to, and where the curve crosses the gap
    near = torch.cdist(curve, cl).argmin(1).numpy(); side = seg(ug[near])
    flips = [round(zs[i, 0].item(), 2) for i in range(1, len(side)) if side[i] != side[i - 1]]
    print("curve switches pipe at z =", flips, "; z of points far (>0.6) from both centre lines:",
          [round(v, 2) for v in zs[:, 0][d_curve > 0.6].tolist()])
    # thickness (rms distance from the centre line) in six stretches of each pipe, data vs VAE samples
    def thick(pts):
        j = torch.cdist(pts, cl).argmin(1).numpy(); r = np.linalg.norm(pts.numpy() - cg[j], axis=1)
        return [round(float(np.sqrt((r[(j * 15 // 800) == k] ** 2).mean())), 2) for k in range(15)]
    zz = torch.randn(6000, 1); samp = vae.dec(zz) + sig * torch.randn(6000, 3)
    print("thickness data", thick(x)); print("thickness VAE ", thick(samp))
    off = (torch.cdist(samp, x).min(1).values > 0.2).float().mean().item()
    gap = (torch.cdist(samp, x).min(1).values > 0.4).float().mean().item()
    print(f"samples further than 0.2 from any data point: {off:.3f}; further than 0.4 (in the gap): {gap:.3f}")
    n = 700
    out = dict(sigma=round(sig, 4), kl=round(kl.mean().item(), 3), rec=round(-rec.mean().item(), 3),
               zs=[round(v, 3) for v in zs[:, 0].tolist()],
               curve=[round(v, 3) for v in curve.flatten().tolist()],
               pts=[round(v, 3) for v in x[:n].flatten().tolist()],
               z=[round(v, 3) for v in mu[:n, 0].tolist()], covered=round(covered, 3))
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
open(os.path.join(root, "vae-data.js"), "w").write(
    "/* Generated by _tools/train_vae_knot.py: a VAE with a 1D latent trained on the two pipes. */\n"
    "window.VAE_KNOT = " + json.dumps(out, separators=(",", ":")) + ";\n")
print("wrote vae-data.js")
