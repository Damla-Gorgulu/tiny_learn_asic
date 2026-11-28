"""Independent standard-library-only decoder and scalar reference; no generator/model imports.

python src/validate_rtl_vectors.py --manifest golden_vectors/golden_vector_manifest.json
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import statistics

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def signed(value, width):
    return value - (1 << width) if value >= (1 << (width-1)) else value


def validate(manifest_path, source_root=ROOT):
    manifest = json.loads(manifest_path.read_text())
    for name, expected in manifest['source_sha256'].items():
        require(hashlib.sha256((source_root/name).read_bytes()).hexdigest()==expected, f'Source changed: {name}')
    with (source_root/'data/digits_0_1_4x4.csv').open() as f:
        samples = {int(r['source_id']): (int(r['label']), [int(r[f'pixel_{j:02}']) for j in range(16)]) for r in csv.DictReader(f)}
    original_splits=json.loads((source_root/'data/split_manifest.json').read_text())
    with (source_root/'results/seed_results.csv').open() as f:
        original_metrics={int(r['seed']):r for r in csv.DictReader(f) if r['experiment']=='demo' and r['model']=='int4' and int(r['epoch'])==20}
    reports=[]
    for file_info in manifest['files']:
        path = manifest_path.parent/file_info['name']
        raw = path.read_bytes()
        require(hashlib.sha256(raw).hexdigest()==file_info['sha256'], f'{path}: SHA256 mismatch')
        lines=raw.decode('ascii').splitlines()
        require(len(lines)==file_info['records'] and len(lines)<65536, f'{path}: invalid record count')
        require(all(re.fullmatch('[0-9a-fA-F]{32}',line) for line in lines), f'{path}: invalid record syntax')
        require(lines[-1].lower()=='f'*32, f'{path}: missing sentinel')
        require(all(line.lower()!='f'*32 for line in lines[:-1]), f'{path}: early sentinel')
        position=0
        checked=[]
        for seed in file_info['seeds']:
            trial=next(t for t in manifest['trials'] if t['seed']==seed)
            original=next(s for s in original_splits if s['experiment']=='demo' and s['seed']==seed)
            train, test = trial['train_source_ids'], trial['test_source_ids']
            require(train==original['train'] and test==original['test'], f'Seed {seed}: split mismatch')
            require(len(train)==len(set(train))==40 and len(test)==len(set(test))==320, 'Invalid source counts')
            require(not set(train)&set(test) and set(train)|set(test)==set(samples), 'Source leakage or missing sources')
            require([sum(samples[i][0]==c for i in train) for c in (0,1)]==[20,20], 'Unbalanced teaching set')
            require(trial['epochs']==len(trial['epoch_training_source_ids'])==20, 'Wrong epoch count')
            for order in trial['epoch_training_source_ids']:
                require(sorted(order)==sorted(train), 'Epoch is not a permutation of original training sources')
            require(int(lines[position],16)==2<<99, f'Line {position+1}: RESET payload must be zero')
            if file_info['name']=='golden_vectors.mem':
                require(trial['reset_line']==position+1 and trial['train_start_line']==position+2, 'Wrong manifest offsets')
                require(trial['test_start_line']==position+802 and trial['last_line']==position+1121, 'Wrong manifest offsets')
            position+=1
            weights=[0]*16
            bias=0
            updates=0
            cm=[[0,0],[0,0]]
            ordered=[(1,i) for epoch in trial['epoch_training_source_ids'] for i in epoch]+[(0,i) for i in test]
            require(trial['training_transactions']==800 and trial['evaluation_transactions']==320, 'Wrong transaction counts')
            for expected_op,source_id in ordered:
                context=f'{path.name}: line {position+1}, seed {seed}, source {source_id}'
                require(position<len(lines)-1, context+': premature end')
                record=int(lines[position],16)
                position+=1
                # Decode fields independently of the exporter's packing function.
                require(record >> 101 == 0, context+': nonzero padding')
                op=(record >> 99)&3
                label=(record >> 98)&1
                image=(record >> 82)&65535
                actual_score=signed((record >> 72)&1023,10)
                actual_prediction=(record >> 71)&1
                actual_update=(record >> 70)&1
                actual_bias=signed((record >> 64)&63,6)
                actual_weights=[signed((record >> (4*i))&15,4) for i in range(16)]
                require(op==expected_op, context+': wrong operation or ordering')
                source_label,pixels=samples[source_id]
                require(label==source_label, context+': label mismatch')
                require([(image >> i)&1 for i in range(16)]==pixels, context+': image/source/order mismatch')
                # Serial integer accumulation with a bound check at every step.
                score=bias
                for index in range(16):
                    if image & (1 << index):
                        score+=weights[index]
                    require(-512<=score<=511, context+': accumulator overflow')
                prediction=0 if score<0 else 1
                update=int(op==1 and prediction!=label)
                require(actual_score==score, context+': score mismatch')
                require(actual_prediction==prediction, context+': prediction mismatch')
                require(actual_update==update, context+': update flag mismatch')
                if update:
                    step=1 if label else -1
                    for index in range(16):
                        if image & (1 << index):
                            candidate=weights[index]+step
                            weights[index]=-8 if candidate < -8 else 7 if candidate > 7 else candidate
                    candidate=bias+step
                    bias=-32 if candidate < -32 else 31 if candidate > 31 else candidate
                    updates+=1
                if op==0:
                    cm[label][prediction]+=1
                require(actual_weights==weights, context+': post-update weight mismatch')
                require(actual_bias==bias, context+': post-update bias mismatch')
            accuracy=(cm[0][0]+cm[1][1])/320
            balanced=(cm[0][0]/sum(cm[0])+cm[1][1]/sum(cm[1]))/2
            measured=dict(n_test=320, failures=cm[0][1]+cm[1][0], accuracy=accuracy,
                          balanced_accuracy=balanced, tn=cm[0][0], fp=cm[0][1], fn=cm[1][0], tp=cm[1][1],
                          f1=2*cm[1][1]/(2*cm[1][1]+cm[0][1]+cm[1][0]))
            for key,value in measured.items():
                require(abs(trial['metrics'][key]-value)<1e-14, f'Seed {seed}: manifest metric mismatch {key}')
                require(abs(float(original_metrics[seed][key])-value)<1e-14, f'Seed {seed}: original metric mismatch {key}')
            require(updates==trial['updates'], 'Update count mismatch')
            require(weights==trial['final_state']['weights'] and bias==trial['final_state']['bias'], 'Final state mismatch')
            checked.append(dict(seed=seed, **measured))
        require(position==len(lines)-1, f'{path}: extra/unaccounted records')
        reports.append(dict(file=path.name, records=len(lines), checked_transactions=sum(t['n_test']+800 for t in checked),
                            trials=checked, median_accuracy=statistics.median(t['accuracy'] for t in checked),
                            median_balanced_accuracy=statistics.median(t['balanced_accuracy'] for t in checked)))
    full=next(r for r in reports if r['file']=='golden_vectors.mem')
    require([t['seed'] for t in full['trials']]==list(range(30)), 'Original trials missing or reordered')
    require(full['median_balanced_accuracy']==manifest['summary']['median_balanced_accuracy'], 'Median mismatch')
    require(manifest['summary']['difference']==0, 'Original median differs')
    return dict(status='PASS', validator='Independent standard-library scalar implementation; no model/exporter imports',
                rtl_simulation_performed=False, files=reports)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,default=ROOT/'golden_vectors/golden_vector_manifest.json')
    parser.add_argument('--source-root',type=Path,default=ROOT)
    parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    result=validate(args.manifest,args.source_root)
    if args.report:
        args.report.write_text(json.dumps(result,indent=2)+'\n')
    for file in result['files']:
        print(f"PASS {file['file']}: {file['records']} records, {len(file['trials'])} trials, median balanced accuracy {file['median_balanced_accuracy']:.10%}")
