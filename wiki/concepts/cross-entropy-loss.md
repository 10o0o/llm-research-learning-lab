---
id: cross-entropy-loss
title: Cross-Entropy Loss & Log-Sum-Exp Stability
category: concepts
summary: Negative log-likelihood over softmax logits, numerical stability via max-shift log-sum-exp, and clean gradient p - y.
prerequisites:
  - backpropagation
mastery: unseen
confidence: 1
last_reviewed: null
next_review: null
misconceptions: []
lab_refs:
  - labs/01-foundations/README.md
sources:
  - Karpathy makemore
---

# Cross-Entropy Loss & Log-Sum-Exp Stability

## Core Intuition

Cross-entropy measures how many nats (or bits) of surprise remain when predicting the true next token $y$ using model probabilities $p = \text{softmax}(z)$. Combining `log` and `softmax` analytically avoids overflow/underflow and yields a remarkably clean gradient.

## Key Equations & Shapes

Given logits $z \in \mathbb{R}^{B \times V}$ and target indices $y \in \{0, \dots, V-1\}^B$:

- Stable log-softmax with $m_i = \max_j z_{i,j}$:
  $$\log p_{i,k} = (z_{i,k} - m_i) - \log \sum_{j=1}^{V} \exp(z_{i,j} - m_i)$$
- Mean loss: $L = -\frac{1}{B} \sum_{i=1}^{B} \log p_{i, y_i}$
- Logit gradient: $\frac{\partial L}{\partial z_{i,k}} = \frac{1}{B}(p_{i,k} - \mathbb{1}[k = y_i])$

## Implementation & Verification Checklist

- [ ] Implement numerically stable cross-entropy from scratch and compare with `F.cross_entropy`.
- [ ] Test extreme logit values (e.g., `+1000`, `-1000`) to confirm zero `NaN`/`Inf`.
- [ ] Verify the analytical gradient $\frac{1}{B}(p - y_{\text{one-hot}})$ matches autograd.

## Related Notes

- Prerequisite: [Backpropagation Through Multi-Layer Networks](backpropagation.md)
- Lab workspace: [Phase 1 Foundations Lab](../../labs/01-foundations/README.md)
