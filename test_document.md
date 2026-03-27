---
title: "md2pdf Test Document"
author: "Test Suite"
date: "2026-03-26"
---

# Introduction

This is a test document to verify the **md2pdf** conversion tool. It covers
various Markdown features including *italic text*, **bold text**, and
`inline code`.

## Mathematical Equations

### Inline Math

The quadratic formula is $x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}$, which
gives the solutions to $ax^2 + bx + c = 0$.

Euler's identity states that $e^{i\pi} + 1 = 0$, connecting five
fundamental constants.

### Display Math

The Gaussian integral:

$$\int_{-\infty}^{\infty} e^{-x^2} \, dx = \sqrt{\pi}$$

Maxwell's equations in differential form:

$$\nabla \cdot \mathbf{E} = \frac{\rho}{\varepsilon_0}$$

$$\nabla \cdot \mathbf{B} = 0$$

$$\nabla \times \mathbf{E} = -\frac{\partial \mathbf{B}}{\partial t}$$

$$\nabla \times \mathbf{B} = \mu_0 \mathbf{J} + \mu_0 \varepsilon_0 \frac{\partial \mathbf{E}}{\partial t}$$

### Matrices and Aligned Equations

A rotation matrix:

$$R(\theta) = \begin{pmatrix} \cos\theta & -\sin\theta \\ \sin\theta & \cos\theta \end{pmatrix}$$

Aligned equations:

$$\begin{aligned}
\nabla \times \mathbf{H} &= \mathbf{J} + \frac{\partial \mathbf{D}}{\partial t} \\
\nabla \times \mathbf{E} &= -\frac{\partial \mathbf{B}}{\partial t} \\
\nabla \cdot \mathbf{D} &= \rho \\
\nabla \cdot \mathbf{B} &= 0
\end{aligned}$$

### Summations and Products

The Taylor series for $e^x$:

$$e^x = \sum_{n=0}^{\infty} \frac{x^n}{n!}$$

Euler's product formula for the Riemann zeta function:

$$\zeta(s) = \prod_{p \text{ prime}} \frac{1}{1 - p^{-s}}$$

## Code Blocks

```python
import numpy as np

def gaussian(x, mu=0, sigma=1):
    """Compute the Gaussian probability density function."""
    coeff = 1 / (sigma * np.sqrt(2 * np.pi))
    exponent = -0.5 * ((x - mu) / sigma) ** 2
    return coeff * np.exp(exponent)
```

## Tables

| Constant | Symbol | Value |
|----------|--------|-------|
| Speed of light | $c$ | $2.998 \times 10^8$ m/s |
| Planck's constant | $h$ | $6.626 \times 10^{-34}$ J·s |
| Boltzmann constant | $k_B$ | $1.381 \times 10^{-23}$ J/K |
| Avogadro's number | $N_A$ | $6.022 \times 10^{23}$ mol$^{-1}$ |

## Lists

### Ordered List

1. Parse the Markdown file
2. Convert to LaTeX intermediate representation
3. Render math equations natively
4. Generate high-quality PDF output

### Unordered List

- Supports inline math: $\alpha, \beta, \gamma$
- Supports display math with full LaTeX
- Preserves code highlighting
- Handles tables and images

## Blockquotes

> "Mathematics is the queen of the sciences and number theory is the queen
> of mathematics." -- Carl Friedrich Gauss

## Conclusion

This document demonstrates that **md2pdf** can handle complex mathematical
notation while maintaining high typographic quality across all standard
Markdown features.
