import numpy as np
from src.separability import representation, linear_feasibility


def test_collision_and_xor_distinguished_from_linear_separation():
    x = np.zeros((4,16), dtype=int)
    x[:,:2] = [[0,0],[0,1],[1,0],[1,1]]
    xor = np.array([0,1,1,0])
    assert representation(x,xor)['ceiling']==1
    assert linear_feasibility(x,xor)['status']=='infeasible'
    simple = np.array([0,0,1,1])
    assert linear_feasibility(x,simple)['status']=='feasible'
    assert linear_feasibility(x,simple,True)['status']=='feasible'
    same = np.zeros((2,16),dtype=int)
    collision = representation(same,np.array([0,1]))
    assert collision['collision_patterns']==1 and collision['ceiling']==.5
    assert linear_feasibility(same,np.array([0,1]),True)['status']=='infeasible'
