import json
from pathlib import Path
import numpy as np
from src.dataset import load
from src.integer_perceptron import IntegerPerceptron, unpack

ROOT = Path(__file__).resolve().parents[1]


def test_splits_and_demo_balance():
    ids,_,y,_ = load()
    lookup = dict(zip(ids,y))
    manifests = json.loads((ROOT/'data/split_manifest.json').read_text())
    assert sum(s['experiment']=='general' for s in manifests)==10
    assert sum(s['experiment']=='demo' for s in manifests)==30
    for s in manifests:
        train,val,test = map(set,[s['train'],s['validation'],s['test']])
        assert not train & test and not train & val and not val & test
        assert train|val|test==set(ids)
        if s['experiment']=='demo':
            assert len(train)==40 and len(test)==320
            assert [sum(lookup[i]==c for i in train) for c in (0,1)]==[20,20]


def test_golden_json_and_hex_agree_and_replay():
    traces = json.loads((ROOT/'results/rtl_golden_vectors.json').read_text())
    lines = (ROOT/'results/rtl_golden_vectors.hex').read_text().splitlines()
    assert len(lines)==len(traces) and len(lines)>1120
    def signed(word,width): return word-(1<<width) if word & (1<<(width-1)) else word
    for t,line in zip(traces,lines):
        teach,word,label,iw,ib,score,pred,updated,fw,fb,post = [int(v,16) for v in line.split()]
        model = IntegerPerceptron.from_state(t['initial'])
        x = unpack(word)
        assert model.weights==[signed((iw>>(4*i))&15,4) for i in range(16)]
        assert model.bias==signed(ib,6)
        assert model.score(x)==t['score']==signed(score,10)
        assert model.predict(x)==t['prediction']==pred
        assert teach==t['teach'] and label==t['label']
        if teach: assert model.teach(x,label)['updated']==bool(updated)
        else: assert not updated
        assert model.state()==t['final']
        assert model.weights==[signed((fw>>(4*i))&15,4) for i in range(16)]
        assert model.bias==signed(fb,6)
        assert model.predict(x)==post==t['post_prediction']
