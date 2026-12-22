"""Render WDBC mean features. Usage: python plot.py [path/to/wdbc.csv]"""
import csv
from decimal import Decimal
from pathlib import Path
from statistics import median, variance, fmean
import sys
import xml.etree.ElementTree as ET

import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import findfont
import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent/'inputs'/'wdbc.csv'
with SOURCE.open(encoding='utf-8-sig', newline='') as file:
    names, *rows = csv.reader(file)
assert names[0] == 'diagnosis' and len(names) == 11
assert all(s.startswith('mean ') for s in names[1:])
assert names[1:3] == ['mean radius','mean texture']
assert len(rows) == 569 and all(len(row) == 11 for row in rows)
groups = ['Malignant', 'Benign']
data = {}
medians = {}
for g, expected in zip(groups, [212, 357]):
    subset = [row[1:] for row in rows if row[0] == g]
    data[g] = np.array(subset, dtype=float)
    assert data[g].shape == (expected, 10) and np.isfinite(data[g]).all()
    # Use source decimals to avoid rounding the midpoint between two observations.
    medians[g] = median([Decimal(row[0]) for row in subset]).normalize()
    np.testing.assert_allclose(float(medians[g]), np.median(data[g][:, 0]))

mal, ben = data.values()
nm, nb = len(mal), len(ben)
pool = np.sqrt(((nm-1)*mal.var(axis=0, ddof=1) +
                (nb-1)*ben.var(axis=0, ddof=1)) / (nm+nb-2))
diff = (mal.mean(axis=0) - ben.mean(axis=0))/pool
order = np.argsort(-diff)
for j in order:
    m, b = mal[:,j].tolist(), ben[:,j].tolist()
    reference = (fmean(m)-fmean(b))/(((nm-1)*variance(m)+(nb-1)*variance(b))/(nm+nb-2))**.5
    assert abs(reference-diff[j]) < 1e-12
    print(f'{names[j+1]:25s} {diff[j]:+.10f}')
print('Medians', medians)

# Physical layout in mm, with y measured down from the top.
W, H = 180, 120
PT = 72/25.4
font = 'Arial'
try:
    findfont(font, fallback_to_default=False)
except ValueError:
    font = 'Liberation Sans'
    try:
        findfont(font, fallback_to_default=False)
    except ValueError:
        font = 'DejaVu Sans'
mpl.rcParams.update({'svg.fonttype':'none', 'pdf.fonttype':42, 'svg.hashsalt':'wdbc-profiles',
                     'font.family':font, 'font.size':8, 'lines.solid_capstyle':'butt',
                     'axes.unicode_minus':True, 'savefig.bbox':None})
fig = plt.figure(figsize=(W/25.4,H/25.4),dpi=300)
ink, axis, grid = '#182631','#42535C','#DCE3E6'
col = {'Malignant':'#CA511A','Benign':'#12527D'}
marker = {'Malignant':'^','Benign':'o'}
def panel(gid, x, top, w, h):
    ax = fig.add_axes([x/W, (H-top-h)/H, w/W, h/H])
    ax.set(xlim=(x,x+w), ylim=(top+h,top))
    ax.set_gid(gid)
    ax.set_axis_off()
    return ax

def txt(ax, x, y, value, size=8, align='left', color=ink, bold=False,
        angle=0, gid=None):
    return ax.text(x,y,str(value),fontsize=size,ha=align,va='center',
                   color=color,weight='bold' if bold else 'normal',rotation=angle,
                   clip_on=False,zorder=10,gid=gid)

def rule(ax,x0,y0,x1,y1,c=axis,width=.55,z=1,gid=None):
    ax.plot([x0,x1],[y0,y1],lw=width,color=c,zorder=z,gid=gid,clip_on=False)

def points(ax, x, y, group, size_mm, gid, alpha=1, edge='none', lw=0, shape=None):
    ax.scatter(x, y, s=(size_mm*PT)**2, marker=shape or marker[group],
               facecolors=col[group],edgecolors=edge,linewidths=lw,
               alpha=alpha,zorder=3,gid=gid,clip_on=False)

def pack(x,d):
    """Place circles on one side of a baseline. Preserve every raw x coordinate."""
    x = np.sort(x)
    y = np.zeros(len(x))
    for i,xi in enumerate(x):
        close = np.flatnonzero(xi-x[:i] < d)
        dy = np.sqrt(d*d - (xi-x[close])**2)
        proposed = np.r_[0,y[close]+dy]
        allowed = (np.abs(proposed[:,None]-y[close]) >= dy-1e-10).all(axis=1)
        y[i] = proposed[allowed].min()
    return x,y

left, right = 13.,98.
top, bottom = 10.5,73.5
xmm = lambda r : left + (r-6)*(right-left)/23
ymm = lambda t : bottom - (t-8)*(bottom-top)/33
ticks = range(8,29,4)
aa = panel('joint-distribution',0,0,101,75)
txt(aa,2.4,5.1,'a',11,bold=True)
for g, x in zip(groups, [left+1, left+40.5]):
    points(aa,[x],[5.1],g,2.15 if g=='Malignant' else 1.8,'key-'+g)
    txt(aa,x+2.8,5.15,f'{g} (n = {len(data[g])})',8.2)
for t in range(10,41,5):
    yy = ymm(t)
    rule(aa,left,yy,right,yy,grid,.35)
    rule(aa,left-1.1,yy,left,yy)
    txt(aa,left-2.1,yy,t,7.5,'right',axis)
for r in ticks:
    xx = xmm(r)
    rule(aa,xx,top,xx,bottom,grid,.35)
    rule(aa,xx,bottom,xx,bottom+1)
rule(aa,left,top,left,bottom)
rule(aa,left,bottom,right,bottom)
txt(aa,3.8,(top+bottom)/2,'Mean texture',8.5,'center',angle=90)
for g, diameter in [('Benign',1.22),('Malignant',1.52)]:
    x, y = xmm(data[g][:,0]), ymm(data[g][:,1])
    assert min(x)>left+diameter/2 and max(x)<right-diameter/2
    assert min(y)>top+diameter/2 and max(y)<bottom-diameter/2
    points(aa,x,y,g,diameter,'joint-'+g,alpha=.78,edge='white',lw=.21)

bb = panel('radius-distributions',0,75,101,45)
txt(bb,2.4,79.5,'b',11,bold=True)
base = {'Malignant':84.0, 'Benign':90.3}
middle = sum(base.values())/2
bottom2 = 107.2
for r in ticks:
    xx = xmm(r)
    rule(bb,xx,76.0,xx,base['Malignant'],grid,.35)
    rule(bb,xx,base['Benign'],xx,bottom2,grid,.35)
    rule(bb,xx,bottom2,xx,bottom2+1.0)
    txt(bb,xx,bottom2+3.5,r,7.5,'center',axis)
rule(bb,left,bottom2,right,bottom2)
txt(bb,(left+right)/2,116,'Mean radius',8.5,'center')
txt(bb,left,middle,'Median',7.7,color=axis)
for g, side in zip(groups,[-1,1]):
    y0 = base[g]
    x, displacement = pack(xmm(data[g][:,0]),.68)
    y = y0 + side*(.6+displacement)
    assert y.min()>75.5 and y.max()<bottom2-.3
    np.testing.assert_array_equal(np.sort(xmm(data[g][:,0])),x)
    rule(bb,left,y0,right,y0,grid,.5)
    points(bb,x,y,g,.60,'radius-'+g,shape='o')
    med = xmm(float(medians[g]))
    rule(bb,med-1.35,y0,med+1.35,y0,col[g],1.2,z=4,gid='median-'+g)
    rule(bb,med,y0,med,y0-side*1.25,col[g],1.2,z=4)
    txt(bb,med,middle,medians[g],8.2,'center',color=col[g],bold=True)
    if side < 0:
        txt(bb,left,80.2,g,7.7,color=col[g])
    else:
        txt(bb,60.5,94.1,g,7.7,'left',col[g])

cc = panel('ranked-differences',102,0,78,120)
txt(cc,104.0,5.1,'c',11,bold=True)
txt(cc,111,5.15,'Malignant − benign',8.8,bold=True)
dx = lambda d: 138.4 + 10.64*d
for t in np.arange(-.5, 2.6, .5):
    xx = dx(t)
    rule(cc,xx,10.5,xx,bottom2,axis if t==0 else grid,.72 if t==0 else .35)
    rule(cc,xx,bottom2,xx,bottom2+1.0)
    txt(cc,xx,bottom2+3.5,f'{t:g}'.replace('-','−'),7.25,'center',axis)
rule(cc,dx(-.5),bottom2,dx(2.72),bottom2)
txt(cc,(dx(-.5)+dx(2.72))/2,116,'Mean difference (pooled SDs)',8.5,'center')
for j, yy in zip(order,np.linspace(15.25,102.45,len(order))):
    name = names[j+1]
    value = diff[j]
    ident = name.replace(' ','-')
    txt(cc,104.0,yy,name.capitalize(),7.35,gid='label-'+ident)
    rule(cc,dx(0),yy,dx(value),yy,'#647E8B',1.8,z=2,gid='stem-'+ident)
    cc.scatter([dx(value)],[yy],s=(1.8*PT)**2,marker='o',c=ink,edgecolors='none',zorder=3,
               gid='estimate-'+ident)
    txt(cc,177.4,yy,f'{value:+.2f}'.replace('-','−'),7.7,'right',gid='number-'+ident)

fig.canvas.draw()
bounds = [t.get_window_extent(fig.canvas.get_renderer()) for a in fig.axes for t in a.texts]
assert all(fig.bbox.contains(*pt) for bbx in bounds for pt in bbx.get_points())
assert not any(a.overlaps(b) for i,a in enumerate(bounds) for b in bounds[i+1:])
fig.savefig(HERE/'figure.svg',metadata={'Date':None})
fig.savefig(HERE/'figure.pdf',metadata={'CreationDate':None})
fig.savefig(HERE/'figure.png',dpi=300)
plt.close(fig)

doc = ET.parse(HERE/'figure.svg')
for key, observations in data.items():
    for prefix in ('joint','radius'):
        group = doc.find(f".//*[@id='{prefix}-{key}']")
        assert len(group.findall('.//{*}use')) == len(observations)
print('All sample counts verified in SVG.')
