---
title: "Reducible Expressions"
date: 2026-11-27
tags: [software]
plate: lattice
permalink: /redex/
description: >-
  A WASM playground for lambda-calculus reduction, built to get some
  algorithmic sympathy for proof assistants.
---

As we enter the Golden Age of Provenance, I wanted to develop some algorithmic sympathy for a few proof systems. I happen to find myself emerging from this pipeline of learning OCaml → Haskell → Rust → Lean, so I try to fit everything into a functional-programming-shaped hole.

I was prepared to learn some lofty abstractions and blindly pattern match against my (naive) intuitions around logic, propositions, and proof. I was not prepared to be humbled by a perversion of meticulous mathematics at the foundations of logic itself.

To be clear, I still haven't grasped all that I want to about computational proof. But one of my sharper intuitions emerged from a mental image that I wanted to realize. From this, a WASM playground was born to visualize symbolic manipulation of terms toward an equivalently simplified form. What follows are some examples of **reducible expression** over elementary constructions in a lambda calculus. I'll tie it to Lean 4 later, but for now consider all the degrees of freedom that a proof assistant has to choose from, and consider how you could constrain these choices.

<link rel="stylesheet" href="/assets/redex/redex.css">
<script type="module">
  import init, { mountAll } from '/assets/redex/redex.js';
  await init();
  mountAll();
</script>

<section class="stage" aria-label="Redex workbench">
  <div class="stage__col">
    <div data-redex="rules"></div>
    <div data-redex="workbench" data-example="beta"></div>
  </div>
  <div class="stage__col">
    <div data-redex="examples"></div>
    <div data-redex="graph"></div>
  </div>
</section>
