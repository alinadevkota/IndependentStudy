"""Generate the lecture pages, lectures.css and index.html for the site.
Usage: python3 build.py <site_root>
"""
import html
import time
import os
import struct
import sys

ROOT = sys.argv[1]
SLIDES = "https://kellyyutonghe.github.io/10799S26/assets/slides/"
GH = "https://github.com/alinadevkota/IndependentStudy/blob/main/toy/"
COURSE = "https://kellyyutonghe.github.io/10799S26/schedule/"


def png_size(path):
    with open(path, "rb") as f:
        f.seek(16)
        return struct.unpack(">II", f.read(8))


# Each demo: id, title, extra, slides, idea, img, alt, see, note (optional)
LECTURES = [
    dict(
        n=1, title="Basics of Probabilistic &amp; Generative Modeling",
        pdf="Lecture1_Basics.pdf", video="https://youtu.be/p7Q77S_ZhdA", script="L1_generative_basics.py",
        card="Autoregressive likelihood, a VAE, a GAN, and the two directions of KL.",
        lede="""The lecture sets up generative modeling as fitting a model <span class="m">p<sub>θ</sub></span> to data,
        then tries three ways to train one: maximize the likelihood directly (autoregressive models),
        add latent variables and maximize a lower bound (VAEs), or drop the likelihood and train against a
        discriminator (GANs). The demos below cover the VAE and the divergence that sits behind all three.""",
        demos=[
            dict(id="1a", title="Maximum likelihood is cross-entropy", slides="Slides 9–11 · Attempt 1: maximizing likelihood, chain rule, autoregressive modeling",
                 idea="""The chain rule factors any joint distribution into one-step conditionals,
                 <span class="m">log p(x) = Σ<sub>k</sub> log p(x<sub>k</sub> | x<sub>&lt;k</sub>)</span>, so maximizing likelihood
                 is the same as minimizing a per-position cross-entropy. The data here are 6-bit strings that are mostly
                 sorted (zeros, then ones) with a 5% chance of flipping each bit. A small MLP predicts each bit from the prefix before it.""",
                 img="L1a_autoregressive.png", alt="Bar chart comparing true and model probabilities for the 16 most likely 6-bit strings.",
                 see="""For the 16 most likely strings, the model's probabilities (orange) sit on top of the true frequencies (blue):
                 about 0.11–0.12 for each of the seven sorted strings and about 0.01 for strings with one flipped bit.
                 With only 64 possible strings the likelihood can be checked exactly, which is not possible for images."""),
            dict(id="1b", title="A VAE, and why its samples are blurry", slides="Slides 12–20 · Attempt 2: latent variables, VAE, ELBO (training and sampling continue in Lecture 2, slides 14–19 and 23)",
                 idea="""A VAE encodes each point to a latent <span class="m">z</span>, decodes it back, and maximizes the ELBO:
                 a reconstruction term minus <span class="m">KL(q(z|x) ‖ p(z))</span>. The reparameterization
                 <span class="m">z = μ + σ·ε</span> lets gradients pass through the sampling step. The data are two moons, the
                 latent is one-dimensional, and the decoder is Gaussian with a learned noise level.""",
                 img="L1b_vae.png", alt="Five panels: moons data, encoder means in colour, decoder means, blurry samples, and ELBO terms over training.",
                 see="""The encoder lays the points out along a single coordinate (colour). The decoder mean is therefore a
                 one-dimensional curve, and it has to cross the empty gap between the moons to stay connected. Sampling
                 <span class="m">z ~ N(0,1)</span> and then <span class="m">x ~ p(x|z)</span> gives a thick band around that curve:
                 whatever <span class="m">z</span> cannot explain is averaged into Gaussian noise. This is the 2D version of blurry
                 VAE images. In the last panel the KL term rises to about 3 nats while the reconstruction error falls, so the
                 model is paying KL to store information in <span class="m">z</span>."""),
            dict(id="1c", title="A GAN on eight Gaussians", slides="Slides 21–22 · Attempt 3: generative adversarial networks (failure modes revisited in Lecture 2, slide 24)",
                 idea="""A generator maps noise to samples and a discriminator tries to tell them from real data. There is no
                 likelihood anywhere in the objective. The target is a ring of eight Gaussians, a standard test for mode coverage.""",
                 img="L1c_gan.png", alt="Data and five generator snapshots during GAN training on a ring of eight Gaussians.",
                 see="""After one step the generator outputs a single blob. From 1,200 steps on it reaches the modes around the ring,
                 but each mode is a spike instead of a round cluster, thin streaks of samples connect neighbouring modes through
                 empty space, and the shapes keep changing between snapshots without settling.""",
                 note="""In this run no mode is dropped outright, so what the figure shows is uneven, distorted coverage and
                 unstable training. Full mode collapse, which the lecture describes, does not appear here."""),
            dict(id="1d", title="Forward vs reverse KL", extra=True, slides="Slides 15–16 · How to measure the “difference” between distributions",
                 idea="""The lecture notes that a divergence does not need to be symmetric. This demo fits one Gaussian
                 <span class="m">q</span> to a two-mode target <span class="m">p</span> under each direction of KL.
                 <span class="m">KL(p‖q)</span> is what maximum likelihood minimizes; <span class="m">KL(q‖p)</span> is what
                 variational inference minimizes.""",
                 img="L1d_kl_direction.png", alt="A bimodal target with two fitted Gaussians: a broad one covering both modes and a narrow one on a single mode.",
                 see="""Forward KL gives a wide Gaussian that covers both modes and puts mass in the gap between them, because
                 <span class="m">q</span> is punished wherever <span class="m">p</span> has mass and <span class="m">q</span> does not.
                 Reverse KL locks onto one mode and ignores the other, because <span class="m">q</span> is punished only where it
                 puts mass that <span class="m">p</span> lacks.""",
                 note="""Reverse KL has two local optima on this target. Started narrow, <span class="m">q</span> reaches the
                 one-mode fit shown (0.69 nats). Started with <span class="m">σ = 1</span>, it stalls on a broad fit over both
                 modes (1.12 nats) that looks almost like the forward-KL answer."""),
        ],
    ),
    dict(
        n=2, title="Denoising Diffusion Models",
        pdf="Lecture2_Diffusion.pdf", video="https://youtu.be/H-RbhdiWzto", script="L2_ddpm.py",
        card="Forward noising, a trained noise predictor, reverse trajectories, schedules and ELBO terms.",
        lede="""After listing what goes wrong with autoregressive models, VAEs and GANs, the lecture builds diffusion from
        one idea: destroy data gradually with noise and learn to undo each small step. It starts from the variational bound of
        Sohl-Dickstein et al. and arrives at DDPM, which fixes the reverse variances, predicts the added noise, and trains
        with a simple unweighted loss.""",
        demos=[
            dict(id="2a", title="The forward (noising) process", slides="Slides 25–28 and 34–36 · From noise to data; the forward process in closed form",
                 idea="""The forward process has a closed form at any step:
                 <span class="m">x<sub>t</sub> = √ᾱ<sub>t</sub>·x<sub>0</sub> + √(1−ᾱ<sub>t</sub>)·ε</span>. Here
                 <span class="m">ᾱ<sub>t</sub></span> is the fraction of signal left at step <span class="m">t</span>, under DDPM's linear schedule.""",
                 img="L2a_forward.png", alt="Six panels of a swiss roll being noised from t=0 to t=999.",
                 see="""The roll is still clear at <span class="m">t = 50</span> (<span class="m">ᾱ = 0.97</span>), fuzzy at
                 <span class="m">t = 100</span> (0.895), gone by <span class="m">t = 250</span> (0.52), and looks like a standard
                 Gaussian from <span class="m">t = 500</span> (0.078) on. With this schedule the second half of the chain is spent
                 at nearly pure noise, which is what demo 2d looks at."""),
            dict(id="2b", title="Training a noise predictor and sampling in 1,000 steps", slides="Slides 33–41 · “Can we do things in a simpler way?”, DDPM, DDPM algorithms",
                 idea="""A small MLP <span class="m">ε<sub>θ</sub>(x<sub>t</sub>, t)</span> is trained with DDPM's simple loss,
                 <span class="m">‖ε − ε<sub>θ</sub>(x<sub>t</sub>, t)‖²</span>. Sampling starts from Gaussian noise and applies the
                 learned reverse step 1,000 times, adding fresh noise at every step except the last.""",
                 img="L2b_reverse.png", alt="Six panels of the reverse process from t=999 to t=0 ending in a swiss roll.",
                 see="""The samples look Gaussian down to about <span class="m">t = 300</span>. The spiral appears between
                 <span class="m">t = 150</span> and <span class="m">t = 50</span>, and at <span class="m">t = 0</span> the points
                 lie on the roll. Most of the visible structure is decided in the last 15% of the steps."""),
            dict(id="2c", title="Individual reverse trajectories", extra=True, slides="Slides 40–41 · DDPM sampling",
                 idea="""The same sampler, following 12 individual points instead of the whole cloud. Black dots are the
                 starting noise and red stars are the final samples.""",
                 img="L2c_trajectories.png", alt="Twelve jagged random-walk paths from noise to points on a swiss roll.",
                 see="""Every path is a random walk. It wanders for most of the process and only settles onto the roll near the
                 end. Because noise is injected at each step, the starting point does not determine where a path ends. Compare
                 this with the smooth ODE paths in Lecture 4 (4d) and Lecture 5 (5a)."""),
            dict(id="2d", title="Linear vs cosine noise schedule", extra=True, slides="Looks ahead to Lecture 6, slide 29 · Linear scheduler → cosine scheduler",
                 idea="""The schedule sets how fast signal is destroyed. The cosine schedule of Nichol &amp; Dhariwal spreads the
                 decay evenly; the linear schedule front-loads it. The useful quantity to plot is the log signal-to-noise ratio,
                 <span class="m">log ᾱ<sub>t</sub> / (1−ᾱ<sub>t</sub>)</span>.""",
                 img="L2d_schedules.png", alt="Alpha-bar and log-SNR curves for linear and cosine schedules, plus samples from each.",
                 see="""Under the linear schedule <span class="m">ᾱ<sub>t</sub></span> is essentially zero by
                 <span class="m">t ≈ 600</span>, so about 40% of the steps train and sample at almost pure noise. The cosine
                 schedule keeps signal until close to the end.""",
                 note="""On this 2D problem both schedules produce a clean roll. The difference shows in the curves, not in the
                 samples; it matters more for images, where the wasted steps cost quality."""),
            dict(id="2e", title="Which timesteps the ELBO cares about", extra=True, slides="Slides 29–33 · How do we train this diffusion model: prior, reconstruction and KL matching terms",
                 idea="""The variational bound is a sum of one KL term per timestep,
                 <span class="m">L<sub>t−1</sub> = KL(q(x<sub>t−1</sub> | x<sub>t</sub>, x<sub>0</sub>) ‖ p<sub>θ</sub>(x<sub>t−1</sub> | x<sub>t</sub>))</span>.
                 With fixed variances each term is a weighted noise-prediction error. This demo evaluates every term for the trained model.""",
                 img="L2e_elbo_terms.png", alt="Log-scale plot of the per-timestep ELBO term falling from about 1 nat at small t to 1e-5 at t=1000.",
                 see="""The terms span five orders of magnitude, from about 1 nat at <span class="m">t = 1</span> to about
                 10<sup>−5</sup> at <span class="m">t = 1000</span>. The true bound is dominated by the smallest noise levels.
                 DDPM's simple loss removes the per-step weights, which shifts training effort toward the higher-noise steps
                 that matter more for how samples look."""),
        ],
    ),
    dict(
        n=4, title="Score-Based Models",
        pdf="Lecture4_Score.pdf", video="https://youtu.be/UEJxHpFEb04", script="L4_score_based.py",
        card="Score fields, the pitfalls of Langevin sampling, NCSN, SDE vs ODE, and noise prediction as a score.",
        lede="""Instead of modeling the density, a score-based model learns its gradient,
        <span class="m">∇<sub>x</sub> log p(x)</span>, trains it with denoising score matching, and samples with Langevin
        dynamics. The lecture then shows three ways this fails and one fix for all of them: add Gaussian noise at many
        levels and anneal from large to small. It ends by showing that DDPM and NCSN are the same model and that both become
        an SDE when the number of noise levels goes to infinity.""",
        sim=True,
        demos=[
            dict(id="4a", title="The score field of a mixture", slides="Slides 15 and 29 · Score-based models; Pitfall 3",
                 idea="""The target is two Gaussians at opposite corners with weights 0.9 and 0.1. Arrows show the direction of
                 the exact score on a grid; their lengths are normalized so only direction is visible.""",
                 img="L4a_score_field.png", alt="Arrow field pointing toward two Gaussian modes, split along the diagonal between them.",
                 see="""Each arrow points to the nearer mode, and the field splits along the diagonal between them. Nothing in
                 the directions says that the lower-left mode holds nine times the mass of the other one. That is the root of
                 Pitfall 3."""),
            dict(id="4b", title="Langevin dynamics gets the mixture weights wrong", slides="Slides 23–24, 29 and 34–36 · Langevin dynamics; Pitfall 3; annealed Langevin dynamics",
                 idea="""Langevin sampling repeats <span class="m">x ← x + η·∇log p(x) + √(2η)·z</span>. This demo runs it with
                 the <em>exact</em> score, so any error comes from the sampler alone. It is then compared with annealed Langevin
                 dynamics, which samples from noised versions of the target at 20 noise levels from <span class="m">σ = 6</span>
                 down to 0.01.""",
                 img="L4b_langevin_pitfalls.png", alt="Three scatter plots: true samples, plain Langevin samples with equal modes, annealed Langevin samples matching the truth.",
                 see="""In the true samples, 11% fall in the top-right mode (the target is 10%). Plain Langevin from a uniform
                 start puts 48% there after 1,000 steps: each particle goes to whichever mode is nearer and never crosses the
                 low-density gap. Annealed Langevin gives 11%. At large noise the two modes merge into one distribution where
                 the weights are visible to the score, and the particles carry that split down as the noise shrinks."""),
            dict(id="4c", title="Learned scores fail where there is no data", slides="Slides 21–22, 28, 32 and 37–38 · Denoising score matching; Pitfall 2; adding noise; NCSN",
                 idea="""Denoising score matching only sees points near the data, so the network is never told what the score is
                 elsewhere. One network is trained at a single small noise level (<span class="m">σ = 0.1</span>) and a
                 noise-conditional network (NCSN) at ten levels from 5 down to 0.1. Colour is the relative error against the
                 exact noised score.""",
                 img="L4c_dsm_vs_ncsn.png", alt="Three error heat maps: single-noise DSM, NCSN at small noise, and NCSN at large noise with almost no error.",
                 see="""At <span class="m">σ = 0.1</span> the single-noise network is wrong along the whole low-density band
                 between the modes (mean error 0.28). The NCSN queried at the same small noise is no better there (0.34):
                 conditioning on <span class="m">σ</span> does not create data where there is none. Queried at
                 <span class="m">σ = 0.88</span>, the noised data covers the plane and the error drops to 0.06. Annealed sampling
                 starts at large noise for this reason: that is where the learned score can be trusted everywhere."""),
            dict(id="4d", title="Reverse-time SDE vs probability-flow ODE", slides="Slides 45–53 · Infinite noise scales, Score SDE training and sampling, VP vs VE",
                 idea="""With infinitely many noise levels the forward process becomes an SDE. It can be reversed with a
                 stochastic process or with a deterministic ODE that has the same marginals at every time. Both are run here
                 for 500 steps with the exact score of a three-mode mixture.""",
                 img="L4d_sde_vs_ode.png", alt="Jagged SDE trajectories next to smooth ODE trajectories, both ending on three Gaussian modes.",
                 see="""The SDE paths are jagged random walks and the ODE paths are smooth curves, but both sets of samples land
                 on the three modes (sliced Wasserstein distance to the data 0.139 for the SDE and 0.088 for the ODE). The ODE view is what makes fast solvers possible."""),
            dict(id="4e", title="A DDPM noise predictor is a score model", extra=True, slides="Slides 39–44 · Spot the difference: DDPM vs NCSN; two sides of the same coin",
                 idea="""The lecture shows that the two models differ only in parameterization:
                 <span class="m">∇log p<sub>t</sub>(x) = −ε / σ<sub>t</sub></span>. This demo trains a network on DDPM's noise loss,
                 converts its output to a score, and compares it with the exact score.""",
                 img="L4e_eps_is_score.png", alt="Bar chart of cosine similarity between the converted noise prediction and the exact score at four times, all near 1.",
                 see="""The cosine similarity between <span class="m">−ε<sub>θ</sub>/σ<sub>t</sub></span> and the exact score is
                 above 0.99 at every noise level tested, from <span class="m">t = 0.05</span> to 0.9. The network was never
                 trained on a score, yet it is one."""),
        ],
    ),
    dict(
        n=5, title="Flow Matching",
        pdf="Lecture5_Flow.pdf", video="https://youtu.be/_OOITDB2VCY", script="L5_flow_matching.py",
        card="Conditional flow matching, reflow, the exact marginal velocity, likelihoods and the choice of path.",
        lede="""Flow matching takes the simplest route from noise to data: draw a straight line between a noise sample and a
        data point and regress a velocity field onto its slope. The lecture justifies this with continuous normalizing flows
        and the continuity equation, shows that matching the conditional velocity is the same as matching the marginal one,
        and ends with diffusion as one particular choice of path.""",
        demos=[
            dict(id="5a", title="Conditional flow matching", slides="Slides 10–16 and 44–46 · Linear interpolation; Cond-OT flow matching",
                 idea="""Pick noise <span class="m">x<sub>0</sub></span> and data <span class="m">x<sub>1</sub></span>, form
                 <span class="m">x<sub>t</sub> = t·x<sub>1</sub> + (1−t)·x<sub>0</sub></span>, and train
                 <span class="m">v<sub>θ</sub>(x<sub>t</sub>, t)</span> to predict <span class="m">x<sub>1</sub> − x<sub>0</sub></span>.
                 Sampling integrates <span class="m">dx/dt = v<sub>θ</sub></span> from <span class="m">t = 0</span> to 1 with Euler steps.""",
                 img="L5a_flow_matching.png", alt="Snapshots of a Gaussian flowing into a checkerboard, plus sample trajectories.",
                 see="""The cloud stays close to Gaussian until <span class="m">t = 0.5</span>, and the checkerboard cells separate
                 between 0.75 and 1. The trajectories in the last panel are smooth and deterministic, but they bend: each
                 training pair is a straight line, and the learned field is an average over all pairs passing through a point."""),
            dict(id="5b", title="Reflow: straighter paths, fewer steps", slides="Slides 47–48 · “The marginal flows are not the straightest”; Reflow",
                 idea="""Reflow samples the trained model to get (noise, output) pairs and trains a second model on those pairs.
                 The pairs no longer cross, so the new paths are nearly straight. Quality is the sliced Wasserstein distance
                 (SW) to the data, lower is better.""",
                 img="L5b_reflow.png", alt="Two rows comparing the original and reflowed models at 1, 2 and 4 Euler steps, with their trajectories.",
                 see="""The first model needs many steps: one Euler step collapses everything to the data mean (SW 1.70), and four
                 steps still give a smeared checkerboard (0.44). After one round of reflow a single step gives SW 0.078, the
                 same as four steps (0.077), and the curvature measure falls from 1.56 to 0.000. The reflowed cells are slightly
                 softer than the original data, since the second model learns from the first model's samples."""),
            dict(id="5c", title="The exact marginal velocity memorizes", extra=True, slides="Slides 33–43 · Conditional → marginal probability path and velocity",
                 idea="""For a dataset of five points the marginal velocity has a closed form: a weighted average of the
                 conditional velocities toward each point. No network is involved. The plot integrates that exact field from
                 many noise samples.""",
                 img="L5c_exact_marginal_flow.png", alt="Many thin paths fanning out from the centre and converging on five red training points.",
                 see="""The paths do not cross, and every one ends on one of the five training points. The exact solution of
                 flow matching reproduces the training set and nothing else. New samples come from the network being unable to
                 represent this field exactly."""),
            dict(id="5d", title="Likelihood from a flow", extra=True, slides="Slides 28–29 and 55 · Instantaneous change of variables; density estimation with flow matching",
                 idea="""Along an ODE path the log-density changes at the rate <span class="m">−div v</span>, which gives
                 <span class="m">log p<sub>1</sub>(x<sub>1</sub>) = log p<sub>0</sub>(x<sub>0</sub>) − ∫ div v dt</span>. The left
                 panel checks the formula on a 1D Gaussian where the answer is known. The right panel applies it to the trained
                 2D model.""",
                 img="L5d_likelihood.png", alt="A 1D curve where the integrated log-density matches the exact one, and a 2D log-density map showing a checkerboard.",
                 see="""In 1D the integrated log-density lies on top of the exact curve over the whole range. In 2D the model's
                 log-density map is the checkerboard: about −3 nats inside the cells and below −8 in the gaps. The cost is one
                 divergence evaluation per integration step."""),
            dict(id="5e", title="Diffusion as a choice of path", extra=True, slides="Slides 49–53 · Diffusion vs flow matching; diffusion-path flow matching == diffusion",
                 idea="""Flow matching leaves the interpolation between noise and data open. The straight line is one choice; a
                 cosine interpolation, which behaves like a variance-preserving diffusion, is another. Two models are trained,
                 identical apart from the path.""",
                 img="L5e_path_choice.png", alt="Trajectories for a straight path and a cosine path, and a plot of sample quality against number of Euler steps.",
                 see="""Both reach the same quality at 64 Euler steps. At very few steps the cosine path is ahead on this
                 problem: SW 0.75 against 1.70 at one step and 0.30 against 0.87 at two.""",
                 note="""This runs against the usual expectation that the straight path is the fastest to sample. Straight
                 conditional paths do not give straight marginal paths (5a), and this result holds for one 2D dataset and
                 Euler steps only."""),
        ],
    ),
    dict(
        n=6, title="The Design Space of Diffusion Models &amp; Solvers for Fast Sampling",
        pdf="Lecture6_Fast.pdf", video="https://youtu.be/6-gp8fR9r8w", script="L6_fast_sampling.py",
        card="DDPM vs DDIM, ODE solvers, DDIM's η, parameterizations and where to place the steps.",
        lede="""Vanilla DDPM needs about 1,000 network evaluations per sample. The lecture covers two ways to cut that:
        better samplers (DDIM, then ODE solvers such as Heun and DPM-Solver) and better design choices (schedule, step
        placement, loss weighting, parameterization), following the EDM paper. Every demo here uses the <em>exact</em> noised
        score of a ring of eight Gaussians, with no trained network, so each difference comes from the sampler alone.
        Quality is “on-mode %”: the share of samples within three standard deviations of a mode. The true data scores 99%.""",
        demos=[
            dict(id="6a", title="DDPM vs DDIM as the step count drops", slides="Slides 5–14 · Vanilla DDPM is slow; skipping steps; DDIM",
                 idea="""DDIM uses the predicted clean point <span class="m">x̂<sub>0</sub></span> to jump several timesteps at
                 once, with no noise injected. Both samplers are run at 1,000, 100, 20, 10 and 5 steps.""",
                 img="L6a_ddpm_vs_ddim.png", alt="Two rows of ring-of-Gaussians samples for DDPM and DDIM at five step counts, degrading at 10 and 5 steps.",
                 see="""Both samplers hold 99% on-mode down to 20 steps, fall to 83–84% at 10 steps, where samples smear along
                 the lines between modes, and break down at 5 steps (8% for DDPM, 12% for DDIM).""",
                 note="""With an exact score the two samplers track each other closely here, and DDIM's edge is small. The
                 figure's title claims more than this toy shows; the large gap the lecture describes is for trained models."""),
            dict(id="6b", title="Sampling is ODE solving", slides="Slides 16–24 · Euler, midpoint, Heun, DPM-Solver, solver comparison",
                 idea="""Sampling can be written as solving the probability-flow ODE, so any ODE solver applies. Four are
                 compared by their error against a high-accuracy solution, as a function of the number of network evaluations
                 (NFE). On a log-log plot the slope is the solver's order.""",
                 img="L6b_ode_solvers.png", alt="Log-log error curves for four solvers and their samples at 10 network evaluations.",
                 see="""Euler and DDIM follow a slope of about 1; Heun and DPM-Solver-2 follow a slope of about 2. The curves
                 cross near 16 NFE, and by 128 NFE the second-order solvers have several times lower error. Below the crossing
                 the order does not help: at 10 NFE, DPM-Solver-2 scores 17% on-mode and Heun 100%, with Euler and DDIM at 81–83%.""",
                 note="""A second-order solver takes half as many steps for the same NFE, so its advantage only appears once
                 those steps are small enough."""),
            dict(id="6c", title="DDIM's η: between deterministic and stochastic", slides="Slides 11–13 · Deterministic sampling, and adding the stochasticity back",
                 idea="""DDIM has a parameter <span class="m">η</span> that controls how much fresh noise each step injects:
                 <span class="m">η = 0</span> is deterministic DDIM and <span class="m">η = 1</span> matches DDPM. The sweep uses 20 steps.""",
                 img="L6c_eta_sweep.png", alt="Five nearly identical sample plots for eta from 0 to 1 at 20 steps.",
                 see="""At 20 steps every value of <span class="m">η</span> gives 99% on-mode, and the five panels are hard to
                 tell apart.""",
                 note="""The figure's title says injected noise costs accuracy at small budgets. This sweep does not show that:
                 with an exact score and 20 steps, <span class="m">η</span> has no measurable effect on this metric. A smaller
                 budget or a learned score would be needed to see it."""),
            dict(id="6d", title="ε-, x₀- and v-prediction", slides="Slides 34–36 · Reparameterization; v-prediction",
                 idea="""A network can output the noise, the clean point, or the velocity
                 <span class="m">v = α<sub>t</sub>·ε − σ<sub>t</sub>·x<sub>0</sub></span>. They are equivalent on paper. They
                 differ in how an error in the output turns into an error in <span class="m">x<sub>0</sub></span> and
                 <span class="m">ε</span>, which the first two panels compute and the third checks by adding noise of size 0.1 to each output.""",
                 img="L6d_parameterizations.png", alt="Three log-scale plots of error amplification against log-SNR for three parameterizations.",
                 see="""With ε-prediction a unit output error becomes a 100× error in <span class="m">x<sub>0</sub></span> at
                 high noise (log-SNR ≈ −9). With x₀-prediction the same happens to <span class="m">ε</span> at low noise. With
                 v-prediction both stay at or below 1 everywhere. The measured errors match: ε-prediction's
                 <span class="m">x<sub>0</sub></span> error exceeds 10 at the noisy end, while the other two stay near 0.12."""),
            dict(id="6e", title="Where to put the steps", extra=True, slides="Slide 31 · Spend more sampling time on the more difficult noise levels",
                 idea="""With 10 network evaluations to spend, the steps can be spaced uniformly in time, uniformly in log-SNR,
                 or with EDM's <span class="m">ρ = 7</span> spacing. Each grid is tried with DDIM and with Heun.""",
                 img="L6e_time_schedule.png", alt="Six sample plots: DDIM and Heun on uniform, log-SNR and EDM step grids.",
                 see="""DDIM is fairly insensitive in score (88%, 83%, 85%), though the uniform grid visibly smears samples along
                 the lines between modes. Heun swings from 34% on the uniform grid to 99% on the log-SNR grid and 19% on the EDM
                 grid. The same solver and budget give anything from 19% to 99% depending only on step placement.""",
                 note="""EDM's spacing was tuned for image models and does worst here. Step placement has to be matched to the
                 problem and the solver."""),
        ],
    ),
    dict(
        n=7, title="Guidance &amp; Controllable Generation",
        pdf="Lecture7_Guidance.pdf", video="https://youtu.be/lPipzIG6rkc", script="L7_guidance.py",
        card="Classifier and classifier-free guidance, SDEdit and DPS-style guidance.",
        lede="""Bayes' rule splits a conditional score into the unconditional score plus a guidance term,
        <span class="m">∇log p(x|c) = ∇log p(x) + ∇log p(c|x)</span>. The lecture uses that split to steer a pretrained
        model with a classifier, with a loss on the predicted clean image (DPS, MPGD), with a rough sketch (SDEdit), and with
        classifier-free guidance. The data is three overlapping classes of 2D Gaussians.""",
        demos=[
            dict(id="7a", title="Classifier guidance, and why it equals classifier-free guidance", slides="Slides 10–15 and 46–48 · Classifier guidance; classifier-free guidance",
                 idea="""Classifier guidance adds <span class="m">w·∇log p(c|x<sub>t</sub>)</span> to the score. Classifier-free
                 guidance adds <span class="m">w·[∇log p(x<sub>t</sub>|c) − ∇log p(x<sub>t</sub>)]</span>. By Bayes' rule these are the
                 same quantity. Both are run with exact scores, the same starting noise, and guidance toward class 0.""",
                 img="L7a_classifier_guidance.png", alt="Two rows of samples for guidance scales 0, 1, 3 and 8, identical between classifier and classifier-free guidance.",
                 see="""At <span class="m">w = 0</span> sampling is unconditional and 35% of the mass is class 0. At
                 <span class="m">w = 1</span> the samples are the exact class-0 distribution. At <span class="m">w = 3</span> and 8
                 the cluster shrinks and moves into the corner farthest from the other classes: more class-typical, less
                 diverse. The second row matches the first to within 0.007, which is numerical error."""),
            dict(id="7b", title="Classifier-free guidance with a trained network", slides="Slides 45–51 · Conditional mixed with unconditional; one model with condition dropout",
                 idea="""One network is trained on both tasks by dropping the class label at random during training. At sampling
                 time the two predictions are mixed with scale <span class="m">w</span>. Colour is the requested class.""",
                 img="L7b_cfg_trained.png", alt="Four panels of three-class samples at guidance scales 0, 1, 3 and 7.",
                 see="""At <span class="m">w = 0</span> the label is ignored and the colours are mixed across all three clusters.
                 At <span class="m">w = 1</span> each class is reproduced. At <span class="m">w = 3</span> the classes are tighter
                 and farther apart. At <span class="m">w = 7</span> they are squashed into slivers at the edges and no longer
                 look like the data. This is the over-saturation seen in images at high guidance scales."""),
            dict(id="7c", title="SDEdit: faithful or realistic", slides="Slides 30–41 · Rough drafts as input; SDEdit; the controllability–fidelity trade-off",
                 idea="""SDEdit takes a rough input, noises it up to an intermediate time <span class="m">t<sub>0</sub></span>, and
                 denoises from there. The “sketch” here is a straight line segment (red), which is not something the data
                 contains. Realism is the average log-density under the true data; faithfulness is how far points moved.""",
                 img="L7c_sdedit.png", alt="Six panels of SDEdit outputs at increasing t0 and a trade-off curve of realism against distance from the sketch.",
                 see="""At <span class="m">t<sub>0</sub> = 0.05</span> the output is still the line (moved 0.22, log p −3.83). At
                 <span class="m">t<sub>0</sub> = 0.35</span> realism peaks (−3.08) with a move of 1.51. Beyond
                 <span class="m">t<sub>0</sub> ≈ 0.7</span> the output looks like ordinary data and the sketch is gone (moved
                 3.0 or more). The curve flattens after 0.35: extra noise costs faithfulness and buys no more realism."""),
            dict(id="7d", title="Training-free guidance toward an off-manifold target", slides="Slides 16–22 and 42 · Off-the-shelf classifiers, DPS; guide more during the middle steps",
                 idea="""DPS-style guidance applies a loss to the predicted clean point <span class="m">x̂<sub>0</sub></span> and
                 backpropagates through the denoiser. The loss here is the distance to a target (red star) placed between two
                 classes, where the data has little mass.""",
                 img="L7d_dps_guidance.png", alt="Four panels: no guidance, mild guidance, strong guidance on all steps, and strong guidance on middle steps only.",
                 see="""Unguided samples are on average 2.60 from the target, at log p −3.12. Mild guidance barely moves them
                 (2.10). Strong guidance on every step reaches 0.88, but log p falls to −4.28: the samples have left the data.
                 Strong guidance on the middle steps only gets most of the way (1.04) while losing less realism (−3.87), which
                 is the lecture's first “pro tip”."""),
        ],
    ),
    dict(
        n=9, title="SOTA Diffusion/Flow Models for Text-to-Image Generation",
        pdf="Lecture9_SOTA.pdf", video="https://youtu.be/LHNPAtd7cU4", script="L9_latent_and_text.py",
        card="Latent diffusion in miniature, and why prompts must be built from tokens.",
        lede="""The lecture walks through the design space of modern text-to-image systems such as Stable Diffusion 3 and
        FLUX: an autoencoder that compresses images to a latent space, a diffusion or flow model in that space, a text
        encoder, and a way to feed text into the image model. These toys shrink two of those pieces to 2D.""",
        demos=[
            dict(id="9a", title="Latent diffusion", slides="Slides 11–18 · High-dimensional data; compression via an autoencoder; latent diffusion models",
                 idea="""The data is a swiss roll pushed through a fixed random network into 32 dimensions, standing in for
                 images that lie on a low-dimensional manifold in pixel space. One pipeline trains an autoencoder with a 2D
                 latent, runs flow matching in the latent, and decodes. The other runs flow matching directly in 32D with the
                 same training budget. “NN-dist” is the mean distance from a sample to the nearest real point.""",
                 img="L9a_latent_diffusion.png", alt="Four panels: the autoencoder latent space, real data, decoded latent samples, and smeared samples from the 32D model.",
                 see="""The autoencoder recovers the roll in its latent space. Samples generated in the latent and decoded stay
                 on the manifold (NN-dist 0.087; real data scores 0.120 because of its own noise). The model trained directly in
                 32D smears the inner turns of the roll together and scores 0.164. With the same budget, generating in a small
                 learned space is the easier problem."""),
            dict(id="9b", title="Compositional prompts and how text is injected", extra=True, slides="Slides 28–30, 40 and 43–44 · Text encoders; what CLIP misses; cross-attention",
                 idea="""A “prompt” is two tokens, a shape (ring or blob) and a position (left, right, top, bottom). Seven of
                 the eight combinations are used in training and “ring at top” is held out. Three models differ only in how the
                 prompt is fed in: one ID per whole prompt, a sum of token embeddings, or the same tokens through a
                 cross-attention layer as in Stable Diffusion. The red dashed circle is the target.""",
                 img="L9b_compositional_prompts.png", alt="A three-by-three grid: three conditioning methods on two seen prompts and one unseen prompt.",
                 see="""All three models handle the prompts they were trained on. On the unseen “ring at top”, the prompt-ID
                 model has nothing to go on and draws a large ring in the wrong place. The token-sum model draws a rough ring at
                 the top, composing a shape and a position it has only seen separately. The cross-attention model gets the
                 position right but draws a blob with a tail.""",
                 note="""In this run cross-attention recovers only one of the two attributes, so it does worse than the
                 simpler token sum. What the demo supports is the first comparison: conditioning on reusable tokens generalizes
                 to a new combination, and conditioning on whole-prompt IDs cannot."""),
        ],
    ),
]

# ---------------------------------------------------------------------------
# Curation: each lecture keeps only its most informative figures; the rest are
# replaced by interactive demos (demos.js). Figures not listed stay in toy/outputs.
W = dict  # widget entries
PLAN = {
    1: ["1b",
        W(id="1d", widget="kl", title="Forward vs reverse KL", extra=True,
          slides="Slides 15–16 · How to measure the “difference” between distributions",
          idea="""A divergence does not need to be symmetric. Here the target <span class="m">p</span> is the same
          3D data as above, the two pipes and the ring, and the model <span class="m">q</span> is a single round
          Gaussian, shown as an orange cloud. One blob cannot match three separate pieces, so it has to compromise, and
          the direction of the KL decides how. <span class="m">KL(p‖q)</span> is what maximum likelihood minimizes;
          <span class="m">KL(q‖p)</span> is what variational inference minimizes. Place <span class="m">q</span> on a
          piece, set its width, and let gradient descent minimize either direction from there.""",
          see="""<b>Minimize forward KL</b> always ends in the same place: a wide blob in the middle of everything
          (<span class="m">σ ≈ 0.94</span>, 1.96 nats) that covers both pipes and the ring and all the empty space
          between them, because <span class="m">q</span> is punished wherever <span class="m">p</span> has mass and it
          does not. <b>Minimize reverse KL</b> from the starting position shrinks onto the thick middle of the first
          pipe and ignores everything else (<span class="m">σ ≈ 0.24</span>, 3.2 nats), because
          <span class="m">q</span> is punished only for putting mass where <span class="m">p</span> has none. Put
          <span class="m">q</span> on the ring and it becomes a small bead on the wire
          (<span class="m">σ ≈ 0.12</span>, 4.5 nats). Now set the width to 2 and minimize reverse KL again. It stalls
          on a medium blob straddling the pipes (<span class="m">σ ≈ 0.6</span>, about 6.9 nats), a second, worse local
          optimum. The wide forward-KL answer is the VAE's blur in the demo above; the narrow reverse-KL answer is mode
          collapse.""",
          note="""The forward value is exact up to one constant, the entropy of the data, which is estimated once from
          samples. The reverse value is an average over 256 fixed draws from <span class="m">q</span>, so it is
          accurate to about two decimals."""),
        W(id="1k", widget="kl1d", title="The same comparison in one dimension", extra=True,
          slides="Slides 15–16",
          idea="""A flat version of the demo above. In the top panel the data <span class="m">p</span> (blue) has two
          clusters and the model <span class="m">q</span> (orange) is one bell curve, which cannot match both. The
          bottom panel shows where each direction of KL charges for the mismatch; the size of each shaded area is the
          number in the readout below. Forward KL (blue) charges wherever there is data the model does not cover.
          Reverse KL (orange) charges wherever the model puts mass and there is no data. Drag the sliders and watch
          the two areas change.""",
          see="""At the start the bell sits between the clusters and both directions charge it: blue over the left
          cluster, which it misses, and orange in the valley, where it sits and there is no data.
          <b>Minimize forward KL</b> removes the blue area the only way it can, by widening the bell until it reaches
          both clusters (<span class="m">σ ≈ 2.1</span>, 0.56 nats), and accepts the orange in the valley.
          <b>Minimize reverse KL</b> removes the orange area the only way it can, by shrinking the bell onto one
          cluster (<span class="m">σ ≈ 0.6</span>, 0.69 nats), and accepts a tall blue area over the cluster it
          abandoned. Tall areas are cut off at the top of the panel.""",
          note="""Reverse KL can also get stuck. Set the mean to 0 and the width to 2 and minimize it again: it stalls
          on a broad fit (about 1.14 nats), a worse answer than the one-cluster fit.""")],
    2: [W(id="2a", widget="diffusion", title="The forward and reverse process",
          slides="Slides 25–28 and 33–41 · From noise to data; DDPM · schedules: Lecture 6, slide 29",
          idea="""The forward process has a closed form at any step,
          <span class="m">x<sub>t</sub> = √ᾱ<sub>t</sub>·x<sub>0</sub> + √(1−ᾱ<sub>t</sub>)·ε</span>, where
          <span class="m">ᾱ<sub>t</sub></span> is the share of signal left. The data, here and in every interactive demo on this site, is two separate pipes inside a ring, in three dimensions. Each pipe is solid and curved, with a round cross-section that tapers smoothly to a point at both ends and bulges in the middle, and the two spiral around a common axis on opposite sides, one full turn, like the two strands of DNA. A thin circular ring sits around their middle and encloses them. None of the three pieces touch. So the data has three clusters with empty space between them. Each piece has its own colour, blue for the first pipe, orange for the second and green for the ring, shading from light to dark along it. Drag the timestep to noise it, switch between DDPM's linear schedule and the cosine schedule, and drag the plot to rotate it. Then run the reverse process: 250 ancestral sampling steps from pure noise back to data.""",
          see="""With the linear schedule the shapes are fuzzy by <span class="m">t = 100</span> (<span class="m">ᾱ = 0.90</span>), have lost their detail by 250 (0.52), and at 500 only 8% of the signal remains and everything has merged into one ball, so the second half of the chain is nearly pure noise. The cosine schedule still keeps 49% at <span class="m">t = 500</span>.
          In the reverse run the cloud stays a ball for most of the steps and splits back into the pipes and the ring only near the end, roughly the last 10–20% of timesteps under the linear schedule. Rotate the plot to see the gaps between them.""",
          note="""The reverse run does not use a trained network. It uses the exact denoiser for a smoothed copy of the
          data: points sampled from the pipes and the ring, each widened into a small Gaussian blob. Every other demo uses the same smoothed copy. That is why the samples land on the data but make it look a little thicker than the original.""")],
    4: [W(id="4d", widget="sdeode", title="Reverse-time SDE vs probability-flow ODE",
          slides="Slides 45–53 · Infinite noise scales, Score SDE training and sampling, VP vs VE",
          idea="""With infinitely many noise levels the forward process becomes an SDE. It can be reversed with a
          stochastic process or with a deterministic ODE that has the same distribution at every time. Both run here
          from the same starting noise, for 400 steps, with the exact score of a three-mode mixture. Four particles
          are traced in colour.""",
          see="""The SDE paths are jagged random walks and the ODE paths are smooth curves. The same starting point
          usually ends on a different mode under the two, yet both clouds fill the three dashed targets equally well
          (98–99% of samples on a mode). Same marginals, different paths. The ODE view is what makes fast solvers possible.""")],
    5: [W(id="5a", widget="flow", title="Flow matching, and why it needs many steps",
          slides="Slides 10–16 and 33–46 · Linear interpolation; conditional → marginal velocity; Cond-OT flow matching",
          idea="""Flow matching draws a straight line from a noise sample <span class="m">x<sub>0</sub></span> to a data
          point <span class="m">x<sub>1</sub></span> and trains <span class="m">v<sub>θ</sub></span> to predict
          <span class="m">x<sub>1</sub> − x<sub>0</sub></span>. What the network converges to is the marginal velocity,
          the average over every line passing through a point. For a Gaussian mixture that average has a closed form,
          so this demo integrates the exact field with Euler steps and no network.""",
          see="""With one step every sample lands on the mean of the data: at <span class="m">t = 0</span> the noise says
          nothing about which mode to go to, so the average velocity points at the centre. Two steps put 36% of samples
          on a mode, four steps 92%, and 16 or more about 98%. The traced paths bend early and straighten later. Each
          training line is straight but the marginal paths are not, which is the problem reflow addresses below."""),
        "5b"],
    6: [W(id="6a", widget="sampler", title="How few steps can the sampler take?",
          slides="Slides 5–14 · Vanilla DDPM is slow; skipping steps; adding the stochasticity back; DDIM",
          idea="""DDIM uses the predicted clean point <span class="m">x̂<sub>0</sub></span> to jump many timesteps at
          once. Its parameter <span class="m">η</span> sets how much fresh noise each step injects:
          <span class="m">η = 0</span> is deterministic DDIM and <span class="m">η = 1</span> matches DDPM. The sampler runs
          on a ring of eight Gaussians with the exact score, so every artifact comes from the sampler.""",
          see="""From 1,000 steps down to 20 nothing changes: 98–99% of samples sit on a mode. At 10 steps it drops to
          about 90% and samples smear along the lines between modes. At 5 steps it falls below 50%.""",
          note="""With an exact score, <span class="m">η</span> barely matters here (48% at <span class="m">η = 0</span>
          against 41% at <span class="m">η = 1</span> with 5 steps). The large gap usually reported between DDIM and DDPM is for trained models."""),
        "6b", "6d"],
    7: [W(id="7a", widget="guidance", title="The guidance scale",
          slides="Slides 10–15 and 45–51 · Classifier guidance; classifier-free guidance",
          idea="""Classifier guidance adds <span class="m">w·∇log p(c|x<sub>t</sub>)</span> to the score.
          Classifier-free guidance adds <span class="m">w·[∇log p(x<sub>t</sub>|c) − ∇log p(x<sub>t</sub>)]</span>. By
          Bayes' rule these are the same quantity, so with exact scores, as here, one slider covers both. Pick a class
          and raise <span class="m">w</span>.""",
          see="""At <span class="m">w = 0</span> sampling ignores the class and a third of the samples match it. At
          <span class="m">w = 1</span> the samples are exactly that class's distribution (spread 0.81). Beyond that the
          class is already certain, and extra guidance only shrinks the cloud and pushes it away from the other
          classes: spread 0.57 at <span class="m">w = 3</span> and 0.42 at <span class="m">w = 8</span>. More typical,
          less diverse, and no longer the data distribution. This is the over-saturation seen in images at high
          guidance scales."""),
        "7c"],
    9: ["9a", "9b"],
}
for L in LECTURES:
    by_id = {d["id"]: d for d in L["demos"]}
    L["demos"] = [by_id[x] if isinstance(x, str) else x for x in PLAN[L["n"]]]
CARDS = {
    1: "A VAE and why it blurs, and the two directions of KL.",
    2: "Noise a swiss roll and denoise it again, under linear and cosine schedules.",
    4: "The three pitfalls of score-based sampling, and the reverse SDE against the probability-flow ODE.",
    5: "Why flow matching needs many steps, and how reflow straightens the paths.",
    6: "DDIM with fewer and fewer steps, ODE solver order, and ε-, x₀- and v-prediction.",
    7: "The guidance scale, and SDEdit: editing from a rough sketch.",
    9: "Latent diffusion in miniature, and why prompts must be built from tokens.",
}
for L in LECTURES:
    L["card"] = CARDS[L["n"]]


# ---------------------------------------------------------------------------
# Minimal text: one line per lecture, one line of setup and one of takeaway per demo.
MIN_LEDE = {
    1: "Three ways to train a generative model: maximum likelihood, latent variables (VAE) and adversarial training (GAN).",
    2: "Destroy data gradually with noise, then learn to undo each step.",
    4: "Learn the gradient of the log-density and sample by following it, with noise added at many levels.",
    5: "Regress a velocity field along straight lines from noise to data.",
    6: "Fewer network evaluations per sample, through better samplers and better design choices.",
    7: "Steer a pretrained model by adding a guidance term to its score.",
    9: "Modern text-to-image systems: an autoencoder, a flow model in its latent space, and a text encoder.",
}
MIN = {  # id: (slides, setup, takeaway)
    "1b": ("Slides 12–20", "A VAE on the two pipes and the ring with a one-dimensional latent.",
           """The decoder mean is a 1D curve. Whatever <span class="m">z</span> cannot explain becomes Gaussian noise, so the samples form a blurry band."""),
    "1k": ("Slides 15–16", "One bell curve fitted to a two-hump target.", "Forward KL covers both humps; reverse KL picks one."),
    "1d": ("Slides 15–16", """Fit one Gaussian <span class="m">q</span> to the 3D data <span class="m">p</span> under each direction of KL.""",
           "Forward KL covers both modes. Reverse KL locks onto one, or stalls on a broad fit when started wide (mean 0, width 2)."),
    "2a": ("Slides 25–41", "Drag the timestep to noise a swiss roll, then run the reverse process.",
           """The linear schedule leaves 8% of the signal at <span class="m">t = 500</span>; cosine leaves 49%. In reverse, the spiral appears only in the last steps. The reverse run uses the exact denoiser for the grey training points, not a trained network, so samples land on them."""),
    "4d": ("Slides 45–53", "The same noise, reversed by a stochastic SDE and by a deterministic ODE, with the exact score.",
           "Jagged paths against smooth ones, yet both clouds fill the three modes: same marginals, different paths."),
    "5a": ("Slides 10–16, 33–46", "Euler sampling with the exact marginal velocity of a five-mode target, no network.",
           "One step sends every sample to the data mean; four steps put 92% on a mode. The paths bend, so few steps fail."),
    "5b": ("Slides 47–48", "Reflow retrains on the model's own (noise, sample) pairs. SW is the sliced Wasserstein distance to the data, lower is better.",
           "Paths become straight, and one Euler step matches four (SW 0.078 and 0.077). Before reflow: 1.70 and 0.44."),
    "6a": ("Slides 5–14", """DDIM on a ring of eight Gaussians with the exact score. <span class="m">η = 0</span> is deterministic DDIM; <span class="m">η = 1</span> matches DDPM.""",
           """Quality holds down to 20 steps, drops to about 90% at 10 and below 50% at 5. With an exact score, <span class="m">η</span> barely matters."""),
    "6b": ("Slides 16–24", "Four ODE solvers, compared by error against the number of network evaluations (NFE).",
           "Euler and DDIM improve at slope 1, Heun and DPM-Solver-2 at slope 2. The second-order solvers only win above about 16 NFE."),
    "6d": ("Slides 34–36", """How an error in the network output turns into an error in <span class="m">x<sub>0</sub></span> and <span class="m">ε</span>.""",
           """ε-prediction blows up <span class="m">x<sub>0</sub></span> at high noise, x₀-prediction blows up <span class="m">ε</span> at low noise, and v-prediction keeps both bounded."""),
    "7a": ("Slides 10–15, 45–51", "Exact-score guidance toward one class. Classifier and classifier-free guidance coincide here.",
           """<span class="m">w = 0</span> ignores the class and <span class="m">w = 1</span> is the exact conditional. Higher <span class="m">w</span> shrinks the cloud and pushes it away from the other classes."""),
    "7c": ("Slides 30–41", """SDEdit: noise a rough sketch (red line) up to time <span class="m">t<sub>0</sub></span>, then denoise.""",
           """Small <span class="m">t<sub>0</sub></span> stays faithful but unrealistic; large <span class="m">t<sub>0</sub></span> is realistic but loses the sketch. Realism peaks near <span class="m">t<sub>0</sub> = 0.35</span>."""),
    "9a": ("Slides 11–18", "Flow matching in a 2D autoencoder latent against flow matching directly in 32D, same training budget. NN-dist is the mean distance to the nearest real point.",
           "Latent samples stay on the manifold (NN-dist 0.087). The 32D model smears it (0.164)."),
    "9b": ("Slides 28–30, 40–44", "Prompts are (shape, position) pairs, and “ring at top” is never seen in training. Rows: one ID per prompt, summed token embeddings, cross-attention.",
           "The prompt-ID model fails on the unseen prompt. Token embeddings compose a rough ring at the top; cross-attention gets only the position."),
}
for L in LECTURES:
    for d in L["demos"]:
        d["slides"] = MIN[d["id"]][0]     # short slide reference; full notes are kept
        d.pop("extra", None)


ORDER = [L["n"] for L in LECTURES]


# ---------------------------------------------------------------------------
# Pages are organised by concept, not by lecture.
ALL = {d["id"]: d for L in LECTURES for d in L["demos"]}
M = '<span class="m">'

# ---------------------------------------------------------------------------
# One running example: every interactive demo uses the same two 3D pipes inside a ring.
PIPE = ("the two pipes and the ring")
UNIFORM = {
    "1b": dict(
        widget="vae",
        idea="""A VAE encodes each point to a latent <span class="m">z</span>, decodes it back, and maximizes the ELBO:
        a reconstruction term minus <span class="m">KL(q(z|x) ‖ p(z))</span>. The data is the two pipes and the ring used
        throughout this site, the latent is one-dimensional, and the decoder is Gaussian with a learned noise level.
        The network was trained beforehand; the three views show what it learned, and they rotate together.""",
        see="""<strong>Encoder.</strong> Colour is the latent each point is sent to. One number has to cover three
        separate pieces, and the encoder does it by cutting them up: the first pipe gets mostly negative
        <span class="m">z</span>, the second mostly positive, and the ring is squeezed into the middle, with stretches
        of all three interleaved. <strong>Decoder mean.</strong> With one number to work from, the decoder can only
        draw a curve (orange), and it tries to trace the centre line of every piece, 0.12 away on average. But the
        prior <span class="m">N(0,1)</span> has no holes and the decoder is continuous, so the curve cannot stop on
        one piece and restart on another: it jumps between pieces nine times, each time cutting straight across
        empty space. <strong>Samples.</strong> Draw <span class="m">z ~ N(0,1)</span>, decode, and add the decoder's
        Gaussian noise (<span class="m">σ = 0.24</span>). Two things go wrong. First, the separation is not
        respected: 9% of the samples land in the gaps, where there is no data at all. Second, everything about a
        point other than its position along a piece is something <span class="m">z</span> cannot explain, including
        how far it is from the centre line, which is what makes a pipe thick or the ring thin. All of that is replaced
        by the same round fuzz. Compare the first plot with the third: the pipes taper to a point at each end and the
        ring is a thin wire, and the output is about the same thickness everywhere. <strong>Chart.</strong> The real
        pipes' thickness rises from 0.07 at the ends to 0.32 in the middle, and the ring's is 0.09 all the way round.
        The VAE's output stays near 0.37 everywhere, four times too thick on the ring, and a third of its points
        (33%) are not on the data. This is the 3D version of blurry VAE images. The model pays 3.3 nats of KL to
        store the piece and the position along it in <span class="m">z</span>."""),
    "4d": dict(
        idea="""With infinitely many noise levels the forward process becomes an SDE. It can be reversed with a
        stochastic process or with a deterministic ODE that has the same distribution at every time. Both run here
        from the same starting noise, for 300 steps, with the exact score of the two pipes and the ring (shown faintly). Four
        particles are traced in colour, and the two views rotate together.""",
        see="""The SDE paths are jagged random walks and the ODE paths are smooth curves. The same starting point
        usually ends on a different part of the data under the two, sometimes on a different piece, yet both clouds fill
        the pipes and the ring equally well (97–98% of samples on the data in each). Same marginals, different paths. The ODE view is what makes fast solvers possible."""),
    "5a": dict(
        idea="""Flow matching draws a straight line from a noise sample <span class="m">x<sub>0</sub></span> to a data
        point <span class="m">x<sub>1</sub></span> and trains <span class="m">v<sub>θ</sub></span> to predict
        <span class="m">x<sub>1</sub> − x<sub>0</sub></span>. What the network converges to is the marginal velocity,
        the average over every line passing through a point. For the two pipes and the ring that average has a closed form,
        so this demo integrates the exact field with Euler steps and no network.""",
        see="""With one step every sample lands on the mean of the data, a single dot in the empty space between the two pipes: at
        <span class="m">t = 0</span> the noise says nothing about which piece to go to, so the average velocity
        points at the centre. Two steps put 44% of samples on the data, four steps 85%, and eight or more about 97%.
        The traced paths bend early and straighten later. Each training line is straight but the marginal paths are
        not, which is the problem reflow addresses below."""),
    "6a": dict(
        idea="""DDIM uses the predicted clean point <span class="m">x̂<sub>0</sub></span> to jump many timesteps at
        once. Its parameter <span class="m">η</span> sets how much fresh noise each step injects:
        <span class="m">η = 0</span> is deterministic DDIM and <span class="m">η = 1</span> matches DDPM. The sampler runs
        on the two pipes and the ring with the exact score, so every artifact comes from the sampler.""",
        see="""From 100 steps down to 20 nothing changes: 96–98% of samples sit on the data. At 10 steps it drops to 80%, and at 5 steps to about 46%, with samples left hanging between the pipes and the ring, and the thin ring blurred.""",
        note="""With an exact score, <span class="m">η</span> makes little difference here (46–54% at 5 steps for any value). The large gap usually reported between DDIM and DDPM is for trained models."""),
    "7a": dict(
        idea="""Classifier guidance adds <span class="m">w·∇log p(c|x<sub>t</sub>)</span> to the score.
        Classifier-free guidance adds <span class="m">w·[∇log p(x<sub>t</sub>|c) − ∇log p(x<sub>t</sub>)]</span>. By
        Bayes' rule these are the same quantity, so with exact scores, as here, one slider covers both. The two pipes are classes A and B
        and the ring is class C. Pick one and raise <span class="m">w</span>.""",
        see="""At <span class="m">w = 0</span> sampling ignores the class and the samples cover all three pieces. At
        <span class="m">w = 1</span> they are exactly that piece's distribution (for class A,
        about 42% on the outer half of the pipe, the side facing away from the other strand). Beyond that the class is already certain, and extra guidance only pushes samples
        farther from the other classes. For a pipe the other strand is on the inner side,
        so the inner side empties and the samples crowd onto the outer one: 52% on the outer half at
        <span class="m">w = 3</span> and 80% at <span class="m">w = 8</span>. The ring, class C, has both pipes inside it and is pushed outward harder: 94% on its outer half at <span class="m">w = 3</span>, and at <span class="m">w = 8</span> a fifth of the samples have left the ring altogether. More unmistakably the requested class, less
        diverse, and no longer the data distribution. This is the over-saturation seen in images at high guidance
        scales."""),
    "7c": dict(
        widget="sdedit",
        idea="""SDEdit takes a rough input, noises it up to an intermediate time <span class="m">t<sub>0</sub></span>, and
        denoises from there. The “sketch” here is a straight line through the middle of the shape, which is not something the data
        contains: only 23% of it happens to lie on the data.""",
        see="""At <span class="m">t<sub>0</sub> = 0.02</span> the output is still mostly the line (31% on the data). By <span class="m">t<sub>0</sub> = 0.1</span>, 81% of the points have been pulled onto the nearest piece, having moved 0.58 on average, and by 0.2 it is 93%. Past that the output is as realistic as it will get, and more
        noise only moves points farther from where the sketch put them: 1.0 at 0.2, 1.9 at 0.5, and 2.2 at
        <span class="m">t<sub>0</sub> = 1</span>, where the sketch has no influence left. Extra noise costs
        faithfulness and buys no more realism."""),
}
for _id, _o in UNIFORM.items():
    _d = ALL[_id]
    _d.pop("note", None)
    _d.update(_o)
    if "widget" in _o:
        _d.pop("img", None); _d.pop("alt", None)

CONCEPTS = [
    dict(slug="foundations", nav="Foundations", title="Foundations", sub="Latent variables and KL divergence", demos=["1b", "1d", "1k"],
         card="A VAE on two pipes inside a ring and why it blurs and bridges the gaps, and the two directions of KL divergence.",
         lede=f"""A generative model fits a distribution {M}p<sub>θ</sub></span> to data. Before diffusion, the main routes were
         to maximize the likelihood directly, to add latent variables and maximize a lower bound (VAEs), or to train
         against a discriminator (GANs). Two ideas from that toolbox carry through everything else on this site: the
         variational bound, and the KL divergence it is built on."""),
    dict(slug="diffusion", nav="Diffusion", title="Diffusion", sub="Noising and denoising", demos=["2a", "6d"],
         card="Noise two 3D pipes inside a ring and denoise them again, and what the network should predict: noise, data or velocity.",
         lede="""Diffusion destroys data gradually with Gaussian noise and learns to undo each small step. DDPM made this
         practical by fixing the reverse variances, predicting the added noise, and training with a simple unweighted loss."""),
    dict(slug="score-based-models", nav="Score models", title="Score-based models", sub="Learning the gradient of the density", demos=["4d"], sim=True,
         card="The three pitfalls of score-based sampling, and the reverse SDE against the probability-flow ODE on the same shape.",
         lede=f"""Instead of modeling the density, a score-based model learns its gradient,
         {M}∇<sub>x</sub> log p(x)</span>, trains it with denoising score matching, and samples with Langevin dynamics.
         This fails in three ways, and one fix handles all of them: add Gaussian noise at many levels and anneal from
         large to small. With infinitely many noise levels the process becomes an SDE."""),
    dict(slug="flow-matching", nav="Flow matching", title="Flow matching", sub="Straight paths from noise to data", demos=["5a", "5b"],
         card="Why flow matching needs many steps, and how reflow straightens the paths.",
         lede="""Flow matching takes the simplest route from noise to data: draw a straight line between a noise sample
         and a data point and regress a velocity field onto its slope. Matching these per-pair velocities is equivalent
         to matching the marginal velocity field, and diffusion turns out to be one particular choice of path."""),
    dict(slug="fast-sampling", nav="Fast sampling", title="Fast sampling", sub="Fewer steps with DDIM and ODE solvers", demos=["6a", "6b"],
         card="DDIM with fewer and fewer steps, and why higher-order ODE solvers converge faster.",
         lede="""Vanilla DDPM needs about 1,000 network evaluations per sample. DDIM cuts that by skipping steps, and
         because sampling can be written as an ODE, solvers such as Heun and DPM-Solver cut it further. The interactive demo uses the <em>exact</em> noised score of the two pipes and the ring, with no trained network, so each difference comes from the sampler alone."""),
    dict(slug="guidance", nav="Guidance", title="Guidance", sub="Controllable generation", demos=["7a", "7c"],
         card="The guidance scale, and SDEdit: editing from a rough sketch.",
         lede=f"""Bayes' rule splits a conditional score into the unconditional score plus a guidance term,
         {M}∇log p(x|c) = ∇log p(x) + ∇log p(c|x)</span>. That split makes it possible to steer a pretrained model
         with a classifier, with a loss on the predicted clean image, with a rough sketch (SDEdit), or with
         classifier-free guidance."""),
    dict(slug="text-to-image", nav="Text-to-image", title="Text-to-image", sub="Latent diffusion and text conditioning", demos=["9a", "9b"],
         card="Latent diffusion in miniature, and why prompts must be built from tokens.",
         lede="""Modern text-to-image systems such as Stable Diffusion 3 and FLUX combine an autoencoder that compresses
         images to a latent space, a diffusion or flow model in that space, a text encoder, and a way to feed text into
         the image model. These toys shrink two of those pieces to 2D."""),
]
for C in CONCEPTS:
    C["demos"] = [ALL[i] for i in C["demos"]]
GROUPS = [("Foundations", ["foundations"]),
          ("Generative models", ["diffusion", "score-based-models", "flow-matching"]),
          ("Sampling and control", ["fast-sampling", "guidance"]),
          ("Text-to-image models", ["text-to-image"])]
BY_SLUG = {C["slug"]: C for C in CONCEPTS}

CSS = """/* Styles for the home page list, figures and interactive demos.
   The page shell (masthead, typography, footer) comes from the academicpages theme;
   the list rows, chips and pill controls follow the look of alinadevkota.github.io. */
:root{
  --sec-text:#696f75; --row-hover:#f2f2f3;
  --d-card:#fff; --d-sunk:#f2f3f3; --d-ink:#494e52; --d-ink-2:#696f75; --d-ink-3:#8f9498;
  --d-rule:#e4e6e7; --d-rule-2:#bdc1c4; --d-accent:#2f7f93; --d-on-accent:#fff;
  --c1:#2f6fd0; --c2:#cc5a2b; --c3:#2e7d5b; --walker:#7a3fc4;
}
html[data-theme="dark"]{
  --sec-text:#bcc0c4; --row-hover:#525254;
  --d-card:#3b3c3e; --d-sunk:#2f3032; --d-ink:#e8eaec; --d-ink-2:#bcc0c4; --d-ink-3:#969a9e;
  --d-rule:#5a5c5f; --d-rule-2:#74777a; --d-accent:#7fc8da; --d-on-accent:#10222a;
  --c1:#7fb1f7; --c2:#f39a6a; --c3:#6fcfa3; --walker:#c19cf7;
}
.m{font-family:"Cambria Math",Cambria,"STIX Two Math","Times New Roman",serif;font-style:italic;font-size:1.06em;white-space:nowrap}
.m sub,.m sup{font-size:.72em;line-height:0}
.lede{font-size:1.08em;line-height:1.65}

/* pages without the author sidebar: one centred column */
@media (min-width:925px){
  .page.page--centered{float:none;width:100%;max-width:860px;margin-left:auto;margin-right:auto;padding-left:0;padding-right:0}
}

/* ---- landing page: centred profile */
.hero{display:flex;flex-direction:column;align-items:center;text-align:center;margin:.6em auto 2.6em;max-width:40em}
.hero__photo{width:190px;height:190px;border-radius:50%;object-fit:cover;border:1px solid var(--global-border-color);padding:5px;margin:0 0 1.1em;
  box-shadow:0 8px 24px rgba(0,0,0,.10)}
.page__content .hero__name{margin:0;padding:0;border:0;font-size:1.75em;line-height:1.2}
.page__content .hero__role{margin:.25em 0 0;font-size:1em;color:var(--sec-text)}
.page__content .hero__facts{list-style:none;display:flex;flex-wrap:wrap;justify-content:center;gap:.2em 1.5em;margin:.55em 0 0;padding:0;font-size:.84em;color:var(--sec-text)}
.page__content .hero__facts li{margin:0}
.hero__facts i{margin-right:.45em}
.page__content .hero__intro{margin:1.2em 0 0;font-size:.9em;line-height:1.65;color:var(--sec-text)}
.hero__links{justify-content:center;margin-top:1.15em !important}
.hero__links a{font-size:.8em;padding:.3em .85em !important}
.hero__links i{margin-right:.45em}
.chips{display:flex;flex-wrap:wrap;gap:.45em;margin:0;padding:0;list-style:none}
.chips a{display:inline-block;padding:.16em .7em;border:1px solid var(--global-dark-border-color);border-radius:3px;
  font-size:.72em;font-weight:600;line-height:1.5;text-decoration:none;color:var(--global-link-color)}
.chips a:hover{border-color:var(--global-link-color);text-decoration:none}

/* ---- landing page: one wide card per independent study */
.studies{display:grid;gap:1.4em;margin:1.2em 0 2em}
.study{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);border:1px solid var(--global-border-color);border-radius:8px;overflow:hidden;
  background:var(--d-card);transition:box-shadow .15s,border-color .15s}
.study:hover{box-shadow:0 8px 24px rgba(0,0,0,.10);border-color:var(--global-dark-border-color)}
.study__thumb{display:block;background:#f2f3f3;line-height:0;border-right:1px solid var(--global-border-color)}
.study__thumb img{display:block;width:100%;height:100%;object-fit:cover;border-radius:0}
.study__text{padding:1.3em 1.5em 1.4em;display:flex;flex-direction:column;align-items:flex-start}
.page__content .study__title{margin:0 0 .4em;padding:0;border:0;font-size:1.2em;line-height:1.3}
.study__title a{color:var(--global-text-color);text-decoration:none}
.study__title a:hover{color:var(--global-link-color);text-decoration:none}
.page__content .study__body{margin:0 0 1em;font-size:.84em;line-height:1.6;color:var(--sec-text)}
.study .chips a{font-size:.72em}
.page__content a.study__go{margin-top:1.2em;padding:.45em 1.1em;border-radius:4px;background:var(--d-accent);color:var(--d-on-accent);font-size:.82em;font-weight:600;text-decoration:none}
.page__content a.study__go:hover{filter:brightness(.92);text-decoration:none}
@media (max-width:640px){
  .study{grid-template-columns:1fr}
  .study__thumb{border-right:0;border-bottom:1px solid var(--global-border-color)}
}
@media (prefers-reduced-motion:reduce){.study{transition:none}}

/* ---- breadcrumb and page header (study overview and topic pages) */
.crumbs{display:flex;flex-wrap:wrap;align-items:center;gap:.15em .5em;margin:0 0 1.1em;font-size:.74em;color:var(--sec-text)}
.page__content .crumbs a{color:var(--sec-text);text-decoration:none}
.page__content .crumbs a:hover{color:var(--global-link-color);text-decoration:underline}
.crumbs [aria-current]{color:var(--global-text-color);font-weight:600}
.crumbs__sep{opacity:.6}
.head{margin:0 0 1.1em;padding:0 0 .9em;border-bottom:1px solid var(--global-border-color);position:relative}
.head::after{content:"";position:absolute;left:0;bottom:-1px;width:3.2em;height:3px;background:var(--d-accent)}
.page__content .head .page__title{margin:0;padding:0;border:0;font-size:2em;line-height:1.2}
.page__content .head__sub{margin:.3em 0 0;font-size:1.02em;color:var(--sec-text)}
.page__content .doc__index-head a{color:inherit;text-decoration:none}
.page__content .doc__index-head a:hover{color:var(--global-link-color)}

/* ---- credit for the course the notes are based on */
.source{display:flex;align-items:center;gap:.9em;margin:2.6em 0 0;padding:.85em 1.1em;border:1px solid var(--global-border-color);
  border-left:3px solid var(--d-accent);border-radius:4px;background:var(--d-sunk)}
.source i{font-size:1.15em;color:var(--d-accent)}
.page__content .source p{margin:0;font-size:.82em;line-height:1.55;color:var(--sec-text)}

/* ---- header bar: the outside link sits apart from the site's own pages */
.masthead__menu-item--ext{border-left:1px solid var(--global-border-color)}
.masthead__menu-item--ext i{margin-left:.45em;font-size:.72em;opacity:.7}

/* ---- study overview: one row per concept (thumbnail, title, summary, links to its demos) */
.topics{margin:0}
.topic{display:grid;grid-template-columns:168px minmax(0,1fr);gap:0 1.4em;align-items:start;
  padding:1.15em .6em;border-bottom:1px solid var(--global-border-color);transition:background-color .15s}
.topic:hover{background:var(--row-hover)}
.topic__thumb{display:block;border:1px solid var(--global-border-color);border-radius:3px;overflow:hidden;background:#f2f3f3;line-height:0}
.topic__thumb img{display:block;width:100%;height:auto;border-radius:0}
.page__content .topic__title{margin:0 0 .3em;padding-bottom:0;border-bottom:0;font-size:1.02em;line-height:1.3;font-weight:bold}
.topic__title a{color:var(--global-text-color);text-decoration:none}
.topic__title a:hover{color:var(--global-link-color);text-decoration:none}
.page__content .topic__body{margin:0 0 .7em;font-size:.82em;line-height:1.55;color:var(--sec-text)}
@media (max-width:560px){
  .topic{grid-template-columns:96px minmax(0,1fr);gap:0 1em;padding:1em .2em}
}
@media (prefers-reduced-motion:reduce){.topic{transition:none}}

/* ---- group headers (home list and index pane), like the year headers on the papers page */
.page__content .grp{display:flex;align-items:center;gap:.9em;margin:2.2em 0 0;font-size:.62em;font-weight:700;letter-spacing:.12em;
  text-transform:uppercase;color:var(--sec-text)}
.grp::after{content:"";flex:1;height:1px;background:var(--global-border-color)}
.grp + .topics{border-top:0}
.topics .topic:last-child{border-bottom:0}

/* ---- concept pages: index pane on the left, content on the right */
@media (min-width:925px){.page.page--centered.page--wide{max-width:1160px}}
.doc__index{display:none}
.doc__main{min-width:0;max-width:860px;margin:0 auto}
.doc__main>.page__title{margin:0 0 .5em}
@media (min-width:1100px){
  .doc{display:grid;grid-template-columns:15rem minmax(0,1fr);gap:0 2.6rem;align-items:start}
  .doc__main{margin:0}
  .doc__index{display:block;position:sticky;top:5.2em;max-height:calc(100vh - 6.5em);overflow-y:auto;
    padding-right:1.1rem;border-right:1px solid var(--global-border-color)}
}
.page__content .doc__index-head{margin:0 0 .2em;font-size:.62em;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--sec-text)}
.page__content .doc__index .grp{margin:1.5em 0 .3em;font-size:.56em}
.page__content .doc__index .grp:first-of-type{margin-top:.9em}
.doc__index a{display:block;text-decoration:none;color:var(--global-text-color)}
.doc__item{padding:.5em .7em;font-size:.8em;line-height:1.4;border-left:3px solid transparent;border-bottom:1px solid var(--global-border-color)}
.doc__item:hover{color:var(--global-link-color);text-decoration:none}
.doc__item.is-current{background:var(--row-hover);border-left-color:var(--global-link-color);font-weight:600;border-bottom-color:transparent}
.doc__sub{margin:0 0 .4em;padding:.3em 0 .3em 0;background:var(--row-hover);border-left:3px solid var(--global-link-color);
  border-bottom:1px solid var(--global-border-color)}
.doc__sub a{padding:.28em .7em .28em 1.4em;font-size:.74em;line-height:1.4;color:var(--sec-text)}
.doc__sub a:hover{color:var(--global-link-color);text-decoration:none}
.doc__sub a.is-active{color:var(--global-link-color);font-weight:600}

/* ---- key equations with a one-line reading */
.eq{margin:1.1em 0;padding:.5em 1em .65em;border-left:3px solid var(--global-dark-border-color);overflow-x:auto;overflow-y:hidden}
.eq mjx-container{margin:.35em 0 !important;font-size:104% !important}
.page__content .eq .eq__read{margin:.2em 0 0;font-size:.84em;line-height:1.6;color:var(--sec-text)}

/* ---- concept pages */
.sim{display:flex;align-items:center;justify-content:space-between;gap:1em;margin:1.6em 0 0;padding:.85em 1.1em;
  border:1px solid var(--global-dark-border-color);border-radius:3px;text-decoration:none;font-weight:600;font-size:.95em}
.sim:hover{border-color:var(--global-link-color);background:var(--row-hover);text-decoration:none}
.demo{margin-top:2.6em;padding-top:1.9em;border-top:1px solid var(--global-border-color)}
.page__content .demo h2{margin:0 0 .5rem;padding-bottom:0;border-bottom:0;font-size:1.4em;line-height:1.2}
.demo p{font-size:.95em;line-height:1.65}
.demo figure{display:block;margin:1.3em 0 1.1em}
.demo figure a{display:block;width:100%;background:#fff;border:1px solid var(--global-border-color);border-radius:3px;padding:10px}
.demo figure img{display:block;max-width:100%;height:auto;margin:0 auto;border-radius:0}
.demo figure.narrow img{max-width:min(100%,520px)}
.demo .note{font-size:.86em;line-height:1.6;color:var(--sec-text);border-left:3px solid var(--global-dark-border-color);
  padding:.15em 0 .15em 1em;margin-top:1.1em}
.demo .note strong{color:var(--global-text-color)}
.pager{display:grid;grid-template-columns:1fr 1fr;gap:1em;margin:3em 0 0;padding-top:1.5em;border-top:1px solid var(--global-border-color)}
.pager a{display:block;padding:.75em 1em;border:1px solid var(--global-border-color);border-radius:3px;text-decoration:none}
.pager a:hover{border-color:var(--global-link-color);background:var(--row-hover);text-decoration:none}
.pager__label{display:block;font-size:.66em;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--sec-text)}
.pager__title{display:block;margin-top:.2em;font-size:.88em;font-weight:600;line-height:1.35;color:var(--global-text-color)}
.pager__next{text-align:right;grid-column:2}
@media (max-width:520px){.pager{grid-template-columns:1fr}.pager__next{grid-column:1;text-align:left}}
.credit{margin-top:2em;font-size:.78em;color:var(--sec-text)}

/* ---- interactive widgets */
.widget{margin:1.3em 0 1.1em;padding:14px;background:var(--d-card);border:1px solid var(--global-border-color);border-radius:3px;
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-size:15px;line-height:1.4;color:var(--d-ink)}
.w-canvas{display:block;width:100%;background:var(--d-sunk);border-radius:3px}
.widget>.w-canvas{max-width:660px;margin:0 auto}
.w-pair{display:grid;grid-template-columns:1fr 1fr;gap:12px}
@media (max-width:560px){.w-pair{grid-template-columns:1fr}}
.w-note{margin:6px 0 0 !important;font-size:12px !important;line-height:1.45 !important;color:var(--d-ink-2)}
.w-trio{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
@media (max-width:700px){.w-trio{grid-template-columns:1fr}}
.w-cap{font-size:11.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--d-ink-2);margin:0 0 6px}
.w-row{display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px;margin-top:12px}
.w-slider{display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;flex:1 1 260px;min-width:0;font-size:13.5px}
.w-slider label{color:var(--d-ink-2);white-space:nowrap;margin:0;font-weight:600}
.w-slider input{flex:1;min-width:80px;width:auto;margin:0;padding:0;accent-color:var(--d-accent);box-shadow:none;border:0;background:transparent}
.w-slider output{font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace;font-size:12.5px;min-width:5ch;white-space:nowrap;color:var(--d-ink)}
.w-btn{font:inherit;font-size:13px;font-weight:600;cursor:pointer;color:var(--global-link-color);background:none;
  border:1px solid var(--d-rule-2);border-radius:3px;padding:5px 12px;margin:0;white-space:nowrap}
.w-btn:hover{border-color:var(--global-link-color)}
.w-btn.primary{background:var(--d-ink);border-color:var(--d-ink);color:var(--d-card)}
.w-btn.primary:hover{opacity:.88}
.w-choice{display:inline-flex;align-items:center;gap:8px;font-size:13.5px}
.w-choice .lab{color:var(--d-ink-2);font-weight:600;white-space:nowrap}
.w-choice .segs{display:inline-flex;gap:2px;padding:2px;border:1px solid var(--d-rule-2);border-radius:999px}
.w-seg{font:inherit;font-size:12.5px;font-weight:600;letter-spacing:.02em;cursor:pointer;color:var(--d-ink-2);background:none;border:0;
  border-radius:999px;padding:4px 13px;margin:0;white-space:nowrap}
.w-seg:hover{color:var(--d-ink)}
.w-seg[aria-pressed="true"]{background:var(--d-ink);color:var(--d-card)}
.w-btn:focus-visible,.w-seg:focus-visible,.w-slider input:focus-visible{outline:2px solid var(--global-link-color);outline-offset:1px}
.w-stat{border-left:2px solid var(--d-rule-2);padding:1px 0 1px 10px;min-width:0}
.w-stat .k{display:block;font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:.07em;color:var(--d-ink-2)}
.w-stat .v{font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace;font-size:15px;font-variant-numeric:tabular-nums;color:var(--d-ink)}
"""




# ---------------------------------------------------------------------------
# Key equations (LaTeX, rendered by the theme's MathJax) with a one-line reading of each.
EQ = {
    "1b": [
        (r"\log p_\theta(x) \;\ge\; \underbrace{\mathbb{E}_{q_\phi(z\mid x)}\big[\log p_\theta(x\mid z)\big]}_{\text{reconstruction}} \;-\; \underbrace{D_{\mathrm{KL}}\big(q_\phi(z\mid x)\,\|\,p(z)\big)}_{\text{stay close to the prior}}",
         r"The evidence lower bound (ELBO). The gap between the two sides is \(D_{\mathrm{KL}}(q_\phi(z\mid x)\,\|\,p_\theta(z\mid x))\), so the bound is tight only when the encoder matches the true posterior."),
        (r"z = \mu_\phi(x) + \sigma_\phi(x)\odot\epsilon, \qquad \epsilon\sim\mathcal{N}(0, I)",
         r"The reparameterization trick: the randomness is moved into \(\epsilon\), so the sample \(z\) is a differentiable function of the encoder's outputs."),
    ],
    "1d": [
        (r"D_{\mathrm{KL}}(p\,\|\,q) = \mathbb{E}_{x\sim p}\!\left[\log\frac{p(x)}{q(x)}\right] \qquad\quad D_{\mathrm{KL}}(q\,\|\,p) = \mathbb{E}_{x\sim q}\!\left[\log\frac{q(x)}{p(x)}\right]",
         r"The expectation decides who pays. In the forward direction the average is over \(p\), so \(q\) is punished wherever \(p\) has mass and \(q\) does not: it must cover every mode. In the reverse direction the average is over \(q\), so \(q\) is punished only for putting mass where \(p\) has none: it can settle on one mode."),
    ],
    "2a": [
        (r"q(x_t\mid x_0) = \mathcal{N}\!\big(\sqrt{\bar\alpha_t}\,x_0,\;(1-\bar\alpha_t)\,I\big), \qquad \bar\alpha_t = \prod_{s=1}^{t}(1-\beta_s)",
         r"Any noise level can be sampled in one shot. The signal-to-noise ratio is \(\bar\alpha_t/(1-\bar\alpha_t)\); the schedule \(\beta_t\) only decides how fast it falls."),
        (r"L_{\text{simple}} = \mathbb{E}_{x_0,\,\epsilon,\,t}\,\big\|\,\epsilon - \epsilon_\theta\big(\sqrt{\bar\alpha_t}\,x_0 + \sqrt{1-\bar\alpha_t}\,\epsilon,\; t\big)\big\|^2",
         r"Training: noise a data point, then ask the network which noise was added. This is the variational bound with its per-timestep weights dropped."),
        (r"x_{t-1} = \frac{1}{\sqrt{\alpha_t}}\Big(x_t - \frac{\beta_t}{\sqrt{1-\bar\alpha_t}}\,\epsilon_\theta(x_t, t)\Big) + \sigma_t z, \qquad z\sim\mathcal{N}(0, I)",
         r"One reverse step: remove a little of the predicted noise, then add fresh noise \(\sigma_t z\). The fresh noise is why two runs from the same start end in different places."),
    ],
    "6d": [
        (r"x_t = \alpha_t x_0 + \sigma_t \epsilon, \qquad v = \alpha_t\,\epsilon - \sigma_t\,x_0, \qquad \alpha_t^2 + \sigma_t^2 = 1",
         r"The three targets carry the same information; given \(x_t\), any one determines the other two."),
        (r"\hat x_0 = \frac{x_t - \sigma_t\,\hat\epsilon}{\alpha_t} \qquad\quad \hat\epsilon = \frac{x_t - \alpha_t\,\hat x_0}{\sigma_t} \qquad\quad \hat x_0 = \alpha_t x_t - \sigma_t \hat v, \;\; \hat\epsilon = \sigma_t x_t + \alpha_t \hat v",
         r"Reading off the coefficients: an error in \(\hat\epsilon\) is multiplied by \(\sigma_t/\alpha_t\) on its way to \(\hat x_0\), which explodes at high noise; an error in \(\hat x_0\) is multiplied by \(\alpha_t/\sigma_t\) on its way to \(\hat\epsilon\), which explodes at low noise. With \(v\), every coefficient is at most 1."),
    ],
    "4d": [
        (r"\mathrm{d}x = f(x,t)\,\mathrm{d}t + g(t)\,\mathrm{d}w",
         r"The forward (noising) SDE. For the variance-preserving case used here, \(f = -\tfrac12\beta(t)\,x\) and \(g = \sqrt{\beta(t)}\)."),
        (r"\mathrm{d}x = \big[f(x,t) - g(t)^2\,\nabla_x \log p_t(x)\big]\,\mathrm{d}t + g(t)\,\mathrm{d}\bar w \qquad\quad \mathrm{d}x = \big[f(x,t) - \tfrac12\,g(t)^2\,\nabla_x \log p_t(x)\big]\,\mathrm{d}t",
         r"Left: the reverse-time SDE. Right: the probability-flow ODE. The only unknown in either is the score \(\nabla_x\log p_t\). The ODE uses half the score term and no noise, and both have the same distribution \(p_t\) at every time."),
    ],
    "5a": [
        (r"x_t = (1-t)\,x_0 + t\,x_1, \qquad L_{\text{CFM}} = \mathbb{E}_{x_0,\,x_1,\,t}\,\big\|\,v_\theta(x_t, t) - (x_1 - x_0)\big\|^2",
         r"Training: pair a noise sample \(x_0\) with a data point \(x_1\), pick a point on the line between them, and regress onto the line's slope."),
        (r"v(x,t) = \mathbb{E}\big[\,x_1 - x_0 \;\big|\; x_t = x\,\big], \qquad \frac{\mathrm{d}x}{\mathrm{d}t} = v(x,t), \qquad x_{t+h} = x_t + h\,v(x_t, t)",
         r"What the regression converges to is the average slope over all pairs passing through \(x\). At \(t=0\), \(x_t = x_0\) says nothing about \(x_1\), so \(v(x,0) = \mathbb{E}[x_1] - x\): a single Euler step of size 1 lands exactly on the data mean."),
    ],
    "5b": [
        (r"\hat x_1 = x_0 + \int_0^1 v_\theta(x_t, t)\,\mathrm{d}t, \qquad L_{\text{reflow}} = \mathbb{E}_{x_0,\,t}\,\big\|\,v_{\theta'}(x_t, t) - (\hat x_1 - x_0)\big\|^2",
         r"The second model is trained on pairs \((x_0, \hat x_1)\) produced by the first. Each noise point now has exactly one partner, so the training lines no longer cross and their average is close to a straight line."),
    ],
    "6a": [
        (r"\hat x_0 = \frac{x_t - \sqrt{1-\bar\alpha_t}\,\epsilon_\theta(x_t,t)}{\sqrt{\bar\alpha_t}}, \qquad x_s = \sqrt{\bar\alpha_s}\,\hat x_0 + \sqrt{1-\bar\alpha_s-\sigma^2}\;\epsilon_\theta(x_t,t) + \sigma z",
         r"Predict the clean point, then re-noise it to any earlier time \(s < t\), not only \(t-1\). That freedom is what allows skipping steps."),
        (r"\sigma = \eta\,\sqrt{\frac{1-\bar\alpha_s}{1-\bar\alpha_t}}\,\sqrt{1-\frac{\bar\alpha_t}{\bar\alpha_s}}",
         r"\(\eta = 0\) gives \(\sigma = 0\): a deterministic map from noise to sample. \(\eta = 1\) reproduces DDPM's ancestral step."),
    ],
    "6b": [
        (r"\text{Euler:}\;\; x_{i+1} = x_i + h\,f(x_i, t_i) \qquad\quad \text{Heun:}\;\; x_{i+1} = x_i + \tfrac{h}{2}\big[f(x_i, t_i) + f\big(x_i + h\,f(x_i,t_i),\, t_{i+1}\big)\big]",
         r"Here \(f\) is the right-hand side of the probability-flow ODE. Euler's error shrinks like \(h\); Heun's shrinks like \(h^2\) but costs two network evaluations per step, so it only wins once the steps are small."),
    ],
    "7a": [
        (r"\nabla_{x_t}\log p(x_t\mid c) = \nabla_{x_t}\log p(x_t) + \nabla_{x_t}\log p(c\mid x_t)",
         r"Bayes' rule in score form: the conditional score is the unconditional score plus the gradient of a classifier."),
        (r"\tilde\epsilon = \epsilon_\theta(x_t, \varnothing) + w\,\big[\epsilon_\theta(x_t, c) - \epsilon_\theta(x_t, \varnothing)\big] \quad\Longleftrightarrow\quad \tilde p_w(x_t\mid c) \;\propto\; p(x_t)\,p(c\mid x_t)^{\,w}",
         r"Classifier-free guidance. Raising the classifier term to the power \(w\) sharpens it: for \(w > 1\) the sampler favours points the classifier is most sure about, which is not the true conditional distribution any more."),
    ],
    "7c": [
        (r"x_{t_0} = \alpha_{t_0}\,x_{\text{sketch}} + \sigma_{t_0}\,\epsilon, \qquad \text{then run the reverse process from } t_0 \text{ to } 0",
         r"\(t_0\) sets how much of the sketch survives. The noise must be large enough to hide what is unrealistic about the sketch and small enough to keep its layout."),
    ],
    "9a": [
        (r"z = E_\phi(x), \qquad L = \mathbb{E}\,\big\|\,v_\theta(z_t, t) - (z_1 - z_0)\big\|^2, \qquad \hat x = D_\phi(\hat z)",
         r"The generative model never sees \(x\). It learns a flow between noise and latents \(z\), and the frozen decoder \(D_\phi\) turns generated latents back into data."),
    ],
    "9b": [
        (r"c_{\text{id}} = e(\text{prompt}) \qquad\quad c_{\text{tokens}} = \sum_k e(\text{token}_k) \qquad\quad \mathrm{Attn}(Q, K, V) = \mathrm{softmax}\!\Big(\frac{QK^\top}{\sqrt d}\Big)V",
         r"Three ways to feed the prompt in. One embedding per prompt shares nothing between prompts. Summing token embeddings reuses “ring” and “top” across prompts. Cross-attention lets the model's features (\(Q\)) query the token embeddings (\(K, V\))."),
    ],
}
# equations shown in a concept's introduction
CONCEPT_EQ = {
    "score-based-models": [
        (r"s_\theta(x) \approx \nabla_x \log p(x), \qquad x_{k+1} = x_k + \eta\,s_\theta(x_k) + \sqrt{2\eta}\;z_k",
         r"The score points toward higher density. Langevin dynamics follows it with a little noise, and for small \(\eta\) and many steps its samples follow \(p\)."),
        (r"J(\theta) = \mathbb{E}_{x\sim p,\;\tilde x\sim\mathcal{N}(x,\sigma^2 I)}\,\Big\|\,s_\theta(\tilde x,\sigma) + \frac{\tilde x - x}{\sigma^2}\Big\|^2, \qquad \nabla_{x_t}\log p_t(x_t) = -\frac{\epsilon}{\sigma_t}",
         r"Denoising score matching: the score of noised data is the direction back to the clean point. The second identity is why a noise predictor and a score model are the same network up to a scale."),
    ],
}


def eq_html(items):
    out = []
    for tex, read in items:
        out.append('<div class="eq">{% raw %}\\[' + tex + '\\]<p class="eq__read">' + read + '</p>{% endraw %}</div>\n')
    return "".join(out)


def plain(s):
    return html.unescape(s)


def front(title, permalink, extra=""):
    t = plain(title).replace('"', '\\"')
    head = f'title: "{t}"\n' if title else ""
    return f'---\nlayout: single\n{head}permalink: {permalink}\nauthor_profile: false\n{extra}---\n\n'


VER = str(int(time.time()))


def url(path):
    # scripts get a version stamp so a normal refresh always loads the current file
    q = "?v=" + VER if path.endswith(".js") else ""
    return "{{ '" + path + "' | relative_url }}" + q


# The site holds several independent studies; each has its own overview page and its topic pages below it.
STUDY = dict(slug="diffusion-models", nav="Diffusion &amp; Flow Models", title="Diffusion and Flow-Based Models",
             card="Diffusion, score-based models, flow matching, fast sampling, guidance and text-to-image, each with toy examples and interactive simulations on one shared 3D dataset.",
             lede="How generative models turn noise into data, from the variational bound and score matching to flow matching, fast samplers, guidance and text-to-image systems. Each topic has the key equations and demos you can run in the page; most of them use one shared 3D dataset, so the methods can be compared directly.",
             thumb="study-diffusion")
PRE = "/" + STUDY["slug"]


def crumbs(*items):
    """Breadcrumb trail; each item is (label, path), with path None for the current page."""
    parts = [f'<a href="{url(path)}">{label}</a>' if path else f'<span aria-current="page">{label}</span>' for label, path in items]
    return '<nav class="crumbs" aria-label="Breadcrumb">' + '<span class="crumbs__sep" aria-hidden="true">›</span>'.join(parts) + '</nav>\n'


def source_box():
    return (f'\n<aside class="source">\n  <i class="fas fa-graduation-cap" aria-hidden="true"></i>\n'
            f'  <p>These notes are based on materials from <a href="{COURSE}">CMU 10-799: Diffusion &amp; Flow Matching</a> '
            f'(Spring 2026), taught by Yutong He.</p>\n</aside>\n')


def soft_nav():
    # in-place page changes within the study (see assets/js/soft-nav.js)
    return f'<script src="{url("/assets/js/soft-nav.js")}" data-base="{url(PRE + "/")}" defer></script>\n'


def index_pane(cur):
    out = ['<nav class="doc__index" aria-label="All topics">\n'
           f'<p class="doc__index-head"><a href="{url(PRE + "/")}">{STUDY["title"]}</a></p>\n']
    for name, slugs in GROUPS:
        out.append(f'<p class="grp">{name}</p>\n')
        for sl in slugs:
            C = BY_SLUG[sl]
            href = url(f"{PRE}/{sl}/")
            if C is cur:
                out.append(f'<a class="doc__item is-current" href="{href}" aria-current="page">{C["title"]}</a>\n<div class="doc__sub">\n')
                if C.get("sim"):
                    out.append(f'<a href="{url("/slide.html")}">Pitfalls simulation</a>\n')
                for d in C["demos"]:
                    out.append(f'<a href="#d{d["id"]}">{d["title"]}</a>\n')
                out.append('</div>\n')
            else:
                out.append(f'<a class="doc__item" href="{href}">{C["title"]}</a>\n')
    out.append('</nav>\n')
    return "".join(out)


def lecture_page(L):
    out = [front(L["title"], f"{PRE}/{L['slug']}/", "wide: true\nhide_title: true\n")]
    out.append('<div class="doc">\n' + index_pane(L) + '<div class="doc__main">\n')
    out.append(crumbs(("Independent Studies", "/"), (STUDY["title"], PRE + "/"), (L["title"], None)))
    out.append(f'<header class="head">\n<h1 class="page__title">{L["title"]}</h1>\n<p class="head__sub">{L["sub"]}</p>\n</header>\n'
               f'<p class="lede">{L["lede"]}</p>\n')
    out.append(eq_html(CONCEPT_EQ.get(L["slug"], [])))
    if L.get("sim"):
        out.append(f'<a class="sim" href="{url("/slide.html")}"><span>Interactive simulation: the three pitfalls and the Gaussian-noise fix</span><span aria-hidden="true">→</span></a>\n')
    for d in L["demos"]:
        if d.get("widget"):
            body = f'<div class="widget" data-demo="{d["widget"]}"><noscript>This demo needs JavaScript.</noscript></div>\n'
        else:
            w, h = png_size(os.path.join(ROOT, "figures", d["img"]))
            narrow = ' class="narrow"' if w <= 800 else ""
            src = url("/figures/" + d["img"])
            body = (f'<figure{narrow}><a href="{src}" title="Open full-size figure">'
                    f'<img src="{src}" width="{w}" height="{h}" loading="lazy" alt="{html.escape(d["alt"])}"></a></figure>\n')
        out.append(
            f'\n<section class="demo" id="d{d["id"]}">\n'
            f'<h2>{d["title"]}</h2>\n'
            f'<p>{d["idea"]}</p>\n' + eq_html(EQ.get(d["id"], [])) + body + f'<p>{d["see"]}</p>\n')
        if d.get("note"):
            out.append(f'<p class="note"><strong>Caveat.</strong> {d["note"]}</p>\n')
        out.append('</section>\n')
    i = CONCEPTS.index(L)
    def card(C, cls, label):
        return (f'<a class="{cls}" href="{url(PRE + "/" + C["slug"] + "/")}"><span class="pager__label">{label}</span>'
                f'<span class="pager__title">{C["title"]}</span></a>')
    prev = card(CONCEPTS[i-1], "pager__prev", "← Previous") if i > 0 else ""
    nxt = card(CONCEPTS[i+1], "pager__next", "Next →") if i < len(CONCEPTS) - 1 else ""
    out.append(f'\n<nav class="pager" aria-label="Previous and next topic">{prev}{nxt}</nav>\n')
    out.append(source_box())
    out.append('</div>\n</div>\n')
    out.append(f'<script src="{url("/assets/js/index-pane.js")}" defer></script>\n')
    out.append(soft_nav())
    if any(d.get("widget") == "vae" for d in L["demos"]):
        out.append(f'<script src="{url("/vae-data.js")}"></script>\n')
    if any(d.get("widget") for d in L["demos"]):
        out.append(f'<script src="{url("/demos.js")}"></script>\n')
    return "".join(out)


def topic_row(C):
    href = url(f"{PRE}/{C['slug']}/")
    chips = "".join(f'<li><a href="{href}#d{d["id"]}">{d["title"]}</a></li>' for d in C["demos"])
    if C.get("sim"):
        chips = f'<li><a href="{url("/slide.html")}">Pitfalls simulation</a></li>' + chips
    return (f'<article class="topic">\n'
            f'  <a class="topic__thumb" href="{href}" tabindex="-1" aria-hidden="true">'
            f'<img src="{url("/images/thumbs/" + C["slug"] + ".png")}" width="320" height="240" alt="" loading="lazy"></a>\n'
            f'  <div>\n'
            f'    <h2 class="topic__title"><a href="{href}">{C["title"]}</a></h2>\n'
            f'    <p class="topic__body">{C["card"]}</p>\n'
            f'    <ul class="chips">{chips}</ul>\n'
            f'  </div>\n'
            f'</article>\n')


def study_page():
    """Overview of one independent study: its topics, grouped."""
    return (front(STUDY["title"], PRE + "/", "hide_title: true\n") +
            crumbs(("Independent Studies", "/"), (STUDY["title"], None)) +
            f'<header class="head">\n<h1 class="page__title">{STUDY["title"]}</h1>\n'
            f'<p class="head__sub">Notes, toy examples and interactive simulations</p>\n</header>\n'
            f'<p class="lede">{STUDY["lede"]}</p>\n\n' +
            "".join(f'<p class="grp">{name}</p>\n<div class="topics">\n' + "".join(topic_row(BY_SLUG[sl]) for sl in slugs) + '</div>\n'
                    for name, slugs in GROUPS) +
            source_box() + soft_nav())


STUDIES = [STUDY]   # add the next independent study here


def study_card(S):
    href = url("/" + S["slug"] + "/")
    chips = "".join(f'<li><a href="{url("/" + S["slug"] + "/" + C["slug"] + "/")}">{C["title"]}</a></li>' for C in CONCEPTS)
    return (f'<article class="study">\n'
            f'  <a class="study__thumb" href="{href}" tabindex="-1" aria-hidden="true">'
            f'<img src="{url("/images/thumbs/" + S["thumb"] + ".png")}" width="800" height="600" alt="" loading="lazy"></a>\n'
            f'  <div class="study__text">\n'
            f'    <h2 class="study__title"><a href="{href}">{S["title"]}</a></h2>\n'
            f'    <p class="study__body">{S["card"]}</p>\n'
            f'    <ul class="chips">{chips}</ul>\n'
            f'    <a class="study__go" href="{href}">Open the study <span aria-hidden="true">→</span></a>\n'
            f'  </div>\n'
            f'</article>\n')


def index_page():
    profile = (
        '<section class="hero">\n'
        '  <img class="hero__photo" src="{{ \'/images/\' | append: site.author.avatar | relative_url }}" alt="{{ site.author.name }}">\n'
        '  <h1 class="hero__name">{{ site.author.name }}</h1>\n'
        '  <p class="hero__role">{{ site.author.bio }}</p>\n'
        '  <ul class="hero__facts">\n'
        '    {% if site.author.employer %}<li><i class="fas fa-fw fa-building-columns" aria-hidden="true"></i>{{ site.author.employer }}</li>{% endif %}\n'
        '    {% if site.author.location %}<li><i class="fas fa-fw fa-location-dot" aria-hidden="true"></i>{{ site.author.location }}</li>{% endif %}\n'
        '  </ul>\n'
        '  <p class="hero__intro">This site collects the notes from my independent studies: toy examples and interactive '
        'simulations I built to understand each topic. My research, publications and projects are on my '
        '<a href="{{ site.author.uri }}">portfolio website</a>.</p>\n'
        '  <ul class="chips hero__links">\n'
        '    {% if site.author.uri %}<li><a href="{{ site.author.uri }}"><i class="fas fa-fw fa-globe" aria-hidden="true"></i>Portfolio</a></li>{% endif %}\n'
        '    {% if site.author.googlescholar %}<li><a href="{{ site.author.googlescholar }}"><i class="ai ai-google-scholar ai-fw" aria-hidden="true"></i>Google Scholar</a></li>{% endif %}\n'
        '    {% if site.author.github %}<li><a href="https://github.com/{{ site.author.github }}"><i class="fab fa-fw fa-github" aria-hidden="true"></i>GitHub</a></li>{% endif %}\n'
        '    {% if site.author.linkedin %}<li><a href="{{ site.author.linkedin }}"><i class="fab fa-fw fa-linkedin" aria-hidden="true"></i>LinkedIn</a></li>{% endif %}\n'
        '  </ul>\n'
        '</section>\n\n')
    return (front("", "/") + profile + '<p class="grp">Independent studies</p>\n<div class="studies">\n'
            + "".join(study_card(S) for S in STUDIES) + '</div>\n')


os.makedirs(os.path.join(ROOT, "assets", "css"), exist_ok=True)
os.makedirs(os.path.join(ROOT, "_pages"), exist_ok=True)
open(os.path.join(ROOT, "assets", "css", "demos.css"), "w").write(CSS)
for C in CONCEPTS:
    open(os.path.join(ROOT, "_pages", f"{C['slug']}.html"), "w").write(lecture_page(C))
os.makedirs(os.path.join(ROOT, "_data"), exist_ok=True)
open(os.path.join(ROOT, "_data", "navigation.yml"), "w").write(
    "# Links in the header of the website (generated by build_site.py)\nmain:\n"
    + "".join(f'  - title: "{S["nav"]}"\n    url: /{S["slug"]}/\n' for S in STUDIES)
    + '  - title: "About me"\n    url: https://alinadevkota.github.io\n    external: true\n')
open(os.path.join(ROOT, "_pages", STUDY["slug"] + ".html"), "w").write(study_page())
open(os.path.join(ROOT, "_pages", "index.html"), "w").write(index_page())
print("wrote", len(CONCEPTS), "concept pages;", sum(len(C["demos"]) for C in CONCEPTS), "demos")
