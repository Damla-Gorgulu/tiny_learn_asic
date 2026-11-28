import numpy as np
from src.dataset import load, preprocess
from src.integer_perceptron import pack, unpack


def test_all_packed_words_roundtrip():
    for word in range(65536): assert pack(unpack(word))==word
    assert pack([1]+[0]*15)==1
    assert pack([0]*15+[1])==0x8000


def test_explicit_manual_pooling():
    ids,images,y,x = load()
    for n in [0,1,5,17,100,359]:
        manual = []
        for row in range(4):
            for col in range(4):
                total = sum(int(images[n,2*row+dr,2*col+dc]) for dr in range(2) for dc in range(2))
                manual.append(int(total >= 32))
        assert x[n].tolist()==manual
    for i in range(16):
        image = np.zeros((1,8,8))
        r,c = divmod(i,4)
        image[0,2*r:2*r+2,2*c:2*c+2]=8
        assert pack(preprocess(image)[0])==1<<i
        image[0,2*r,2*c]=7
        assert pack(preprocess(image)[0])==0
    assert len(ids)==360 and len(set(ids))==360
