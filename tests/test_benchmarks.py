import numpy as np
import pytest

from benchmarks.environments import TASKS, Frame
from benchmarks.rollout import sample, starts
from wsp4vla.vision import correct_image, fit_image_control, perturb


def test_split_integrity():
    for bench, n, m in [("libero90", 32, 16), ("metaworld", 16, 26)]:
        splits = [
            {t["task"] for t in TASKS[bench + "_" + k]}
            for k in ("source", "joint", "test")
        ]
        assert list(map(len, splits)) == [8, n, m]
        assert len(set.union(*splits)) == 8 + n + m
    for k, tasks in TASKS.items():
        for t in tasks:
            states = [
                s for key in ("calibration", "test", "fresh") for s in t.get(key, [])
            ]
            assert len(states) == len(set(states))
            if "test" in t:
                assert len(starts(k, t, False, False)) == len(t["test"]) * (
                    2 if k == "rotation" else 1
                )
    assert len(TASKS["rotation"]) == 12
    assert {t["transfer_to"] for t in TASKS["rotation"]} == {
        t["task"] for t in TASKS["rotation"]
    }


def test_shifts():
    x = np.full((256, 256, 3), 100, dtype=np.uint8)
    x[30, 50] = 255
    assert np.all(perturb(x, "translation")[46, 90] == 255)
    assert np.all(perturb(x, "occlusion")[94:158, 72:184] == 128)
    assert np.all(perturb(x, "shadow")[0, 54] == 18)
    assert np.all(perturb(x, "blur")[30, 50] < 255)
    assert np.all(x[30, 50] == 255) and x[100, 100, 0] == 100
    with pytest.raises(ValueError):
        perturb(x, "rotation")


@pytest.mark.parametrize("condition", ["blur", "shadow", "occlusion", "translation"])
def test_image_control(condition):
    rng = np.random.default_rng(45)
    images = rng.integers(0, 256, (3, 256, 256, 3), dtype=np.uint8)
    params = fit_image_control(images, condition)
    pred = correct_image(perturb(images[0], condition), params)
    assert pred.shape == images[0].shape and pred.dtype == np.uint8
    if condition == "translation":
        assert (params["dy"], params["dx"]) == (16, 40)
        np.testing.assert_array_equal(pred[:-16, :-40], images[0, :-16, :-40])


def test_pairing_rejects_mismatched_state():
    img = np.zeros((2, 2, 3), dtype=np.uint8)
    changed = Frame(img + 1, np.ones(2), img)
    clean = Frame(img, np.ones(2), img)

    class Twin:
        def reset(self, start):
            pass

        def observe(self):
            return clean

    row = sample("rotation", {0: changed}, [], Twin(), 0)
    assert row["changed"].all() and not row["scene"].any()
    changed.state[0] = 2
    with pytest.raises(RuntimeError, match="Unmatched"):
        sample("rotation", {0: changed}, [], Twin(), 0)
