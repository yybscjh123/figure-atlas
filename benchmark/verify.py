"""Independent descriptive check. Run after inputs/export.py."""
from pathlib import Path
from statistics import median, mean, variance
import math, csv, json

def check(source):
    with Path(source).open(encoding='utf-8-sig', newline='') as fp:
        rows = list(csv.DictReader(fp))
    groups = ['Malignant','Benign']
    n = [sum(r['diagnosis']==g for r in rows) for g in groups]
    assert n==[212,357] and len(rows)==569
    contrasts = {}
    for feature in rows[0]:
        if feature=='diagnosis':
            continue
        x,y = [[float(r[feature]) for r in rows if r['diagnosis']==g] for g in groups]
        assert all(math.isfinite(v) for v in x+y)
        if feature=='mean radius':
            centers = [median(x),median(y)]
        sd=math.sqrt(((len(x)-1)*variance(x)+(len(y)-1)*variance(y))/(len(x)+len(y)-2))
        contrasts[feature]=(mean(x)-mean(y))/sd
    ranked=dict(sorted(contrasts.items(),key=lambda item:-item[1]))
    assert len(ranked)==10 and next(iter(ranked))=='mean concave points'
    assert all(math.isclose(i,j) for i,j in zip(centers,[17.325,12.2]))
    return dict(order=groups,n=n,radius_medians=centers,signed_effects=ranked)
if __name__=='__main__':
    print(json.dumps(check(Path(__file__).parent/'inputs'/'wdbc.csv'),indent=2))
