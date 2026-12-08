---
title: "Regret, proved"
date: 2026-12-07
tags: [software]
plate: tree
permalink: /mccfr/
description: >-
  A Lean 4 proof that Monte Carlo counterfactual regret minimisation
  converges to Nash, and a map of every declaration it rests on.
---

Monte Carlo CFR is the algorithm behind the poker solvers I build in Rust. I wanted to know it converges the way a proof assistant knows things, so I proved it in Lean 4: in any finite two-player zero-sum game with perfect recall, the average strategy's expected exploitability shrinks like the root of the epochs over the epochs.

The proof climbs five rungs: regret matching (Blackwell), the folk theorem for matrix games, the regret decomposition over the tree, vanilla CFR to Nash, and finally sampled MCCFR to Nash. Every rung builds with no `sorry`, and the headline theorems rest only on Lean's three standard axioms.

Below is the whole library: 691 declarations in 174 files. Zoom from the chapters down to files, then declarations, then source. Hover anything to light its lineage: what it rests on, and what rests on it.

<iframe class="bleed" src="/assets/mccfr/atlas.html" title="Mccfr proof atlas" loading="lazy"></iframe>

**Map** is the library as one picture. **Read** puts a declaration's statement beside its proof. **Survey** lays every chapter out as a ruler of cells, one per declaration. Number keys switch between them.
