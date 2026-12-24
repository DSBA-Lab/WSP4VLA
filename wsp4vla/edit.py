"""Equations 1–3 of WSP4VLA. A group is one task, or one task at a given camera angle."""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import torch
from torch import Tensor


@dataclass(frozen=True)
class References:
    """Additional clean inputs, shared once across groups. Each has shape [frames, tokens, input_dim]."""

    scene: Tensor
    wrist: Tensor | None = None


@dataclass(frozen=True)
class Calibration:
    """One clean scene sequence, its changed copies, and optional aligned wrist features.

    Features are inputs to the same linear projection. Each tensor has shape
    [frames, tokens, input_dim]. changed contains one tensor per condition.
    """

    clean: Tensor
    changed: Sequence[Tensor]
    wrist: Tensor | None = None


def _check(x: Tensor, weight: Tensor):
    if (
        not isinstance(x, Tensor)
        or x.ndim != 3
        or not x.numel()
        or x.shape[-1] != weight.shape[1]
    ):
        raise ValueError(
            "Expected nonempty [frames, tokens, projection input dimension] features"
        )
    if (
        x.device != weight.device
        or not x.is_floating_point()
        or not torch.isfinite(x).all()
    ):
        raise ValueError(
            "Use finite floating-point features on the same device as the projection"
        )


@torch.no_grad()
def fit(
    weight: Tensor,
    groups: Sequence[Calibration],
    *,
    references: References | None = None,
    protection: float = 2.0,
    target: Literal["matched", "mean_reference", "mean_residual"] = "matched",
    ridge: float | Literal["median", "trace"] = "median",
) -> Tensor:
    """Return additive delta [output_dim, input_dim]. Never modifies the input weight.

    Use one group for a task-specific edit and several groups for a joint edit.
    The number q of changed copies per frame must be constant. For rotation each
    angle supplies a separate trajectory with q=1. Token positions stay aligned.

    Solves the pooled normal equations in float32, or float64 for
    double-precision weights. Explicit ridge values must be positive.
    """
    if (
        weight.ndim != 2
        or not weight.numel()
        or not weight.is_floating_point()
        or not torch.isfinite(weight).all()
    ):
        raise ValueError("Expected a finite, nonempty projection matrix")
    if (
        not groups
        or isinstance(groups[0].changed, Tensor)
        or not len(groups[0].changed)
    ):
        raise ValueError(
            "Provide calibration groups with at least one changed copy each"
        )
    if not math.isfinite(protection) or protection < 0:
        raise ValueError("Protection must be finite and nonnegative")
    if target not in {"matched", "mean_reference", "mean_residual"}:
        raise ValueError("Unknown calibration target")
    q = len(groups[0].changed)
    dtype = torch.float64 if weight.dtype == torch.float64 else torch.float32
    w = weight.to(dtype)
    # Stack once, in task-major order, as in the reported fixed-camera fits.
    keep, copies, goals = [], [], []
    for group in groups:
        if isinstance(group.changed, Tensor) or len(group.changed) != q:
            raise ValueError("All groups need the same number of changed copies")
        _check(group.clean, w)
        clean = group.clean
        keep.append(clean)
        if group.wrist is not None:
            _check(group.wrist, w)
            if len(group.wrist) != len(clean):
                raise ValueError("Wrist frames must match scene frames")
            keep.append(group.wrist)
        for changed in group.changed:
            _check(changed, w)
            if changed.shape != clean.shape:
                raise ValueError("Pair the same frames and token positions")
            copies.append(changed.flatten(0, 1))
            goal = clean
            if target == "mean_reference":
                goal = clean.to(dtype).mean(0, keepdim=True).expand_as(clean)
            goals.append(goal.flatten(0, 1))
    if references is not None:
        _check(references.scene, w)
        keep.append(references.scene)
        if references.wrist is not None:
            _check(references.wrist, w)
            keep.append(references.wrist)
    if protection:
        k = torch.cat([v.flatten(0, 1) for v in keep]).to(dtype)
        protect = k.T @ k
        del k
    x = torch.cat(copies).to(dtype)
    norms = x.norm(dim=1)
    if references is not None:
        scene = references.scene.to(dtype).flatten(0, 1)
        norms = torch.cat([norms, scene.norm(dim=1).repeat(q)])
    gram = x.T @ x
    gram.div_(q)
    if ridge == "median":
        lam = norms.median().item() ** 2
    elif ridge == "trace":
        lam = gram.diagonal().mean().item()
    else:
        lam = float(ridge)
    if not math.isfinite(lam) or lam <= 0:
        raise ValueError(
            "Degenerate ridge penalty. Check features or set a positive ridge"
        )
    if protection:
        gram.add_(protect, alpha=protection)
        del protect
    gram.diagonal().add_(lam)
    factor = torch.linalg.cholesky(gram)
    del gram
    residual = (torch.cat(goals).to(dtype) - x) @ w.T
    if target == "mean_residual":
        start = 0
        for group in groups:
            for changed in group.changed:
                end = start + changed.shape[0] * changed.shape[1]
                block = residual[start:end].view(*changed.shape[:2], -1)
                block.copy_(block.mean(0).expand_as(block))
                start = end
    rhs = x.T @ residual
    delta = torch.cholesky_solve(rhs.div_(q), factor).T.contiguous()
    if not torch.isfinite(delta).all():
        raise ArithmeticError("Nonfinite weight update")
    return delta
