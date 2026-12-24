"""Scene-image transformations and image-only controls (Appendix D)."""

from collections.abc import Sequence

import cv2
import numpy as np

CONDITIONS = ("blur", "shadow", "occlusion", "translation")


def perturb(frame: np.ndarray, condition: str) -> np.ndarray:
    """Transform one HWC uint8 RGB scene. Do not pass the wrist image here."""
    if frame.ndim != 3 or frame.shape[-1] != 3 or frame.dtype != np.uint8:
        raise ValueError("Expected an HWC uint8 RGB frame")
    h, w = frame.shape[:2]
    if condition == "clean":
        return frame.copy()
    if condition == "blur":
        if (h, w) not in {(256, 256), (480, 480)}:
            raise ValueError(
                "The blur presets are defined for 256 or 480 pixel square frames"
            )
        k = 41 if h == 256 else 77
        return cv2.GaussianBlur(frame, (k, k), 9 * h / 256)
    if condition == "translation":
        if (h, w) != (256, 256):
            raise ValueError("Translation is defined for LIBERO frames at 256 x 256")
        return np.pad(frame[:-16, :-40], ((16, 0), (40, 0), (0, 0)), mode="edge")
    y, x = np.mgrid[:h, :w]
    x, y = x * (256 / w), y * (256 / h)
    if condition == "shadow":
        return np.rint(
            frame * np.where(abs(x - 0.55 * y - 54) < 62, 0.18, 1)[:, :, None]
        ).astype(np.uint8)
    if condition == "occlusion":
        result = frame.copy()
        result[(y >= 94) & (y < 158) & (x >= 72) & (x < 184)] = 128
        return result
    raise ValueError(
        f"Unknown condition {condition!r}. Camera rotation requires a simulator."
    )


def _align(frame, dy, dx):
    h, w = frame.shape[:2]
    rows = np.clip(np.arange(h) + dy, 0, h - 1)
    cols = np.clip(np.arange(w) + dx, 0, w - 1)
    return frame[rows[:, None], cols[None, :]]


def fit_image_control(frames: Sequence[np.ndarray], condition: str) -> dict:
    """Fit an image-only correction from the same clean calibration frames."""
    if len(frames) == 0 or condition not in CONDITIONS:
        raise ValueError(
            "Specify a nonempty calibration set and a fixed-camera perturbation"
        )
    if condition == "blur":
        return {"kernel": _blur_kernel(frames)}
    scores = 0.0
    for clean in frames:
        h, w = clean.shape[:2]
        cy, cx = h // 4, w // 4
        x = cv2.cvtColor(perturb(clean, condition), cv2.COLOR_RGB2GRAY)
        ref = cv2.cvtColor(clean, cv2.COLOR_RGB2GRAY)
        scores = scores + cv2.matchTemplate(
            x, ref[cy:-cy, cx:-cx], cv2.TM_CCOEFF_NORMED
        ).astype(np.float64)
    row, col = np.unravel_index(scores.argmax(), scores.shape)
    dy, dx = int(row - cy), int(col - cx)
    xx, xy, sx, sy = 1.0, 0.0, 0.0, 0.0
    for clean in frames:
        v = _align(perturb(clean, condition), dy, dx) / 255.0
        target = clean / 255.0 - v
        xx += v * v
        xy += v * target
        sx += v
        sy += target
    n = len(frames) + 1
    det = xx * n - sx * sx
    return {
        "dy": dy,
        "dx": dx,
        "a": (n * xy - sx * sy) / det,
        "b": (xx * sy - sx * xy) / det,
    }


def _blur_kernel(frames):
    offsets = np.array([-18, -9, -4, -2, -1, 0, 1, 2, 4, 9, 18])
    dy, dx = map(np.ravel, np.meshgrid(offsets, offsets, indexing="ij"))
    rng = np.random.default_rng(7979)
    clean, changed = [], []

    def sample(im, y, x):
        v = np.pad(im, ((18, 18), (18, 18), (0, 0)), mode="reflect")
        return (
            v[y[:, None] + dy + 18, x[:, None] + dx + 18]
            .transpose(0, 2, 1)
            .reshape(-1, 121)
        )

    for frame in frames:
        if frame.shape != (256, 256, 3):
            raise ValueError("The blur control uses LIBERO frames")
        y, x = np.unravel_index(rng.choice(256 * 256, 128, replace=False), (256, 256))

        clean.append(sample(frame, y, x))
        changed.append(sample(perturb(frame, "blur"), y, x))
    c, x = [np.concatenate(rows).astype(float) / 255 for rows in [clean, changed]]
    lam = np.median((x * x).sum(1))
    alpha = np.linalg.solve(
        x.T @ x + 2 * c.T @ c + lam * np.eye(121), x.T @ (c[:, 60] - x[:, 60])
    )
    kernel = np.zeros((37, 37))
    kernel[18 + dy, 18 + dx] = alpha
    kernel[18, 18] += 1
    return kernel


def correct_image(frame, params):
    """Apply the fitted control to a clean or changed input."""
    if "kernel" in params:
        pixels = cv2.filter2D(frame.astype(float), -1, params["kernel"])
    else:
        v = _align(frame, int(params["dy"]), int(params["dx"]))
        pixels = v * (1 + params["a"]) + 255 * params["b"]
    return np.rint(pixels).clip(0, 255).astype(np.uint8)
