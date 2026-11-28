"""Integer-only hardware reference. Pixel i occupies packed input bit i."""
from numbers import Integral


def integer(value):
    if not isinstance(value, Integral):
        raise ValueError("Expected an integer")
    return int(value)


def bits(values):
    values = tuple(integer(v) for v in values)
    if len(values) != 16 or any(v not in (0, 1) for v in values):
        raise ValueError("Expected exactly 16 binary integers")
    return values


def pack(values):
    return sum(v << i for i, v in enumerate(bits(values)))


def unpack(word):
    word = integer(word)
    if not 0 <= word <= 65535:
        raise ValueError("Expected an unsigned 16-bit word")
    return tuple((word >> i) & 1 for i in range(16))


class IntegerPerceptron:
    def __init__(self, weight_bits=4, bias_bits=6):
        self.weight_bits, self.bias_bits = integer(weight_bits), integer(bias_bits)
        if not 2 <= self.weight_bits <= 16 or not 2 <= self.bias_bits <= 16:
            raise ValueError("Precision must be in [2,16]")
        self.wmin, self.wmax = -(1 << (self.weight_bits-1)), (1 << (self.weight_bits-1))-1
        self.bmin, self.bmax = -(1 << (self.bias_bits-1)), (1 << (self.bias_bits-1))-1
        self.reset()

    def reset(self):
        self.weights = [0] * 16
        self.bias = 0

    def state(self):
        return dict(weight_bits=self.weight_bits, bias_bits=self.bias_bits,
                    weights=self.weights.copy(), bias=self.bias)

    @classmethod
    def from_state(cls, state):
        model = cls(state['weight_bits'], state['bias_bits'])
        weights = [integer(v) for v in state['weights']]
        bias = integer(state['bias'])
        if len(weights) != 16 or any(not model.wmin <= w <= model.wmax for w in weights):
            raise ValueError("Invalid weights")
        if not model.bmin <= bias <= model.bmax:
            raise ValueError("Invalid bias")
        model.weights, model.bias = weights, bias
        return model

    def score(self, values):
        return self.bias + sum(w*x for w, x in zip(self.weights, bits(values)))

    def predict(self, values):
        return int(self.score(values) >= 0)

    def teach(self, values, target):
        values, target = bits(values), integer(target)
        if target not in (0, 1):
            raise ValueError("Target must be 0 or 1")
        score = self.score(values)
        prediction = int(score >= 0)
        delta = target - prediction
        raw = [w + delta*x for w, x in zip(self.weights, values)]
        raw_bias = self.bias + delta
        clipped_weights = sum(not self.wmin <= w <= self.wmax for w in raw)
        clipped_bias = int(not self.bmin <= raw_bias <= self.bmax)
        self.weights = [min(self.wmax, max(self.wmin, w)) for w in raw]
        self.bias = min(self.bmax, max(self.bmin, raw_bias))
        return dict(score=score, prediction=prediction, delta=delta, updated=bool(delta),
                    weight_clips=clipped_weights, bias_clips=clipped_bias,
                    weight_boundary_count=sum(w in (self.wmin, self.wmax) for w in self.weights),
                    bias_at_boundary=int(self.bias in (self.bmin, self.bmax)))
