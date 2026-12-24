"""A small, deterministic numerical example. No model downloads or robot trials."""

import torch

from wsp4vla import Calibration, References, fit


def main():
    rng = torch.Generator().manual_seed(42)

    def sample(n):
        clean = torch.randn(n, 4, 16, generator=rng)
        clean[..., 8:] = 0
        # A common input shift moves the visual signal to other coordinates.
        shifted = clean.roll(8, dims=-1)
        return Calibration(clean, [shifted])

    a, b, test = sample(5), sample(5), sample(20)
    w = torch.randn(6, 16, generator=rng)
    delta = fit(w, [a, b], references=References(sample(3).clean))
    goal = test.clean @ w.T

    def error(x, matrix):
        return ((x @ matrix.T - goal) ** 2).mean().item()

    for name, m in [("Original", w), ("Joint edit", w + delta)]:
        print(
            f"{name:12} changed MSE {error(test.changed[0], m):.4f}   clean MSE {error(test.clean, m):.4f}"
        )


if __name__ == "__main__":
    main()
