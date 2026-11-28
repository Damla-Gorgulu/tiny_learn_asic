"""Explicit non-overlapping 2x2 pooling and source-ID-preserving exports."""
import csv
import numpy as np
from sklearn.datasets import load_digits


def preprocess(images, threshold=8, pooling='mean'):
    images = np.asarray(images)
    if images.ndim != 3 or images.shape[1:] != (8, 8):
        raise ValueError("Expected N x 8 x 8 images")
    blocks = images.reshape(-1, 4, 2, 4, 2)
    if pooling == 'mean':
        pooled = blocks.mean(axis=(2, 4))
    elif pooling == 'max':
        pooled = blocks.max(axis=(2, 4))
    else:
        raise ValueError("Unknown pooling")
    return (pooled >= threshold).astype(np.uint8).reshape(-1, 16)


def load():
    source = load_digits()
    ids = np.flatnonzero(np.isin(source.target, [0, 1]))
    return ids, source.images[ids], source.target[ids], preprocess(source.images[ids])


def export(path, ids, labels, features):
    with open(path, 'w', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(['source_id', 'label'] + [f'pixel_{i:02}' for i in range(16)])
        writer.writerows([int(s), int(y), *map(int, x)] for s, y, x in zip(ids, labels, features))
