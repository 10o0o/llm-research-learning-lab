---
id: autograd
title: Automatic Differentiation (Autograd)
category: concepts
summary: Computational graph construction and reverse-mode automatic differentiation for scalar and tensor operations.
prerequisites: []
mastery: unseen
confidence: 1
last_reviewed: null
next_review: null
misconceptions: []
lab_refs:
  - labs/01-foundations/README.md
sources:
  - Karpathy micrograd
---

# Automatic Differentiation (Autograd)

## Core Intuition

Reverse-mode automatic differentiation records primitive operations into a directed acyclic graph (DAG) during the forward pass, then traverses the graph in reverse topological order to accumulate gradients with respect to a scalar loss.

## Key Equations & Shapes

- Forward node: $y = f(x_1, \dots, x_k)$ storing inputs and local backward closure.
- Reverse accumulation: for any node $x$ feeding into outputs $y_i$,
  $$\frac{\partial L}{\partial x} = \sum_i \frac{\partial L}{\partial y_i} \frac{\partial y_i}{\partial x}$$
- Shape invariant: $\text{shape}(\nabla_x L) = \text{shape}(x)$.

## Implementation & Verification Checklist

- [ ] Build scalar `Value` node supporting `+`, `*`, `**`, `tanh`/`relu`, and `backward()`.
- [ ] Accumulate gradients with `+=` (never `=`) when a node is reused in multiple branches.
- [ ] Verify gradients against finite differences and PyTorch `torch.Tensor.backward()`.

## Related Notes

- Next: [Backpropagation](backpropagation.md)
- Lab workspace: [Phase 1 Foundations Lab](../../labs/01-foundations/README.md)
