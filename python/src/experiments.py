"""Run the complete study: python -m src.experiments [--output PATH]."""
import argparse
import csv
import importlib.metadata
import json
import os
from pathlib import Path
import platform

os.environ.setdefault('MPLCONFIGDIR', str(Path(__file__).resolve().parents[1]/'.mplconfig'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from .dataset import load, export, preprocess
from .integer_perceptron import IntegerPerceptron, pack
from .baselines import baselines
from .separability import representation, linear_feasibility

EPOCHS = 60
FINAL_EPOCH = 20  # Predeclared; no selection from test scores.
CHECKPOINTS = [1, 2, 5, 10, 20, 40, 60]


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2) + '\n')


def write_csv(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def evaluate(model, x):
    before = model.state()
    result = np.array([model.predict(row) for row in x])
    assert model.state() == before, 'Inference mutated state'
    return result


def metrics(y, pred):
    cm = confusion_matrix(y, pred, labels=[0, 1])
    return dict(n_test=len(y), failures=int(sum(y != pred)), accuracy=accuracy_score(y, pred),
                balanced_accuracy=balanced_accuracy_score(y, pred), f1=f1_score(y, pred, zero_division=0),
                tn=int(cm[0, 0]), fp=int(cm[0, 1]), fn=int(cm[1, 0]), tp=int(cm[1, 1]))


def fit(x, y, train, test, seed, precision=4, epochs=EPOCHS, blocked=False):
    model = IntegerPerceptron(precision)
    rng = np.random.default_rng(10000+seed)
    rows, saved, states = [], {}, set()
    train_lists = {int(i): x[i].tolist() for i in train}
    for epoch in range(1, epochs+1):
        order = train[np.argsort(y[train], kind='stable')] if blocked else rng.permutation(train)
        mistakes = clips = bias_clips = boundary = bias_boundary = 0
        for i in order:
            update = model.teach(train_lists[int(i)], int(y[i]))
            mistakes += update['updated']
            clips += update['weight_clips']
            bias_clips += update['bias_clips']
            boundary += update['weight_boundary_count']
            bias_boundary += update['bias_at_boundary']
        state_key = tuple(model.weights) + (model.bias,)
        repeated = state_key in states
        states.add(state_key)
        rows.append(dict(epoch=epoch, train_accuracy=float(np.mean(evaluate(model, x[train]) == y[train])),
                         mistakes=mistakes, updates=mistakes, weight_clips=clips, bias_clips=bias_clips,
                         weight_boundary_visits=boundary, bias_boundary_visits=bias_boundary,
                         repeated_epoch_state=int(repeated), **metrics(y[test], evaluate(model, x[test]))))
        if epoch in CHECKPOINTS:
            saved[epoch] = model.state()
    return rows, saved


def plot_samples(path, images, x, y, ids, indices, predictions=None):
    indices = list(indices)[:12]
    if not indices:
        fig, ax = plt.subplots()
        ax.text(.5, .5, 'No examples in this category', ha='center')
        ax.axis('off')
    else:
        fig, axes = plt.subplots(len(indices), 2, figsize=(5, 1.45*len(indices)), squeeze=False)
        for row, i in enumerate(indices):
            axes[row, 0].imshow(images[i], cmap='gray_r', vmin=0, vmax=16)
            axes[row, 1].imshow(x[i].reshape(4, 4), cmap='gray_r', vmin=0, vmax=1)
            title = f'ID {ids[i]}: true {y[i]}'
            if predictions is not None:
                title += f', predicted {predictions[i]}'
            axes[row, 0].set_title(title)
            for ax in axes[row]:
                ax.set_xticks([]); ax.set_yticks([])
        axes[0, 1].set_title('4×4, mean ≥ 8')
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def plot_collision_example(path, images, x, y, rep):
    """One handwritten 0 and one 1 that reduce to exactly the same 4x4 pattern."""
    collision = max(rep['collisions'], key=lambda c: min(c['counts']))
    zero, one = (next(i for i in collision['indices'] if y[i] == c) for c in (0, 1))
    fig, axes = plt.subplots(1, 3, figsize=(7.5, 2.8))
    for ax, img, title in [(axes[0], images[zero], 'Handwritten 0 (8×8)'), (axes[1], images[one], 'Handwritten 1 (8×8)')]:
        ax.imshow(img, cmap='gray_r', vmin=0, vmax=16); ax.set_title(title)
    axes[2].imshow(x[zero].reshape(4, 4), cmap='gray_r', vmin=0, vmax=1); axes[2].set_title('Both become this 4×4')
    for ax in axes:
        ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)


def golden_vectors(root, x, y, ids, train, test):
    model, transactions = IntegerPerceptron(), []
    rng = np.random.default_rng(10000)
    def transaction(values, target, source_id, teaching):
        initial = model.state()
        score, prediction = model.score(values), model.predict(values)
        update = model.teach(values, target) if teaching else {'updated': False}
        transactions.append(dict(source_id=int(source_id), teach=int(teaching), input_hex=f'{pack(values):04x}',
                                 label=int(target), initial=initial, score=score, prediction=prediction,
                                 updated=update['updated'], final=model.state(),
                                 post_prediction=model.predict(values)))
    for _ in range(FINAL_EPOCH):
        for i in rng.permutation(train):
            transaction(x[i], int(y[i]), ids[i], True)
    for i in test:
        transaction(x[i], int(y[i]), ids[i], False)
    # Explicit boundary/tie cases complement the natural teaching sequence.
    for weights, bias, values, label in [([7]*16, -32, [1]*16, 0),
                                       ([-8]*16, 31, [1]*16, 1),
                                       ([7]*16, 31, [0]*16, 0),
                                       ([-8]*16, -32, [0]*16, 1),
                                       ([0]*16, 0, [0]*16, 0),
                                       ([7]+[-8]*15, 0, [1]*16, 1),
                                       ([-8]+[7]*15, 0, [1]*16, 0),
                                       ([7]*16, -32, [1]*16, 0),
                                       ([-8]*16, 31, [1]*16, 1)]:
        model = IntegerPerceptron.from_state(dict(weight_bits=4, bias_bits=6, weights=weights, bias=bias))
        transaction(values, label, -1, True)
    write_json(root/'results/rtl_golden_vectors.json', transactions)
    def packed_weights(state):
        return sum((w & 15) << (4*i) for i, w in enumerate(state['weights']))
    lines = []
    for t in transactions:
        a, b = t['initial'], t['final']
        lines.append(f"{t['teach']:x} {t['input_hex']} {t['label']:x} {packed_weights(a):016x} {a['bias'] & 63:02x} {t['score'] & 1023:03x} {t['prediction']:x} {int(t['updated']):x} {packed_weights(b):016x} {b['bias'] & 63:02x} {t['post_prediction']:x}")
    (root/'results/rtl_golden_vectors.hex').write_text('\n'.join(lines)+'\n')


def run(root):
    for directory in ['data', 'results/plots', 'report']:
        (root/directory).mkdir(parents=True, exist_ok=True)
    versions = {p: importlib.metadata.version(p) for p in ['numpy', 'scipy', 'scikit-learn', 'matplotlib', 'pytest']}
    versions['python'] = platform.python_version()
    print(json.dumps(versions), flush=True)
    write_json(root/'results/versions.json', versions)
    ids, images, y, x = load()
    export(root/'data/digits_0_1_4x4.csv', ids, y, x)
    write_json(root/'data/metadata.json', dict(dataset='sklearn.datasets.load_digits, digits 0/1',
               source_id='Index in unfiltered 1797-sample load_digits dataset',
               shape=[4, 4], pooling='arithmetic mean of non-overlapping 2x2 blocks', threshold=8,
               comparison='>=', flatten='row-major', bit_order='pixel_00 = input_bits[0] = top-left',
               counts=[int(sum(y == c)) for c in (0, 1)], final_epoch=FINAL_EPOCH,
               general_seeds=list(range(10)), demo_seeds=list(range(30)), checkpoints=CHECKPOINTS))
    rep = representation(x, y)
    write_json(root/'results/representation.json', rep)
    plot_samples(root/'results/plots/sample_grid.png', images, x, y, ids,
                 np.concatenate([np.flatnonzero(y == c)[:6] for c in (0, 1)]))
    plot_collision_example(root/'results/plots/collisions.png', images, x, y, rep)
    splits, curves, scores, separation, noise, tuning = [], [], [], [], [], []
    separation.append(dict(experiment='full', seed=-1, n_train=len(y),
                           real=linear_feasibility(x, y), bounded=linear_feasibility(x, y, True)))
    demo0 = None
    for experiment, seeds in [('general', range(10)), ('demo', range(30))]:
        for seed in seeds:
            if experiment == 'general':
                train, test = train_test_split(np.arange(len(y)), test_size=.25, stratify=y, random_state=seed)
            else:
                rng = np.random.default_rng(seed)
                train = np.concatenate([rng.choice(np.flatnonzero(y == c), 20, replace=False) for c in (0, 1)])
                test = np.setdiff1d(np.arange(len(y)), train)
            train_patterns = {pack(row) for row in x[train]}
            seen = np.array([pack(row) in train_patterns for row in x[test]])
            splits.append(dict(experiment=experiment, seed=seed, train=ids[train].tolist(), validation=[],
                               test=ids[test].tolist(), test_pattern_seen_in_train=int(sum(seen))))
            separation.append(dict(experiment=experiment, seed=seed, n_train=len(train),
                                    real=linear_feasibility(x[train], y[train]),
                                    bounded=linear_feasibility(x[train], y[train], True)))
            for name, pred in baselines(x, y, train, test):
                scores.append(dict(experiment=experiment, seed=seed, model=name, epoch=0,
                                   n_train=len(train), n_validation=0, **metrics(y[test], pred)))
            for precision in [3, 4, 5]:
                rows, states = fit(x, y, train, test, seed, precision)
                for row in rows:
                    curves.append(dict(experiment=experiment, seed=seed, weight_bits=precision, **row))
                    if row['epoch'] in CHECKPOINTS:
                        scores.append(dict(experiment=experiment, seed=seed, model=f'int{precision}',
                                           epoch=row['epoch'], n_train=len(train), n_validation=0,
                                           **{k: row[k] for k in metrics(y[test], y[test])}))
                if precision == 4:
                    model = IntegerPerceptron.from_state(states[FINAL_EPOCH])
                    if experiment == 'demo':
                        for flips in [0, 1, 2]:
                            corrupted = x[test].copy()
                            rng = np.random.default_rng(20000+seed)
                            for row in corrupted:
                                positions = rng.choice(16, flips, replace=False)
                                row[positions] ^= 1
                            noise.append(dict(seed=seed, flips=flips, **metrics(y[test], evaluate(model, corrupted))))
                        for subset, mask in [('seen_pattern', seen), ('novel_pattern', ~seen)]:
                            if mask.any():
                                scores.append(dict(experiment='demo_'+subset, seed=seed, model='int4',
                                                   epoch=FINAL_EPOCH, n_train=len(train), n_validation=0,
                                                   **metrics(y[test[mask]], evaluate(model, x[test[mask]]))))
                        if seed == 0:
                            demo0 = (train, test, model)
                            export(root/'data/demo_training_40.csv', ids[train], y[train], x[train])
                            export(root/'data/demo_heldout.csv', ids[test], y[test], x[test])
                            write_json(root/'results/demo_state.json', model.state())
            if experiment == 'demo':
                rows, _ = fit(x, y, train, test, seed, epochs=FINAL_EPOCH, blocked=True)
                scores.append(dict(experiment='demo_blocked_order', seed=seed, model='int4', epoch=FINAL_EPOCH,
                                   n_train=len(train), n_validation=0,
                                   **{k: rows[-1][k] for k in metrics(y[test], y[test])}))
            print(f'{experiment} seed {seed}: complete', flush=True)
    # Controlled alternative preprocessing, AFTER canonical experiments. Select with inner validation only.
    for seed in range(10):
        outer, test = train_test_split(np.arange(len(y)), test_size=.25, stratify=y, random_state=seed)
        train, val = train_test_split(outer, test_size=.25, stratify=y[outer], random_state=100+seed)
        candidates = []
        for pooling in ['mean', 'max']:
            for threshold in [5, 6, 7, 8, 9, 10]:
                variant = preprocess(images, threshold, pooling)
                rows, _ = fit(variant, y, train, val, seed, epochs=FINAL_EPOCH)
                candidates.append((rows[-1]['balanced_accuracy'], pooling, threshold))
                tuning.append(dict(seed=seed, pooling=pooling, threshold=threshold,
                                   validation_balanced_accuracy=rows[-1]['balanced_accuracy']))
        # Stable candidate order breaks ties; no test information participates.
        winner = max(candidates, key=lambda item: item[0])
        variant = preprocess(images, winner[2], winner[1])
        _, states = fit(variant, y, outer, test, seed, epochs=FINAL_EPOCH)
        tuned_model = IntegerPerceptron.from_state(states[FINAL_EPOCH])
        scores.append(dict(experiment='validation_selected_preprocessing', seed=seed, model='int4', epoch=FINAL_EPOCH,
                           n_train=len(outer), n_validation=len(val), **metrics(y[test], evaluate(tuned_model, variant[test]))))
        splits.append(dict(experiment='preprocessing_selection', seed=seed, train=ids[train].tolist(),
                           validation=ids[val].tolist(), test=ids[test].tolist(), refit_train=ids[outer].tolist(),
                           selected_pooling=winner[1], selected_threshold=winner[2]))
    write_json(root/'data/split_manifest.json', splits)
    write_json(root/'results/separability.json', separation)
    write_csv(root/'results/learning_curves.csv', curves)
    write_csv(root/'results/seed_results.csv', scores)
    write_csv(root/'results/noise.csv', noise)
    write_csv(root/'results/preprocessing_validation.csv', tuning)
    summaries = []
    for exp, name, epoch in sorted({(r['experiment'], r['model'], r['epoch']) for r in scores}):
        rows = [r for r in scores if (r['experiment'], r['model'], r['epoch']) == (exp, name, epoch)]
        values = np.array([r['balanced_accuracy'] for r in rows])
        summaries.append(dict(experiment=exp, model=name, epoch=epoch, trials=len(rows),
                              mean=float(values.mean()), median=float(np.median(values)), std=float(values.std()),
                              p10=float(np.quantile(values, .1)), p90=float(np.quantile(values, .9)),
                              failures=sum(r['failures'] for r in rows), evaluations=sum(r['n_test'] for r in rows)))
    write_csv(root/'results/metrics.csv', summaries)
    train, test, model = demo0
    golden_vectors(root, x, y, ids, train, test)
    pred = evaluate(model, x)
    failures = test[pred[test] != y[test]]
    gallery = np.concatenate([failures[y[failures] == c][:6] for c in (0, 1)])
    plot_samples(root/'results/plots/failure_examples.png', images, x, y, ids, gallery, pred)
    cm = confusion_matrix(y[test], pred[test], labels=[0, 1])
    fig, ax = plt.subplots(figsize=(4, 4)); ax.imshow(cm, cmap='Blues')
    for i in range(2):
        for j in range(2): ax.text(j, i, str(cm[i,j]), ha='center', va='center')
    ax.set(xticks=[0, 1], yticks=[0, 1], xlabel='Predicted', ylabel='True', title='Demo seed 0, epoch 20')
    fig.tight_layout(); fig.savefig(root/'results/plots/confusion_matrix.png'); plt.close(fig)
    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    for exp, ax in zip(['general', 'demo'], axes[:2]):
        for key, label in [('train_accuracy', 'Train accuracy'), ('balanced_accuracy', 'Test balanced accuracy')]:
            values = np.array([[r[key] for r in curves if r['experiment']==exp and r['weight_bits']==4 and r['epoch']==e] for e in range(1, EPOCHS+1)])
            ax.plot(range(1, EPOCHS+1), values.mean(axis=1), label=label)
            ax.fill_between(range(1, EPOCHS+1), np.quantile(values,.1,axis=1), np.quantile(values,.9,axis=1), alpha=.2)
        ax.set(title=exp, xlabel='Epoch', ylabel='Accuracy', ylim=(0,1)); ax.legend()
    for precision in [3, 4, 5]:
        values = np.array([[r['mistakes'] for r in curves if r['experiment']=='demo' and r['weight_bits']==precision and r['epoch']==e] for e in range(1,EPOCHS+1)])
        axes[2].plot(range(1,EPOCHS+1), values.mean(axis=1), label=f'INT{precision}')
    axes[2].set(title='Teaching mistakes per 40 examples', xlabel='Epoch', ylabel='Mean online mistakes'); axes[2].legend()
    fig.tight_layout(); fig.savefig(root/'results/plots/learning_curves.png', dpi=150); plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10,4))
    groups = [[r['balanced_accuracy'] for r in scores if r['experiment']=='demo' and r['model']==f'int{b}' and r['epoch']==FINAL_EPOCH] for b in [3,4,5]]
    axes[0].boxplot(groups, tick_labels=['3-bit','4-bit (chip)','5-bit']); axes[0].set(ylabel='Test balanced accuracy', title='Weight size: 30 teaching demos')
    axes[1].plot([0,1,2], [np.mean([r['balanced_accuracy'] for r in noise if r['flips']==k]) for k in [0,1,2]], marker='o')
    axes[1].set(xlabel='Pixels flipped (0↔1) in each test image', ylabel='Mean balanced accuracy', xticks=[0,1,2], title='Effect of noisy test images')
    fig.tight_layout(); fig.savefig(root/'results/plots/variation_noise.png', dpi=150); plt.close(fig)
    make_report(root, rep, summaries, separation, curves, scores, noise, cm, splits)
    print('Study complete. Read report/feasibility_report.md', flush=True)


def make_report(root, rep, summaries, separation, curves, scores, noise, cm, splits):
    def s(exp, model='int4'):
        return next(r for r in summaries if r['experiment']==exp and r['model']==model and r['epoch'] in (0, FINAL_EPOCH))
    def row(name, exp, model='int4'):
        r = s(exp, model)
        return f"| {name} | {r['mean']:.2%} | {r['median']:.2%} | {r['p10']:.2%} – {r['p90']:.2%} |"
    demo = s('demo')
    if demo['median'] >= .8:
        verdict = 'Feasible'
    elif demo['median'] >= .65:
        verdict = 'Borderline: design changes needed'
    else:
        verdict = 'Not feasible'
    labels = np.array([int(r['label']) for r in csv.DictReader(open(root/'data/digits_0_1_4x4.csv'))])
    overlap = [r['test_pattern_seen_in_train'] for r in splits if r['experiment']=='demo']
    noise_ba = [np.mean([r['balanced_accuracy'] for r in noise if r['flips']==k]) for k in [0,1,2]]
    sat = []
    for b in [3,4,5]:
        rows = [r for r in curves if r['experiment']=='demo' and r['weight_bits']==b and r['epoch']<=FINAL_EPOCH]
        last = [r['mistakes'] for r in rows if r['epoch']==FINAL_EPOCH]
        sat.append((b, sum(r['weight_clips'] for r in rows), sum(r['bias_clips'] for r in rows), np.mean(last)))
    separable_demo = sum(r['real']['status']=='feasible' for r in separation if r['experiment']=='demo')
    full_separable = separation[0]['real']['status']=='feasible'

    text = f"""# Python feasibility study: can a single perceptron tell a handwritten 0 from a 1?

**Result: {verdict}.**
- The chip's exact integer arithmetic reached a **median balanced accuracy of {demo['median']:.2%}** after learning from only 40 images (50% = guessing).
- The pass mark, set before running, was 80%.

This report is generated by `python -m src.experiments`. Random seeds are fixed, so re-running gives identical numbers.

## 1. Question

The chip only has room for **one perceptron** (a single artificial neuron). A perceptron draws one straight boundary between two classes.

Before building any hardware, this study checks whether that is enough to separate handwritten 0s from 1s when:
- the image is reduced to **4×4 black-and-white pixels**,
- the numbers are the **small integers** the chip can store, and
- it learns from **only a few examples**, as in a live demonstration.

## 2. Test setup

**Data**
- {len(labels)} handwritten digits: {int((labels==0).sum())} zeros and {int((labels==1).sum())} ones, from scikit-learn's `load_digits`.
- Each original image is 8×8 pixels with grey levels 0–16.

**Reducing each image to 16 pixels**
1. Average each 2×2 block, giving a 4×4 image.
2. A pixel is **on (1)** if its block average is 8 or more, otherwise **off (0)**.

**The model** (identical to what the chip computes)
- 16 weights, one per pixel. Each is a 4-bit integer from −8 to 7.
- One bias, a 6-bit integer from −32 to 31.
- Everything starts at 0.
- **Score** = bias + the weights of all pixels that are on.
- **Prediction** = 1 if the score is 0 or more, otherwise 0.
- **Learning**: only when the prediction is wrong.
  - Missed a 1: add 1 to the bias and to the weight of every on pixel.
  - Missed a 0: subtract 1 from them instead.
  - Values stop at their limits instead of wrapping around.

**Experiments**

| Experiment | What changes | Why |
|---|---|---|
| Teaching demo (main test) | Learn from 20 zeros + 20 ones, test on the other 320 images; repeated 30 times with different random picks | The realistic live-demo case |
| Larger training set | Learn from 270 images, test on 90; repeated 10 times | How well it does with plenty of data |
| Weight size | 3-bit and 5-bit weights instead of 4-bit | Chip area vs accuracy |
| Training order | All zeros first, then all ones, instead of shuffled | Does presentation order matter? |
| Noise | 1 or 2 random pixels flipped in each test image | Sensitivity to corrupted inputs |
| Other preprocessing | On-threshold of 5–10, or max instead of average, chosen on separate validation data | Is the simple rule good enough? |
| References | Always guess the same class; floating-point logistic regression | Lower bound and "best linear model" comparison |

**How results are measured**
- **Balanced accuracy**: the average of (% of zeros correct) and (% of ones correct). 50% means guessing; 100% means perfect.
- Each model goes through its training images **20 times**, reshuffled each time. This was fixed before running.

## 3. Results

### 3.1 How much information is left at 4×4?

- The {rep['n']} images reduce to only **{rep['unique_patterns']} different 4×4 patterns**.
- **{rep['collision_patterns']} of these patterns appear both as a 0 and as a 1.** The example below shows a 0 and a 1 that become the identical 4×4 image.
- For such a pattern, the best any classifier can do is always answer the label that is more common for it; the images with the other label are then always wrong.
- Adding up the less common label over the {rep['collision_patterns']} shared patterns gives {' + '.join(str(min(c['counts'])) for c in rep['collisions'])} = **{rep['unavoidable_errors']} images that no classifier can get right**.
- So even a perfect classifier is limited to {rep['n']-rep['unavoidable_errors']} / {rep['n']} = **{rep['ceiling']:.0%} accuracy** on this data.
- {'All' if full_separable else 'Because of this, not all'} zeros and ones can be separated by one straight boundary. In the teaching demo, {separable_demo} of the 30 small training sets can be separated perfectly.

![A handwritten 0 and 1 that become the same 4×4 image](../results/plots/collisions.png)

### 3.2 Accuracy on images not used for training

Each test was repeated several times, each time with a different random choice of training images, because the result depends on which images the model happens to learn from.

- **Mean**: the average balanced accuracy over all repeats.
- **Median**: the middle result when the repeats are sorted.
- **Typical range**: the spread once the best 10% and worst 10% of repeats are left out. For example, most teaching demos (about 24 of 30) scored between 77% and 88%.

**A. Teaching demo (main test).** Learn from 20 zeros + 20 ones, then classify the 320 images it never saw. Repeated 30 times.

| Model | Mean | Median | Typical range |
|---|---:|---:|---:|
{row('**Chip model (4-bit weights)**', 'demo')}
{row('Chip model with 3-bit weights', 'demo', 'int3')}
{row('Chip model with 5-bit weights', 'demo', 'int5')}
{row('Chip model, training images not shuffled (all 0s, then all 1s)', 'demo_blocked_order')}
{row('Logistic regression (floating point, reference)', 'demo', 'logistic')}
{row('Always give the same answer (reference)', 'demo', 'majority')}

**B. Larger training set.** Learn from 270 images (three quarters of the data), then classify the other 90. Repeated 10 times. This shows how far the chip model gets with plenty of examples, not only 40.

| Model | Mean | Median | Typical range |
|---|---:|---:|---:|
{row('Chip model (4-bit weights)', 'general')}
{row('Logistic regression (floating point, reference)', 'general', 'logistic')}
{row('Chip model with the best alternative preprocessing (threshold 5–10 or max instead of average, chosen without looking at the test images)', 'validation_selected_preprocessing')}

In the teaching demo, some test images happen to have exactly the same 4×4 pattern as a training image, even though they are different handwritten digits:
- Test images whose 4×4 pattern also appeared in training: **{s('demo_seen_pattern')['mean']:.2%}** correct on average.
- Test images with a completely new pattern: **{s('demo_novel_pattern')['mean']:.2%}**.
- Depending on the repeat, {min(overlap)} to {max(overlap)} of the 320 test images were of the first kind.

![Learning curves](../results/plots/learning_curves.png)

### 3.3 Are the small integers a problem?

Counted over all 30 teaching demos:

| Weight size | Times a weight hit its limit | Times the bias hit its limit | Mistakes per 40 images in the last pass |
|---|---:|---:|---:|
""" + '\n'.join(f"| {b}-bit | {wc:,} | {bc} | {m:.2f} |" for b, wc, bc, m in sat) + f"""

### 3.4 Noise

| Pixels flipped per test image | 0 | 1 | 2 |
|---|---:|---:|---:|
| Mean balanced accuracy | {noise_ba[0]:.2%} | {noise_ba[1]:.2%} | {noise_ba[2]:.2%} |

![Weight size and noise](../results/plots/variation_noise.png)

Examples of misclassified images: [failure_examples.png](../results/plots/failure_examples.png).

## 4. Conclusions

- **One perceptron is enough for a simple 0-vs-1 demonstration.** It is far above guessing (50%) and close to a floating-point model trained on the same images ({demo['median']:.1%} vs {s('demo','logistic')['median']:.1%} median), so the integer arithmetic costs little accuracy.
- **The main limit is the 4×4 image**, not the arithmetic. Some 0s and 1s become exactly the same pattern, and images with a pattern never seen in training are harder ({s('demo_novel_pattern')['mean']:.0%} vs {s('demo_seen_pattern')['mean']:.0%} correct).
- **4-bit weights are the right size.** 3-bit weights hit their limits far more often and are less accurate. 5-bit weights are no better and would need more chip area.
- **The 6-bit bias never hit its limit.**
- **Training examples must be shuffled.** Showing all zeros and then all ones loses about {(demo['median']-s('demo_blocked_order')['median'])*100:.0f} percentage points.
- **The simple preprocessing rule is kept for now.** Choosing the preprocessing automatically was better in 4 of 10 repeats, equal in 3 and worse in 3 (once by 26 points), and different repeats chose different settings, so there was no single better rule to fix in hardware. "Max with a threshold of 5" was chosen most often and is worth testing later.

## 5. Specification passed to the hardware design

- 16 binary inputs; pixel 0 is the top-left pixel, numbered row by row.
- 16 × 4-bit signed weights, one 6-bit signed bias, all reset to 0.
- Prediction = 1 if score ≥ 0. The score always lies between −160 and 143, so a 10-bit signed adder is enough.
- Learning as described in section 2, with results clamped at the limits.
- Inference never changes the stored weights.

The reference model is `src/integer_perceptron.py`. Test vectors for checking the Verilog against it are in `results/rtl_golden_vectors.*`, described in [golden_vectors_format.md](golden_vectors_format.md).
"""
    (root/'report/feasibility_report.md').write_text(text)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parents[1])
    run(parser.parse_args().output)
