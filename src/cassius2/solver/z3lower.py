"""Skeleton for SMT lowering.

Future work:
- introduce symbolic width variables
- lower rectangle and visibility properties to Z3
- support bounded responsive proofs
"""

from __future__ import annotations


class SolverNotReadyError(NotImplementedError):
    pass


def lower_snapshot(*args, **kwargs):
    raise SolverNotReadyError("SMT lowering has not been implemented yet.")
