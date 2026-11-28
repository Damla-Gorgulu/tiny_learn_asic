"""Export the original 30 demo trials: python -m src.export_rtl_vectors."""
import argparse
import csv
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import statistics

import numpy as np
from .dataset import load
from .experiments import FINAL_EPOCH, fit, metrics, evaluate
from .integer_perceptron import IntegerPerceptron, pack

ROOT = Path(__file__).resolve().parents[1]
SENTINEL = 'f' * 32


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pack_record(op, label=0, image=0, score=0, prediction=0, update=0, bias=0, weights=None):
    weights = [0]*16 if weights is None else weights
    if op not in (0, 1, 2) or label not in (0, 1) or prediction not in (0, 1) or update not in (0, 1):
        raise ValueError('Invalid operation/boolean')
    if not 0 <= image < 65536 or not -512 <= score <= 511 or not -32 <= bias <= 31:
        raise ValueError('Field out of range')
    if len(weights) != 16 or any(not -8 <= w <= 7 for w in weights):
        raise ValueError('Invalid weights')
    value = (op << 99) | (label << 98) | (image << 82) | ((score & 1023) << 72)
    value |= (prediction << 71) | (int(update) << 70) | ((bias & 63) << 64)
    value |= sum((int(w) & 15) << (4*i) for i, w in enumerate(weights))
    if op == 2 and value != 2 << 99:
        raise ValueError('RESET payload must be zero')
    return f'{value:032x}'


def export(output):
    output.mkdir(parents=True, exist_ok=True)
    ids, _, y, x = load()
    metadata = json.loads((ROOT/'data/metadata.json').read_text())
    assert FINAL_EPOCH == metadata['final_epoch'] == 20
    assert metadata['demo_seeds'] == list(range(30))
    # Verify regenerated preprocessing against the original exported dataset, including row order.
    with (ROOT/'data/digits_0_1_4x4.csv').open() as f:
        archived = list(csv.DictReader(f))
    assert [int(r['source_id']) for r in archived] == ids.tolist()
    for i, row in enumerate(archived):
        assert int(row['label']) == int(y[i])
        assert [int(row[f'pixel_{j:02}']) for j in range(16)] == x[i].tolist()
    splits = json.loads((ROOT/'data/split_manifest.json').read_text())
    originals = {}
    with (ROOT/'results/seed_results.csv').open() as f:
        for r in csv.DictReader(f):
            if r['experiment']=='demo' and r['model']=='int4' and int(r['epoch'])==20:
                originals[int(r['seed'])] = r
    assert set(originals) == set(range(30))
    lines, trials, summary = [], [], []
    for seed in range(30):
        split = next(s for s in splits if s['experiment']=='demo' and s['seed']==seed)
        rng = np.random.default_rng(seed)
        train = np.concatenate([rng.choice(np.flatnonzero(y==c), 20, replace=False) for c in (0, 1)])
        test = np.setdiff1d(np.arange(len(y)), train)
        assert ids[train].tolist() == split['train']
        assert ids[test].tolist() == split['test'] and not split['validation']
        start = len(lines)+1  # One-based physical line numbers.
        lines.append(pack_record(2))
        model = IntegerPerceptron()
        rng = np.random.default_rng(10000+seed)
        ordered_ids, updates = [], 0
        for epoch in range(20):
            order = rng.permutation(train)
            ordered_ids.append(ids[order].tolist())
            for i in order:
                t = model.teach(x[i], int(y[i]))
                updates += int(t['updated'])
                lines.append(pack_record(1, int(y[i]), pack(x[i]), t['score'], t['prediction'],
                                         t['updated'], model.bias, model.weights))
        final_state = model.state()
        predictions = []
        for i in test:
            score, prediction = model.score(x[i]), model.predict(x[i])
            predictions.append(prediction)
            lines.append(pack_record(0, int(y[i]), pack(x[i]), score, prediction, 0,
                                     model.bias, model.weights))
        assert final_state == model.state()
        measured = metrics(y[test], np.array(predictions))
        for key, value in measured.items():
            assert abs(float(originals[seed][key])-value) < 1e-14, (seed, key, value, originals[seed][key])
        # Replay through the untouched original experiment entry point as an order/state check.
        _, states = fit(x, y, train, test, seed, precision=4, epochs=20)
        assert states[20] == final_state
        assert evaluate(IntegerPerceptron.from_state(states[20]), x[test]).tolist() == predictions
        if seed == 0:
            old = json.loads((ROOT/'results/rtl_golden_vectors.json').read_text())[:1120]
            for index, t in enumerate(old):
                expected = pack_record(t['teach'], t['label'], int(t['input_hex'],16), t['score'],
                                       t['prediction'], t['updated'], t['final']['bias'], t['final']['weights'])
                assert expected == lines[start+index], index
        trials.append(dict(seed=seed, subset_seed=seed, order_seed=10000+seed, epochs=20,
                           reset_line=start, train_start_line=start+1, test_start_line=start+801,
                           last_line=len(lines), train_source_ids=split['train'], validation_source_ids=[],
                           test_source_ids=split['test'], epoch_training_source_ids=ordered_ids,
                           distinct_training_sources=40, train_class_counts=[20,20],
                           training_transactions=800, evaluation_transactions=320, updates=updates,
                           test_class_counts=[int(sum(y[test]==c)) for c in (0,1)],
                           test_patterns_seen_in_train=split['test_pattern_seen_in_train'],
                           final_state=final_state, metrics=measured,
                           original_metrics={k:float(originals[seed][k]) for k in measured},
                           balanced_accuracy_difference=measured['balanced_accuracy']-float(originals[seed]['balanced_accuracy'])))
        summary.append(dict(seed=seed, training_transactions=800, test_count=320, updates=updates, **measured))
    lines.append(SENTINEL)
    assert len(lines) < 65536
    full = output/'golden_vectors.mem'
    full.write_text('\n'.join(lines)+'\n')
    smoke = output/'golden_vectors_smoke_seed0.mem'
    smoke_lines = lines[:1121]+[SENTINEL]
    smoke.write_text('\n'.join(smoke_lines)+'\n')
    median = statistics.median(t['metrics']['balanced_accuracy'] for t in trials)
    original_median = statistics.median(float(r['balanced_accuracy']) for r in originals.values())
    source_files = ['src/experiments.py','src/integer_perceptron.py','src/dataset.py',
                    'data/digits_0_1_4x4.csv','data/split_manifest.json','data/metadata.json',
                    'results/seed_results.csv','results/rtl_golden_vectors.json','results/versions.json']
    manifest = dict(format_version=3, source_root='.. (relative to this manifest in golden_vectors/)',
                    source_sha256={p:sha(ROOT/p) for p in source_files},
                    generation_versions={p:importlib.metadata.version(p) for p in ['numpy','scipy','scikit-learn']},
                    python_version=platform.python_version(), original_versions=json.loads((ROOT/'results/versions.json').read_text()),
                    preprocessing=metadata, rng='numpy.default_rng / PCG64; original unsorted training array; continuous shuffle generator across epochs',
                    files=[dict(name=full.name, seeds=list(range(30)), records=len(lines), sha256=sha(full)),
                           dict(name=smoke.name, seeds=[0], records=len(smoke_lines), sha256=sha(smoke))],
                    smoke_selection='Seed 0: first predeclared original trial, not selected by performance',
                    arithmetic_differences=[],
                    protocol_notes=['RESET payload is all zero, including prediction; it is not an inference at zero score.',
                                    'Python uses exact unbounded integer sums; all RTL partial and final sums fit signed 10 bits.',
                                    'Original study swept 60 epochs; headline is predeclared epoch 20. Export stops at that checkpoint.',
                                    'Read-only intermediate epoch evaluations are omitted; all 800 training presentations are unchanged.',
                                    'Old synthetic boundary traces requiring arbitrary initial states are excluded from this real-data regression.',
                                    'No RTL simulation or cycle/latency verification is performed by these scripts.'],
                    trials=trials, summary=dict(trials=30, training_transactions=24000, evaluation_transactions=9600,
                    median_accuracy=statistics.median(t['metrics']['accuracy'] for t in trials),
                    median_balanced_accuracy=median, original_median_balanced_accuracy=original_median,
                    difference=median-original_median, mean_balanced_accuracy=statistics.mean(t['metrics']['balanced_accuracy'] for t in trials)))
    (output/'golden_vector_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    with (output/'trial_metrics.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(summary[0])); writer.writeheader(); writer.writerows(summary)
    report = ['# Original-trial RTL vectors', '',
              f'All 30 original trials reproduced. Median balanced accuracy: **{median:.10%}** '
              f'(original {original_median:.10%}; difference {median-original_median:.10%}).', '',
              f'Full regression: {len(lines):,} records. Seed-0 smoke: {len(smoke_lines):,} records. Counts include resets and sentinel; both are below 65,536.', '',
              '| Seed | Correct / 320 | Accuracy | Balanced accuracy |', '|---:|---:|---:|---:|']
    for t in trials:
        m=t['metrics']; report.append(f"| {t['seed']} | {320-m['failures']} | {m['accuracy']:.6%} | {m['balanced_accuracy']:.6%} |")
    report += ['', 'Arithmetic differences: none. '+ ' '.join(manifest['protocol_notes']), '',
               'Source-disjoint trials can share compressed patterns. The manifest retains overlap counts, every source ID and all epoch orders. No samples were filtered or tuned.', '',
               'These files establish an independently checked Python reference. Actual RTL equivalence remains to be established by running the hardware testbench.']
    (output/'vector_summary.md').write_text('\n'.join(report)+'\n')
    print(json.dumps(manifest['summary'],indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'golden_vectors')
    export(parser.parse_args().output)
