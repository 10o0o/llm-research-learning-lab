---
id: backpropagation
title: Backpropagation Through Multi-Layer Networks
category: concepts
summary: Applying the chain rule across matrix multiplications, nonlinearities, and normalization layers with exact tensor shapes.
prerequisites:
  - autograd
mastery: unseen
confidence: 1
last_reviewed: null
next_review: null
misconceptions: []
lab_refs:
  - labs/01-foundations/README.md
sources:
  - Karpathy micrograd
  - Karpathy makemore
---

# Backpropagation Through Multi-Layer Networks

## Core Intuition

Backpropagation applies reverse-mode differentiation to batched linear layers and nonlinearities. Each layer receives an upstream gradient $\partial L / \partial Y$ and computes both the parameter gradient $\partial L / \partial W$ and the downstream input gradient $\partial L / \partial X$.

## Key Equations & Shapes

For a batched linear projection $Y = XW + b$ with $X \in \mathbb{R}^{B \times D_{\text{in}}}$, $W \in \mathbb{R}^{D_{\text{in}} \times D_{\text{out}}}$, $b \in \mathbb{R}^{D_{\text{out}}}$, and upstream gradient $G = \frac{\partial L}{\partial Y} \in \mathbb{R}^{B \times D_{\text{out}}}$:

- $\frac{\partial L}{\partial X} = G W^\top \in \mathbb{R}^{B \times D_{\text{in}}}$
- $\frac{\partial L}{\partial W} = X^\top G \in \mathbb{R}^{D_{\text{in}} \times D_{\text{out}}}$
- $\frac{\partial L}{\partial b} = \sum_{n=1}^{B} G_{n,:} \in \mathbb{R}^{D_{\text{out}}}$

## Implementation & Verification Checklist

- [ ] Derive and implement manual backward pass for linear, `tanh`, and BatchNorm layers.
- [ ] Check max absolute difference against PyTorch autograd (`< 1e-6` in float64 / `< 1e-5` in float32).
- [ ] Inspect activation and gradient distributions across layers to spot saturation or vanishing gradients.

## Related Notes

- Prerequisite: [Automatic Differentiation (Autograd)](autograd.md)
- Next: [Cross-Entropy Loss](cross-entropy-loss.md)
- Lab workspace: [Phase 1 Foundations Lab](../../labs/01-foundations/README.md)
