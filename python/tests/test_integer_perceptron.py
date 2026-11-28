import ast
import inspect
import random
import pytest
from src import integer_perceptron as reference
from src.integer_perceptron import IntegerPerceptron as Model


def state(weights, bias):
    return dict(weight_bits=4, bias_bits=6, weights=weights, bias=bias)


def test_reset_tie_and_sign():
    model = Model()
    assert model.predict([0]*16) == 1
    for bias, expected in [(-1,0),(0,1),(1,1)]:
        model = Model.from_state(state([0]*16,bias))
        assert model.score([1]*16)==bias
        assert model.predict([1]*16)==expected
    model.teach([1]*16,0); model.reset()
    assert model.state()==state([0]*16,0)


def test_correct_no_change_and_inactive_weights():
    model = Model()
    before = model.state()
    assert not model.teach([1]*16,1)['updated']
    assert before == model.state()
    result = model.teach([1,0]*8,0)
    assert result['prediction']==1 and result['delta']==-1
    assert model.weights==[-1,0]*8 and model.bias==-1
    result = model.teach([1,0]*8,1)
    assert result['prediction']==0 and result['delta']==1
    assert model.weights==[0]*16 and model.bias==0


@pytest.mark.parametrize('weights,bias,label,expected_w,expected_b', [
    ([7]+[-8]*15,0,1,[7]+[-7]*15,1),
    ([-8]+[7]*15,0,0,[-8]+[6]*15,-1),
    ([7]*16,-32,0,[6]*16,-32),
    ([-8]*16,31,1,[-7]*16,31),
])
def test_saturation(weights,bias,label,expected_w,expected_b):
    model = Model.from_state(state(weights,bias))
    result = model.teach([1]*16,label)
    assert result['updated']
    assert model.weights==expected_w and model.bias==expected_b
    assert result['weight_clips']+result['bias_clips']>0


def test_random_transactions_against_independent_serial_reference():
    rng = random.Random(581)
    for _ in range(1000):
        w = [rng.randrange(-8,8) for _ in range(16)]
        b = rng.randrange(-32,32)
        x = [rng.randrange(2) for _ in range(16)]
        y = rng.randrange(2)
        model = Model.from_state(state(w,b))
        before = model.state()
        accumulator = b
        for i in range(16):
            if x[i]: accumulator += w[i]
            assert -512 <= accumulator <= 511
        pred = int(accumulator>=0)
        assert model.predict(x)==pred and model.state()==before
        direction = y-pred
        expected = w.copy()
        for i in range(16):
            if x[i] and direction:
                expected[i] = max(-8,min(7,expected[i]+direction))
        update = model.teach(x,y)
        assert update['score']==accumulator
        assert model.weights==expected and model.bias==max(-32,min(31,b+direction))


def test_determinism_frozen_inference_and_bounds():
    rng = random.Random(37)
    examples = [([rng.randrange(2) for _ in range(16)],rng.randrange(2)) for _ in range(200)]
    a,b = Model(), Model()
    for x,y in examples:
        assert a.teach(x,y)==b.teach(x,y)
    assert a.state()==b.state()
    before = a.state()
    for x,_ in examples: a.predict(x)
    assert before==a.state()
    assert Model.from_state(state([-8]*16,-32)).score([1]*16)==-160
    assert Model.from_state(state([7]*16,31)).score([1]*16)==143
    for active in range(17):
        assert -512 <= -32-8*active <= 31+7*active <= 511


def test_integer_only_and_input_validation():
    tree = ast.parse(inspect.getsource(reference))
    assert not any(isinstance(n,ast.Constant) and isinstance(n.value,float) for n in ast.walk(tree))
    assert not any(isinstance(n,ast.Div) for n in ast.walk(tree))
    model = Model()
    for bad in [[0.0]*16, [2]*16, [1]*15]:
        with pytest.raises(ValueError): model.teach(bad,0)
    with pytest.raises(ValueError): model.teach([0]*16,0.0)
    with pytest.raises(ValueError): Model.from_state(state([8]*16,0))
    with pytest.raises(ValueError): Model.from_state(state([0]*16,32))
