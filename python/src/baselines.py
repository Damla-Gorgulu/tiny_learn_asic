from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression


def baselines(x, y, train, test):
    for name, model in [('majority', DummyClassifier(strategy='most_frequent')),
                        ('logistic', LogisticRegression(C=1.0, max_iter=1000, random_state=0))]:
        model.fit(x[train], y[train])
        yield name, model.predict(x[test])
