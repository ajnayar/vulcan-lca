"""Dual-backend Sparse LU linear solver for VU.LCA.N.

Automatically accelerates with SciPy SuperLU (`scipy.sparse.linalg.splu`) when scipy/numpy
are installed, and transparently falls back to a fast, cached pure-Python LU solver with
partial pivoting (`PureSparseLU`) when running offline without compiled C extensions.
"""

from __future__ import annotations

import hashlib
from collections import OrderedDict
from typing import Sequence

try:
    import numpy as np  # type: ignore
    import scipy.sparse as sp  # type: ignore
    import scipy.sparse.linalg as spla  # type: ignore

    HAS_SCIPY = True
except ImportError:
    np = None  # type: ignore
    sp = None  # type: ignore
    spla = None  # type: ignore
    HAS_SCIPY = False


class SingularTechnosphereError(ValueError):
    """Raised when the technosphere matrix A is singular or under-determined."""


class CachedLUFactorization:
    """Factorized LU representation supporting repeated O(nnz) solves."""

    def __init__(self, n: int, entries: list[tuple[int, int, float]]):
        self.n = n
        self.backend = "scipy-superlu" if HAS_SCIPY else "vulcan-pure-lu"
        if n == 0:
            return
        if HAS_SCIPY:
            rows = [r for r, _, _ in entries]
            cols = [c for _, c, _ in entries]
            vals = [v for _, _, v in entries]
            mat = sp.csc_matrix((vals, (rows, cols)), shape=(n, n), dtype=float)
            try:
                self._lu = spla.splu(mat)
            except RuntimeError as exc:
                raise SingularTechnosphereError(f"Singular technosphere matrix: {exc}") from exc
        else:
            self._factorize_pure(n, entries)

    def _factorize_pure(self, n: int, entries: list[tuple[int, int, float]]) -> None:
        """Doolittle LU decomposition with partial pivoting on sparse-initialized rows."""
        mat = [[0.0] * n for _ in range(n)]
        for r, c, v in entries:
            mat[r][c] += v

        perm = list(range(n))
        for k in range(n):
            # Partial pivoting
            pivot_row = k
            max_val = abs(mat[k][k])
            for i in range(k + 1, n):
                av = abs(mat[i][k])
                if av > max_val:
                    max_val = av
                    pivot_row = i
            if max_val < 1e-15:
                raise SingularTechnosphereError(
                    f"Singular technosphere matrix at pivot index {k} (check unlinked or cyclic processes)."
                )
            if pivot_row != k:
                mat[k], mat[pivot_row] = mat[pivot_row], mat[k]
                perm[k], perm[pivot_row] = perm[pivot_row], perm[k]

            piv = mat[k][k]
            row_k = mat[k]
            # Collect nonzero columns to the right of k in pivot row for sparse inner loop
            nz_cols = [j for j in range(k + 1, n) if row_k[j] != 0.0]
            for i in range(k + 1, n):
                row_i = mat[i]
                factor = row_i[k]
                if factor == 0.0:
                    continue
                factor /= piv
                row_i[k] = factor
                for j in nz_cols:
                    row_i[j] -= factor * row_k[j]

        self._lu_mat = mat
        self._perm = perm

    def solve(self, rhs: Sequence[float]) -> list[float]:
        """Solve A * x = rhs using cached LU factors."""
        n = self.n
        if n == 0:
            return []
        if HAS_SCIPY:
            vec = np.asarray(rhs, dtype=float)
            sol = self._lu.solve(vec)
            return [float(x) for x in sol]

        mat = self._lu_mat
        perm = self._perm
        # Forward substitution (L * y = P * rhs)
        y = [float(rhs[perm[i]]) for i in range(n)]
        for i in range(1, n):
            row_i = mat[i]
            s = y[i]
            for j in range(i):
                lij = row_i[j]
                if lij != 0.0:
                    s -= lij * y[j]
            y[i] = s

        # Back substitution (U * x = y)
        x = [0.0] * n
        for i in range(n - 1, -1, -1):
            row_i = mat[i]
            s = y[i]
            for j in range(i + 1, n):
                uij = row_i[j]
                if uij != 0.0:
                    s -= uij * x[j]
            x[i] = s / row_i[i]
        return x


class SparseLUCache:
    """LRU cache of factorized technosphere matrices keyed by structural+value fingerprint."""

    def __init__(self, max_entries: int = 32):
        self.max_entries = max_entries
        self._cache: OrderedDict[str, CachedLUFactorization] = OrderedDict()

    def get_or_factorize(self, n: int, entries: list[tuple[int, int, float]]) -> CachedLUFactorization:
        h = hashlib.blake2b(digest_size=16)
        h.update(str(n).encode())
        for r, c, v in sorted(entries):
            h.update(f"{r},{c}:{v:.12g};".encode())
        key = h.hexdigest()

        cached = self._cache.get(key)
        if cached is not None:
            self._cache.move_to_end(key)
            return cached

        lu = CachedLUFactorization(n, entries)
        self._cache[key] = lu
        if len(self._cache) > self.max_entries:
            self._cache.popitem(last=False)
        return lu

    def clear(self) -> None:
        self._cache.clear()


GLOBAL_LU_CACHE = SparseLUCache(max_entries=32)


def solver_backend_info() -> dict[str, object]:
    return {
        "backend": "scipy-superlu" if HAS_SCIPY else "vulcan-pure-lu",
        "scipy_available": HAS_SCIPY,
        "cached_factorizations": len(GLOBAL_LU_CACHE._cache),
    }
