"""Rank public CNS gallery metadata locally. Does not download figure pixels."""
import argparse,json,re,sys
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError

def select(items,section,terms,n):
    seen=set()
    def score(x):
        words=set(re.findall(r'[\w-]+',' '.join([x.get('title',''),x.get('cap','') or '', x.get('pat','')]+(x.get('tags') or [])).casefold()))
        return len(set(terms)&words)
    for x in sorted(items,key=score,reverse=True):
        if section!='any' and x.get('sec')!=section: continue
        key=x.get('doi') or x.get('id')
        if not key or key in seen: continue
        seen.add(key)
        yield {k:x.get(k) for k in ('id','title','fig','sec','pat','doi','page','img','hd','pal')}
        if len(seen)>=n: break

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('topic', help='A public gallery slug, e.g. spatial')
    p.add_argument('--file', type=Path, help='local topic shard, skips web access')
    p.add_argument('--section',choices=('hero','results','any'),default='any')
    p.add_argument('--prefer',nargs='*',default=[],help='local ranking tokens')
    p.add_argument('--limit',type=int,default=6)
    a=p.parse_args()
    if not re.fullmatch('[a-z0-9-]{1,60}',a.topic) or not 1<=a.limit<=50:
        p.error("use a gallery slug and limit 1..50")
    if a.file:
        data=json.loads(a.file.read_text(encoding='utf-8-sig'))
    else:
        url='https://daydayup-xq.github.io/cns-paper-figure-gallery/api/v1/search/topics/'+a.topic+'.json'
        try:
            with urlopen(url,timeout=12) as f: data=json.loads(f.read(2_000_000))
        except (URLError,TimeoutError,ValueError) as e:
            p.error(f"{e}. Use --file with the public topic JSON instead.")
    if data.get('topic',a.topic)!=a.topic or not isinstance(data.get('items'),list):
        p.error("check topic and JSON format")
    out=list(select(data['items'],a.section,[t.casefold() for t in a.prefer],a.limit))
    print(json.dumps(out,ensure_ascii=True,indent=2))
    if not out: sys.exit(1)

if __name__=='__main__': main()
