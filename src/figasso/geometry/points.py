"""Converting each form points may be given in into one array shape."""

import numpy as np
from numpy.typing import ArrayLike, NDArray


def as_points(points: ArrayLike) -> NDArray[np.float64]:
    """Turn a point `(x, y)`, a `(2,)` array or an `(N, 2)` array into an `(N, 2)` float array.

    Args:
        points: one point or many, in any array-like, such as a tuple, numpy array, jax array or cpu torch tensor

    Returns:
        points as an `(N, 2)` float array, one row per point

    Raises:
        ValueError: if `points` is not one of the accepted shapes
    """
    array = np.atleast_2d(np.asarray(points, dtype=np.float64))
    if array.ndim != 2 or array.shape[1] != 2:
        raise ValueError(f"expected a point (x, y) or an (N, 2) array, got shape {np.shape(points)}")
    return array
