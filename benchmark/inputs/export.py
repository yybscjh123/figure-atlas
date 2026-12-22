from pathlib import Path
from sklearn.datasets import load_breast_cancer
d=load_breast_cancer(as_frame=True)
df=d.data[['mean radius','mean texture','mean perimeter','mean area','mean smoothness','mean compactness','mean concavity','mean concave points','mean symmetry','mean fractal dimension']].copy()
df.insert(0,'diagnosis',d.target.map({0:'Malignant',1:'Benign'}))
df.to_csv(Path(__file__).with_name('wdbc.csv'),index=False)
print(df.groupby('diagnosis').size())
