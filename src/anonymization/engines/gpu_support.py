from __future__ import annotations


def detect_thinc_gpu_support() -> bool:
    """Return GPU capability from thinc across different API shapes.

    thinc exposed `has_gpu` as a callable in some versions and as a bool-like
    value in others. This helper normalizes both variants.
    """

    from thinc import util as thinc_util

    has_gpu_attr = getattr(thinc_util, "has_gpu", False)
    if callable(has_gpu_attr):
        try:
            return bool(has_gpu_attr())
        except TypeError:
            # Some environments expose a bool-like object that is technically
            # callable according to `callable(...)` checks.
            return bool(has_gpu_attr)

    return bool(has_gpu_attr)

