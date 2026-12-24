import pytest
import torch

from wsp4vla import Calibration, References, fit
from wsp4vla.policy import apply_update, save_update


def data():
    rng = torch.Generator().manual_seed(72)

    def draw(n):
        return torch.randn(n, 3, 5, dtype=torch.float64, generator=rng)

    w = torch.randn(4, 5, dtype=torch.float64, generator=rng)
    groups = [Calibration(draw(n), [draw(n), draw(n)], draw(n)) for n in [4, 7]]
    return w, groups, References(draw(3), draw(3))


@pytest.mark.parametrize("target", ["matched", "mean_reference", "mean_residual"])
@pytest.mark.parametrize("protection", [0.0, 2.0])
def test_direct_least_squares(target, protection):
    # Independent implementation via a tall augmented system rather than normal equations.
    w, groups, ref = data()
    before = w.clone()
    x, residual, keep = [], [], [ref.scene, ref.wrist]
    for group in groups:
        keep.extend([group.clean, group.wrist])
        clean = group.clean
        if target == "mean_reference":
            clean = clean.mean(0, keepdim=True)
        for changed in group.changed:
            r = (clean - changed) @ w.T
            if target == "mean_residual":
                r = r.mean(0, keepdim=True).expand_as(r)
            residual.append(r)
            x.append(changed)
    X = torch.cat(x).flatten(0, 1)
    K = torch.cat(keep).flatten(0, 1)
    R = torch.cat(residual).flatten(0, 1)
    norms = torch.cat([X, ref.scene.flatten(0, 1).repeat(2, 1)]).norm(dim=1)
    eye = torch.eye(w.shape[1], dtype=w.dtype)
    A = torch.cat([X / (2**0.5), protection**0.5 * K, norms.median() * eye])
    B = torch.cat([R / (2**0.5), w.new_zeros((len(K) + len(eye), len(w)))])
    expected = torch.linalg.lstsq(A, B).solution.T
    actual = fit(w, groups, references=ref, target=target, protection=protection)
    torch.testing.assert_close(actual, expected)
    assert torch.equal(before, w)


def test_identity_penalties_and_pooling():
    w, groups, _ = data()
    c = groups[0].clean
    assert torch.equal(fit(w, [Calibration(c, [c])]), torch.zeros_like(w))
    pooled = fit(w, groups)
    separate = sum(fit(w, [s]) for s in groups) / len(groups)
    assert not torch.allclose(pooled, separate)
    gram = torch.cat([x for g in groups for x in g.changed]).flatten(0, 1)
    lam = gram.square().sum() / (w.shape[1] * 2)
    torch.testing.assert_close(
        fit(w, groups, ridge="trace"), fit(w, groups, ridge=lam.item())
    )
    torch.testing.assert_close(pooled, fit(w, list(reversed(groups))))


def test_bad_input():
    w, groups, _ = data()
    c = groups[0].clean
    for group in [
        Calibration(c, []),
        Calibration(c, [c[:-1]]),
        Calibration(c, [c], c[:-1]),
        Calibration(c, [c * torch.nan]),
    ]:
        with pytest.raises(ValueError):
            fit(w, [group])
    with pytest.raises(ValueError):
        fit(w, groups + [Calibration(c, [c])])
    with pytest.raises(ValueError):
        fit(w, groups, protection=-1)
    with pytest.raises(ValueError):
        fit(w, groups, ridge=0)


def test_roundtrip_and_reject_wrong_checkpoint(tmp_path):
    w, groups, _ = data()
    w = w.bfloat16()
    delta = fit(w, groups)
    dest = tmp_path / "update.safetensors"
    profile = "smol-metaworld"
    save_update(dest, profile, w, delta)
    with pytest.raises(ValueError):
        apply_update(dest, "smol-rotation", w)
    with pytest.raises(ValueError):
        apply_update(dest, profile, w + 1)
    actual = w.clone()
    apply_update(dest, profile, actual)
    assert torch.equal(actual, (w.float() + delta).to(w.dtype))
    with pytest.raises(ValueError):
        apply_update(dest, profile, actual)
