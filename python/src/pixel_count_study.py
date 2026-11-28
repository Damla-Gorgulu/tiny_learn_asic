"""Separate baseline study. Run: python -m src.pixel_count_study."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
from collections import Counter
import platform
import importlib.metadata

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.mplconfig'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import wilcoxon
from sklearn.datasets import load_digits
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from .dataset import load, preprocess
from .integer_perceptron import IntegerPerceptron
from .validate_rtl_vectors import validate

METHODS=['TinyLearn','Threshold','OnlineCount','Always0','Always1']
PERMUTATION_SEED=43000
BOOTSTRAP_SEED=44000
BOOTSTRAPS=20000


def write_csv(path, rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)


def dump(path,obj): path.write_text(json.dumps(obj,indent=2)+'\n')


def metric(y,pred):
    cm=confusion_matrix(y,pred,labels=[0,1])
    p,r,_,_=precision_recall_fscore_support(y,pred,labels=[0,1],zero_division=0)
    both=all(np.any(y==c) for c in (0,1))
    return dict(n=len(y), n0=int(sum(y==0)),n1=int(sum(y==1)),
                accuracy=float(np.mean(y==pred)), balanced_accuracy=float(r.mean()) if both else None,
                precision0=float(p[0]),recall0=float(r[0]),precision1=float(p[1]),recall1=float(r[1]),
                tn=int(cm[0,0]),fp=int(cm[0,1]),fn=int(cm[1,0]),tp=int(cm[1,1]))


def threshold_predict(counts,threshold,direction):
    return (counts<=threshold if direction=='<=' else counts>=threshold).astype(int)


def select_threshold(counts,y):
    # First maximum wins: prefer <=, then lowest integer threshold within direction.
    candidates=[]
    for direction in ['<=','>=']:
        for threshold in range(-1,17):
            score=metric(y,threshold_predict(counts,threshold,direction))['balanced_accuracy']
            candidates.append(dict(direction=direction,threshold=threshold,train_balanced_accuracy=score))
    return max(candidates,key=lambda row:row['train_balanced_accuracy']),candidates


class OnlineCount:
    """Predeclared INT4 a / INT6 b, eta=1, delta times feature, independent saturation."""
    def __init__(self): self.a=0; self.b=0; self.updates=0; self.a_clips=0; self.b_clips=0
    def predict(self,counts): return (self.a*np.asarray(counts,dtype=int)+self.b>=0).astype(int)
    def teach(self,count,label):
        count,label=int(count),int(label)
        delta=label-int(self.a*count+self.b>=0)
        if delta:
            a,b=self.a+delta*count,self.b+delta
            self.a_clips+=int(not -8<=a<=7); self.b_clips+=int(not -32<=b<=31)
            self.a=max(-8,min(7,a)); self.b=max(-32,min(31,b)); self.updates+=1


def aggregate(rows):
    result=[]
    for method in METHODS:
        a=np.array([r['balanced_accuracy'] for r in rows if r['method']==method])
        result.append(dict(method=method,trials=len(a),median=float(np.median(a)),mean=float(a.mean()),
                           std=float(a.std(ddof=1)),minimum=float(a.min()),maximum=float(a.max())))
    return result


def paired(tiny,baseline,seed=BOOTSTRAP_SEED):
    differences=100*(np.asarray(tiny)-np.asarray(baseline))
    # Round floating noise before ranking; changes are far below metric resolution.
    differences=np.round(differences,12)
    rng=np.random.default_rng(seed)
    means=differences[rng.integers(0,len(differences),size=(BOOTSTRAPS,len(differences)))].mean(axis=1)
    if np.any(differences):
        test=wilcoxon(differences,zero_method='wilcox',alternative='two-sided',method='approx',correction=False)
        statistic,p=float(test.statistic),float(test.pvalue)
    else: statistic,p=0.,1.
    return dict(mean_pp=float(differences.mean()),median_pp=float(np.median(differences)),
                better=int(sum(differences>0)),worse=int(sum(differences<0)),equal=int(sum(differences==0)),
                ci95_low_pp=float(np.quantile(means,.025)),ci95_high_pp=float(np.quantile(means,.975)),
                wilcoxon_statistic=statistic,wilcoxon_p=p),differences


def run(output, exploratory=True):
    output.mkdir(parents=True,exist_ok=True); (output/'plots').mkdir(exist_ok=True)
    # Existing validator verifies every original transaction and archived metric before we use its state.
    validate(ROOT/'golden_vectors/golden_vector_manifest.json')
    protected=[p for folder in ['golden_vectors','data','report'] for p in (ROOT/folder).rglob('*') if p.is_file()]
    protected += [p for p in (ROOT/'results').iterdir() if p.is_file()]
    fingerprints={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    manifest=json.loads((ROOT/'golden_vectors/golden_vector_manifest.json').read_text())
    ids,images,y,x=load(); lookup={int(source):i for i,source in enumerate(ids)}
    counts=x.sum(axis=1).astype(int)
    rows,predictions,subsets,permutations,candidates,weights,parameters=[],[],[],[],[],[],[]
    equal_pairs=[]; overlap_rows=[]
    vector_lines=(ROOT/'golden_vectors/golden_vectors.mem').read_text().splitlines()
    for trial in manifest['trials']:
        seed=trial['seed']; train=np.array([lookup[i] for i in trial['train_source_ids']]); test=np.array([lookup[i] for i in trial['test_source_ids']])
        tiny=IntegerPerceptron.from_state(trial['final_state'])
        frozen=tiny.state(); weights.append(tiny.weights.copy())
        tiny_pred=np.array([tiny.predict(v) for v in x[test]])
        expected=np.array([(int(vector_lines[trial['test_start_line']-1+j],16)>>71)&1 for j in range(len(test))])
        assert np.array_equal(tiny_pred,expected)
        assert abs(metric(y[test],tiny_pred)['balanced_accuracy']-trial['metrics']['balanced_accuracy'])<1e-14
        choice,grid=select_threshold(counts[train],y[train])
        candidates.extend([dict(seed=seed,**c) for c in grid])
        online=OnlineCount()
        for order in trial['epoch_training_source_ids']:
            for source in order: online.teach(counts[lookup[source]],y[lookup[source]])
        pred={'TinyLearn':tiny_pred,'Threshold':threshold_predict(counts[test],choice['threshold'],choice['direction']),
              'OnlineCount':online.predict(counts[test]),'Always0':np.zeros(len(test),dtype=int),'Always1':np.ones(len(test),dtype=int)}
        parameters.append(dict(seed=seed,threshold=choice,online_a=online.a,online_b=online.b,
                               online_a_clips=online.a_clips,online_b_clips=online.b_clips))
        for method in METHODS:
            rows.append(dict(seed=seed,method=method,**metric(y[test],pred[method]),
                             updates=trial['updates'] if method=='TinyLearn' else online.updates if method=='OnlineCount' else '',
                             threshold=choice['threshold'] if method=='Threshold' else '',direction=choice['direction'] if method=='Threshold' else '',
                             trainable_parameters={'TinyLearn':17,'Threshold':2,'OnlineCount':2,'Always0':0,'Always1':0}[method]))
        overlap=sorted(set(counts[test[y[test]==0]])&set(counts[test[y[test]==1]]))
        mask=np.isin(counts[test],overlap)
        for method in METHODS:
            subsets.append(dict(seed=seed,method=method,**metric(y[test][mask],pred[method][mask])))
        for count in range(17):
            local=test[counts[test]==count]
            overlap_rows.append(dict(seed=seed,count=count,n0=int(sum(y[local]==0)),n1=int(sum(y[local]==1)),overlapping=int(count in overlap)))
        # Fixed seed-0 representatives: one pair for every overlapping count, lowest source ID per class.
        if seed==0:
            for count in overlap:
                for label in [0,1]:
                    i=int(min(test[(counts[test]==count)&(y[test]==label)],key=lambda j:ids[j]))
                    equal_pairs.append(dict(source_id=int(ids[i]),index=i,label=label,count=int(count),
                                             tiny_prediction=tiny.predict(x[i]),threshold_prediction=int(threshold_predict(np.array([count]),choice['threshold'],choice['direction'])[0])))
        rng=np.random.default_rng(PERMUTATION_SEED+seed)
        altered=np.array([row[rng.permutation(16)] for row in x[test]])
        assert np.array_equal(altered.sum(axis=1),counts[test])
        for method in METHODS:
            if method=='TinyLearn': perm_pred=np.array([tiny.predict(row) for row in altered])
            elif method=='Threshold': perm_pred=threshold_predict(altered.sum(axis=1),choice['threshold'],choice['direction'])
            elif method=='OnlineCount': perm_pred=online.predict(altered.sum(axis=1))
            else: perm_pred=pred[method].copy()
            if method!='TinyLearn': assert np.array_equal(perm_pred,pred[method])
            permutations.append(dict(seed=seed,method=method,**metric(y[test],perm_pred),
                                     changed_predictions=int(sum(perm_pred!=pred[method])),
                                     original_balanced_accuracy=metric(y[test],pred[method])['balanced_accuracy']))
        for j,i in enumerate(test):
            predictions.append(dict(seed=seed,source_id=int(ids[i]),label=int(y[i]),pixel_count=int(counts[i]),equal_count_subset=int(mask[j]),
                                    **{m:int(pred[m][j]) for m in METHODS}))
        assert tiny.state()==frozen
    summary=aggregate(rows); comparisons=[]; deltas=[]
    primary=[r['balanced_accuracy'] for r in rows if r['method']=='TinyLearn']
    for method in METHODS[1:]:
        stats,diff=paired(primary,[r['balanced_accuracy'] for r in rows if r['method']==method])
        comparisons.append(dict(baseline=method,**stats))
        deltas.extend(dict(seed=i,baseline=method,delta_pp=float(d)) for i,d in enumerate(diff))
    assert abs(np.median(primary)-manifest['summary']['median_balanced_accuracy'])<1e-14
    for name,values in [('per_trial',rows),('summary',summary),('paired_statistics',comparisons),('paired_differences',deltas),
                        ('predictions',predictions),('equal_count_results',subsets),('count_overlap',overlap_rows),
                        ('permutation_results',permutations),('threshold_training_grid',candidates),('equal_count_pairs',equal_pairs)]:
        write_csv(output/f'{name}.csv',values)
    dump(output/'baseline_parameters.json',parameters)
    selection_counts=Counter((p['threshold']['direction'],p['threshold']['threshold']) for p in parameters)
    write_csv(output/'threshold_selection_counts.csv',[dict(direction=d,threshold=t,trials=n) for (d,t),n in sorted(selection_counts.items())])
    write_csv(output/'count_distribution.csv',[dict(count=k,n0=int(sum((counts==k)&(y==0))),n1=int(sum((counts==k)&(y==1)))) for k in range(17)])
    w=np.array(weights); write_csv(output/'weights.csv',[dict(seed=i,**{f'w{j}':int(v) for j,v in enumerate(row)}) for i,row in enumerate(w)])
    # Full-data summaries are descriptive diagnostics, never used for model selection.
    spatial=[]
    mean_diff=x[y==1].mean(axis=0)-x[y==0].mean(axis=0)
    for i in range(16):
        spatial.append(dict(pixel=i,weight_mean=float(w[:,i].mean()),weight_sd=float(w[:,i].std(ddof=1)),
                            activation_digit0=float(x[y==0,i].mean()),activation_digit1=float(x[y==1,i].mean()),
                            activation_difference=float(mean_diff[i])))
    write_csv(output/'spatial_summary.csv',spatial)
    weight_summary=dict(mean_count0=float(counts[y==0].mean()),mean_count1=float(counts[y==1].mean()),
                        online_a_clips=sum(p['online_a_clips'] for p in parameters),
                        nonuniform_trials=int(sum(np.ptp(row)>0 for row in w)),
                        within_trial_spatial_sd_mean=float(w.std(axis=1).mean()),
                        mean_weight_activation_difference_correlation=float(np.corrcoef(w.mean(axis=0),mean_diff)[0,1]))
    make_plots(output,rows,deltas,permutations,w,x,equal_pairs,mean_diff)
    explore=explore_pairs(output) if exploratory else []
    provenance=dict(original_file_sha256=fingerprints,original_perceptron_retrained=False,
                    final_state_source='golden_vectors/golden_vector_manifest.json',prediction_check='Every held-out prediction matched golden_vectors.mem',
                    threshold_grid=list(range(-1,17)),threshold_tie_break='First maximum: <= before >=, then ascending T',
                    online_rule='a=clip(a+delta*count,-8,7); b=clip(b+delta,-32,31); eta=1; zero reset; pre-update tie predicts 1',
                    permutation_seed='43000 + original trial seed; new independent position permutation per held-out source, in saved order',
                    bootstrap_seed=BOOTSTRAP_SEED,bootstrap_replicates=BOOTSTRAPS,bootstrap='percentile CI, paired resampling of 30 trial differences',
                    versions={p:importlib.metadata.version(p) for p in ['numpy','scipy','scikit-learn','matplotlib']},python=platform.python_version(),
                    weight_summary=weight_summary)
    for name,digest in fingerprints.items(): assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    dump(output/'provenance.json',provenance)
    make_report(output,summary,comparisons,subsets,permutations,weight_summary,explore,overlap_rows)
    print(json.dumps(dict(summary=summary,paired=comparisons,spatial=weight_summary),indent=2))


def make_plots(out,rows,deltas,permutations,w,x,pairs,mean_diff):
    fig,axes=plt.subplots(1,2,figsize=(12,4))
    for m in METHODS[:3]:
        values=[100*r['balanced_accuracy'] for r in rows if r['method']==m]
        axes[0].plot(range(30),values,marker='.',label=m)
    axes[0].set(xlabel='Original trial seed',ylabel='Balanced accuracy (%)'); axes[0].legend()
    tiny=np.array([r['balanced_accuracy'] for r in rows if r['method']=='TinyLearn'])*100
    for m in METHODS[1:3]:
        values=np.array([r['balanced_accuracy'] for r in rows if r['method']==m])*100
        axes[1].scatter(values,tiny,label=m)
    axes[1].plot([0,100],[0,100],color='gray',linestyle='--'); axes[1].set(xlabel='Baseline balanced accuracy (%)',ylabel='TinyLearn balanced accuracy (%)'); axes[1].legend()
    fig.tight_layout();fig.savefig(out/'plots/paired_accuracy.png',dpi=160);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(11,4))
    for ax,m in zip(axes,METHODS[1:3]):
        d=[r['delta_pp'] for r in deltas if r['baseline']==m]
        ax.hist(d,bins=12,edgecolor='white');ax.axvline(0,color='black',linestyle='--')
        ax.set(title=f'TinyLearn − {m}',xlabel='Balanced accuracy difference (pp)',ylabel='Trial count')
    fig.tight_layout();fig.savefig(out/'plots/paired_differences.png',dpi=160);plt.close(fig)
    fig,axes=plt.subplots(5,6,figsize=(13,10))
    for seed,ax in enumerate(axes.flat):
        im=ax.imshow(w[seed].reshape(4,4),cmap='RdBu',vmin=-8,vmax=8)
        for i in range(16): ax.text(i%4,i//4,str(w[seed,i]),ha='center',va='center',fontsize=7)
        ax.set(title=f'Seed {seed}',xticks=[],yticks=[])
    fig.colorbar(im,ax=axes.ravel().tolist(),shrink=.6,label='Weight: red → 0; blue → 1');fig.savefig(out/'plots/all_weights.png',dpi=160);plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(12,4))
    for ax,a,title,cmap,lo,hi in zip(axes,[w.mean(axis=0),w.std(axis=0,ddof=1),mean_diff],['Mean learned weight','Weight SD across trials','Activation rate: digit 1 − digit 0'],['RdBu','viridis','RdBu'],[-8,0,-1],[8,8,1]):
        im=ax.imshow(a.reshape(4,4),cmap=cmap,vmin=lo,vmax=hi)
        for i in range(16):ax.text(i%4,i//4,f'{a[i]:.2f}',ha='center',va='center',fontsize=8)
        ax.set(title=title,xticks=[],yticks=[]);fig.colorbar(im,ax=ax,shrink=.7)
    fig.tight_layout();fig.savefig(out/'plots/weight_summary.png',dpi=160);plt.close(fig)
    fig,axes=plt.subplots(len(pairs)//2,2,figsize=(7,2.1*(len(pairs)//2)),squeeze=False)
    for ax,pair in zip(axes.flat,pairs):
        ax.imshow(x[pair['index']].reshape(4,4),cmap='gray_r',vmin=0,vmax=1)
        ax.set(title=f"ID {pair['source_id']}, true {pair['label']}, count {pair['count']}\nTinyLearn {pair['tiny_prediction']}; threshold {pair['threshold_prediction']}",xticks=[],yticks=[])
    fig.tight_layout();fig.savefig(out/'plots/equal_count_pairs.png',dpi=150);plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4))
    p=[r for r in permutations if r['method']=='TinyLearn']
    ax.plot(range(30),[100*r['original_balanced_accuracy'] for r in p],label='Original')
    ax.plot(range(30),[100*r['balanced_accuracy'] for r in p],label='Permuted positions')
    ax.set(xlabel='Trial seed',ylabel='Balanced accuracy (%)',title='Diagnostic: permutation changes the image distribution');ax.legend()
    fig.tight_layout();fig.savefig(out/'plots/permutation.png',dpi=160);plt.close(fig)


def explore_pairs(out):
    source=load_digits(); rows=[];splits=[]
    for low,high in [(3,8),(4,9),(0,8)]:
        ids=np.flatnonzero(np.isin(source.target,[low,high]));x=preprocess(source.images[ids]);y=(source.target[ids]==high).astype(int);counts=x.sum(axis=1).astype(int)
        for seed in range(30):
            rng=np.random.default_rng(seed)
            train=np.concatenate([rng.choice(np.flatnonzero(y==c),20,replace=False) for c in [0,1]])
            test=np.setdiff1d(np.arange(len(y)),train);model=IntegerPerceptron();rng=np.random.default_rng(10000+seed);updates=0
            for _ in range(20):
                for i in rng.permutation(train): updates+=model.teach(x[i],int(y[i]))['updated']
            choice,_=select_threshold(counts[train],y[train])
            for method,pred in [('TinyLearn',np.array([model.predict(v) for v in x[test]])),('Threshold',threshold_predict(counts[test],choice['threshold'],choice['direction']))]:
                rows.append(dict(pair=f'{low}/{high}',seed=seed,method=method,**metric(y[test],pred),updates=updates if method=='TinyLearn' else '',threshold=choice['threshold'],direction=choice['direction']))
            splits.append(dict(pair=[low,high],seed=seed,label0=low,label1=high,train=ids[train].tolist(),test=ids[test].tolist()))
    write_csv(out/'exploratory_per_trial.csv',rows);dump(out/'exploratory_splits.json',splits)
    summary=[]
    for pair in ['3/8','4/9','0/8']:
        a=np.array([r['balanced_accuracy'] for r in rows if r['pair']==pair and r['method']=='TinyLearn'])
        b=np.array([r['balanced_accuracy'] for r in rows if r['pair']==pair and r['method']=='Threshold'])
        summary.append(dict(pair=pair,tinylearn_median=float(np.median(a)),threshold_median=float(np.median(b)),mean_paired_difference_pp=float(100*(a-b).mean())))
    write_csv(out/'exploratory_summary.csv',summary)
    return summary


def make_report(out,summary,comparisons,subsets,permutations,weight_summary,explore,overlap):
    by={r['method']:r for r in summary};comp=comparisons[0]
    text=['# TinyLearn versus active-pixel counting','',
          '## Main results', '', '| Method | Median BA | Mean BA | Sample SD | Min | Max |', '|---|---:|---:|---:|---:|---:|']
    for r in summary:text.append(f"| {r['method']} | {r['median']:.2%} | {r['mean']:.2%} | {r['std']:.2%} | {r['minimum']:.2%} | {r['maximum']:.2%} |")
    text += ['', 'BA = balanced accuracy. All 30 original 40/320 source splits and saved states are unchanged. TinyLearn was **not retrained**. Every held-out prediction matches the original RTL vectors. The original 84.6772933271% median is reproduced.', '',
             '## Protocol', '',
             'The count-threshold baseline evaluates 36 training-only candidates: T = −1…16, both count ≤T and count ≥T predicting class 1. Ties choose ≤ first, then the lowest T. The threshold and direction are two fitted settings, not two continuous weights. No test scores influence selection. Constants have zero fitted parameters.', '',
             'OnlineCount has two integer parameters, INT4 a [−8,7] and INT6 b [−32,31], initially zero. On each pre-update mistake, delta=label−prediction, a=clip(a+delta×count), b=clip(b+delta), learning rate 1. The tie rule is ≥0 →1. All 800 ordered presentations are taken from the original manifest. Its parameter precision matches TinyLearn, but its aggregate-feature update scale differs from each binary weight update. This convention was fixed before evaluation; a weak OnlineCount result does not discredit the training-optimized threshold baseline.', '',
             'Per-trial CSV includes accuracy, BA, class-wise precision/recall, confusion counts (positive class is digit 1), updates and parameter counts. Undefined precision for unpredicted classes is reported as 0. Threshold fitting has no online update count. Original preprocessing remains mean 2×2 pooling, threshold ≥8, row-major.', '',
             f"Descriptive full-dataset mean active counts are {weight_summary['mean_count0']:.3f} for digit 0 and {weight_summary['mean_count1']:.3f} for digit 1: the initial expectation that zeros necessarily have more active pixels does not hold after this preprocessing. Selection frequencies are in `threshold_selection_counts.csv`. OnlineCount attempted {weight_summary['online_a_clips']} clipped shared-weight updates across 24,000 presentations; its coarse, count-scaled updates are a substantial constraint, not a tuned best count learner.", '', '## Paired differences (TinyLearn minus baseline)', '',
             '| Baseline | Mean pp | Median pp | Better / worse / equal | Bootstrap 95% CI, mean pp | Wilcoxon p |','|---|---:|---:|---:|---:|---:|']
    for r in comparisons:text.append(f"| {r['baseline']} | {r['mean_pp']:.3f} | {r['median_pp']:.3f} | {r['better']}/{r['worse']}/{r['equal']} | [{r['ci95_low_pp']:.3f}, {r['ci95_high_pp']:.3f}] | {r['wilcoxon_p']:.5g} |")
    text += ['', 'Bootstrap: 20,000 paired resamples of the 30 trial differences, seed 44000, percentile interval. Wilcoxon: two-sided signed-rank, zero differences removed, normal approximation with tie handling, no continuity correction; differences rounded to 12 decimal percentage points before ranking. The test assumes independent, symmetrically distributed differences for its usual interpretation. Repeated subsets reuse source images and writers are not separated. These intervals and unadjusted p-values describe conditional split/order variability on this dataset; they are **not** evidence from 30 independent handwriting populations. Threshold is the primary comparison; other comparisons are secondary and no multiplicity-adjusted claims are made. [SciPy assumptions](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.wilcoxon.html).', '',
             '## Equal-count subsets', '',
             'For each trial, include all held-out samples whose active count occurs in both true classes in that trial. This is a diagnostic test-label-defined subset, never used to select a classifier. It is not forcibly balanced within each count bin. Thus count can still exploit differing class frequencies across bins; equal counts in a pair guarantee identical count predictions, not 50% BA on the whole subset.', '',
             '| Method | Median subset BA | Mean subset BA |', '|---|---:|---:|']
    for method in METHODS:
        rr=[r for r in subsets if r['method']==method]
        text.append(f"| {method} | {np.median([r['balanced_accuracy'] for r in rr]):.2%} | {np.mean([r['balanced_accuracy'] for r in rr]):.2%} |")
    r=[r for r in subsets if r['method']=='TinyLearn']
    text += ['', f"Subset counts across trials: digit 0 {min(t['n0'] for t in r)}–{max(t['n0'] for t in r)}; digit 1 {min(t['n1'] for t in r)}–{max(t['n1'] for t in r)}. Total appearances {sum(t['n'] for t in r)}/9600 (reused sources, not unique images). `count_overlap.csv` provides every count bin and class count; `equal_count_results.csv` gives exact per-trial denominators.", '',
             'The image gallery uses predeclared seed 0 and the lowest source ID of each class at **every** shared count, with no correctness-based filtering. Labels and both predictions are shown, including failures.', '', '## Permutation and weights', '']
    rr=[r for r in permutations if r['method']=='TinyLearn']; perm=np.array([r['balanced_accuracy'] for r in rr]); original=np.array([r['original_balanced_accuracy'] for r in rr])
    text += [f"Independent position permutations use seed 43000+trial seed in held-out source order. TinyLearn changed {sum(r['changed_predictions'] for r in rr)}/9600 predictions. Mean BA changes from {original.mean():.2%} to {perm.mean():.2%}, a mean loss of {100*(original-perm).mean():.2f} pp; median permuted BA {np.median(perm):.2%}. All count-based and constant predictions are bit-identical before/after permutation. This is a distribution-shift diagnostic: altered images may no longer represent the labelled digit.", '',
             f"All {weight_summary['nonuniform_trials']}/30 learned weight arrays are nonuniform. Mean within-trial spatial weight SD is {weight_summary['within_trial_spatial_sd_mean']:.3f}; correlation of mean weight with empirical digit-1-minus-digit-0 pixel activation rate is {weight_summary['mean_weight_activation_difference_correlation']:.3f}. The mean map has positive central pixels in the middle two rows and negative top/bottom central pixels, consistent with central strokes favouring 1 and top/bottom structure favouring 0. Several outer pixels remain zero. It is plainly not a uniform negative count weight. This is descriptive, with no independent per-pixel significance claim. Heatmaps use blue for positive/1, red for negative/0, centered at zero. SD uses a separate nonnegative colour scale. Activation differences use the full dataset only for interpretation, not training or tuning.", '', '## Exploratory alternative pairs', '',
             '| Pair (class 0 / class 1) | TinyLearn median BA | Threshold median BA | Mean paired advantage pp |', '|---|---:|---:|---:|']
    for r in explore:text.append(f"| {r['pair']} | {r['tinylearn_median']:.2%} | {r['threshold_median']:.2%} | {r['mean_paired_difference_pp']:.2f} |")
    alternative = max(explore,key=lambda r:r['mean_paired_difference_pp']) if explore else None
    recommendation = (f"The strongest exploratory mean spatial advantage is for **{alternative['pair']}**: TinyLearn median BA {alternative['tinylearn_median']:.2%} versus threshold {alternative['threshold_median']:.2%}, with {alternative['mean_paired_difference_pp']:.2f} pp mean paired advantage. This suggests a follow-up spatial benchmark, not an inherently harder task, and requires fresh confirmation. " if alternative else 'Alternative pairs were omitted in this run. ')
    text += ['', ('All three proposed pairs were evaluated, not selected by a high-scoring trial: same pooling, hardware model, 30 subset/order seeds, 20+20 training sources and 20 epochs; remaining sample count varies with class totals. These are explicitly exploratory comparisons on reused public data. A chosen new benchmark needs a fresh external held-out evaluation; this table is not an unbiased estimate after pair selection.' if explore else 'Exploratory comparisons omitted.'), '',
             '## Midterm interpretation: five questions', '',
             f"1. **How well does counting work?** Training-selected count thresholds achieve {by['Threshold']['median']:.2%} median and {by['Threshold']['mean']:.2%} mean held-out BA. TinyLearn achieves {by['TinyLearn']['median']:.2%} median. Compare paired differences, not only differences of these medians.",
             f"2. **Is the advantage meaningful?** TinyLearn's paired mean advantage is {comp['mean_pp']:.2f} pp (median {comp['median_pp']:.2f} pp); it wins {comp['better']}/30 trials and loses {comp['worse']}/30. This is a substantial advantage on this fixed dataset, supported by the conditional signed-rank test and bootstrap interval, rather than a marginal numerical improvement. The two losses and variable performance still matter. The conditional p-value alone cannot establish broad handwriting superiority.",
             f"3. **Is spatial information used?** Nonuniform weights and changed predictions establish position dependence. The {100*(original-perm).mean():.2f} pp mean drop under count-preserving permutation tests whether original positions helped; the equal-count subset and paired comparison assess whether this buys a useful advantage over counting. Together, the large count-baseline advantage, retained equal-count performance and collapse toward chance under permutation support useful spatial discrimination on this dataset, beyond position dependence alone.",
             '4. **Is there still a hardware contribution if performance is similar?** Yes: programmable on-chip, mistake-driven learning and bit-exact implementation are distinct engineering contributions. A competitive count heuristic would weaken an accuracy-based motivation for 16 spatial weights, not erase the training implementation. No count-baseline area/power advantage has been measured here; a physical comparison would require its own RTL implementation and flow.',
             '5. **Would another pair be stronger?** ' + recommendation + 'The exploratory table quantifies both attainable accuracy and advantage over counting. A candidate should have a useful accuracy level and a consistent spatial-model advantage, not merely low count accuracy. The same 16-bit representation and update rule need no classifier-architecture change, but labels/presentation data change. Any primary benchmark recommendation remains provisional pending fresh evaluation.', '',
             '## Reproduce', '', '`python -m src.pixel_count_study` writes only this separate study directory. Use `--output PATH` for a fresh copy; `--skip-exploratory` omits alternative pairs. Original source data, study results, reports and RTL vectors are hash-checked before and after execution. `provenance.json` records hashes, versions and predeclared conventions.']
    (out/'report.md').write_text('\n'.join(text)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'results/pixel_count')
    parser.add_argument('--skip-exploratory',action='store_true')
    args=parser.parse_args();run(args.output,not args.skip_exploratory)
