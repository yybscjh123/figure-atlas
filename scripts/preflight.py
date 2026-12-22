"""Check geometry and editability signals for an SVG, not its scientific validity."""
import argparse, json, math, re, sys
from pathlib import Path
import xml.etree.ElementTree as ET

def physical(value):
    m = re.fullmatch(r'\s*([0-9.]+)\s*(pt|mm|cm|in|px)?\s*', value or '')
    if not m:
        return None
    return float(m[1]) * {'pt':25.4/72,'mm':1,'cm':10,'in':25.4,'px':25.4/96,None:25.4/96}[m[2]]

def inspect(path, target=None):
    raw = Path(path).read_bytes()
    if len(raw)>50_000_000 or b'<!ENTITY' in raw.upper():
        raise ValueError("Unexpected file size or entity declaration")
    root=ET.fromstring(raw)
    if root.tag.split('}')[-1]!='svg':
        raise ValueError("Expected SVG")
    size=[physical(root.get(k)) for k in ('width','height')]
    issues=[]
    tags=[e.tag.split('}')[-1] for e in root.iter()]
    ids=[e.get('id') for e in root.iter() if e.get('id')]
    if len(ids)!=len(set(ids)): issues.append("duplicate IDs")
    if any(v is None or not math.isfinite(v) or v<=0 for v in size):
        issues.append("unknown physical size")
    elif target and any(abs(v-t)>0.15 for v,t in zip(size,target)):
        issues.append("unexpected dimensions")
    if not tags.count('text'): issues.append("no editable text detected")
    if 'script' in tags or 'foreignObject' in tags: issues.append("review active content")
    if any(a.lower().startswith('on') or (a.split('}')[-1]=='href' and not v.startswith(('#','data:image/'))) for e in root.iter() for a,v in e.attrib.items()):
        issues.append("review events or linked content")
    return dict(mm=size, text=tags.count('text'), groups=tags.count('g'),
                raster_or_linked=tags.count('image'), issues=issues)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('svg')
    p.add_argument('--mm',nargs=2,type=float)
    args=p.parse_args()
    r=inspect(args.svg,args.mm)
    print(json.dumps(r,indent=2))
    sys.exit(int(bool(r['issues'])))
