from __future__ import annotations

import numpy as np


def float_to_pcm16(audio: np.ndarray) -> bytes:
    """Convert normalized float audio samples to little-endian PCM16 bytes."""
    samples = np.asarray(audio, dtype=np.float32)
    samples = np.clip(samples, -1.0, 1.0)
    pcm16 = (samples * 32767.0).astype("<i2")
    return pcm16.tobytes()