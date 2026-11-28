import numpy as np
from scipy.optimize import linprog, milp, Bounds, LinearConstraint


def representation(x, y):
    patterns, inverse, counts = np.unique(x, axis=0, return_inverse=True, return_counts=True)
    class_counts = np.array([[sum(y[inverse == i] == c) for c in (0, 1)]
                             for i in range(len(patterns))])
    collisions = np.flatnonzero(np.all(class_counts > 0, axis=1))
    return dict(n=len(y), unique_patterns=len(patterns),
                unique_per_class=[len(np.unique(x[y == c], axis=0)) for c in (0, 1)],
                duplicate_patterns=int(sum(counts > 1)),
                collision_patterns=len(collisions),
                unavoidable_errors=int(class_counts.min(axis=1).sum()),
                ceiling=float(class_counts.max(axis=1).sum()/len(y)),
                collisions=[dict(pattern=patterns[i].tolist(), counts=class_counts[i].tolist(),
                                 indices=np.flatnonzero(inverse == i).tolist()) for i in collisions])


def linear_feasibility(x, y, bounded=False):
    a = np.column_stack([x, np.ones(len(x))]).astype(float)
    signs = 2*y-1
    if bounded:
        result = milp(np.zeros(17), integrality=np.ones(17),
                      bounds=Bounds([-8]*16+[-32], [7]*16+[31]),
                      constraints=LinearConstraint(signs[:, None]*a, (y == 0).astype(int), np.inf),
                      options={'time_limit': 10})
    else:
        result = linprog(np.zeros(17), A_ub=-signs[:, None]*a, b_ub=-np.ones(len(y)),
                         bounds=[(None, None)]*17, method='highs', options={'time_limit': 10})
    feasible = result.x is not None
    if feasible:
        solution = np.rint(result.x) if bounded else result.x
        required = (y == 0).astype(int) if bounded else np.ones(len(y))
        feasible = bool(np.all(signs*(a @ solution) >= required-1e-7))
    status = 'feasible' if feasible else ('infeasible' if result.status == 2 else 'unknown/time limit')
    return dict(status=status, solver_status=int(result.status), message=result.message,
                witness=solution.tolist() if feasible else None)
