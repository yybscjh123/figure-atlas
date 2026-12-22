"""Run from the benchmark root. No web server or network needed."""
import base64, json, random, sys, hashlib, html
from pathlib import Path
from string import ascii_uppercase

def build(groups, outfile, seed):
    rnd = random.Random(seed)
    output=[]
    mapping={}
    controls=''
    for t,(title,question,entries) in enumerate(groups):
        entries=list(entries)
        rnd.shuffle(entries)
        controls+=f'<button class="tab" onclick="switchTo({t})">{t+1:02d}　{html.escape(title)}</button>'
        block=f'<section id="task{t}"><h2>{html.escape(title)}</h2><p>{html.escape(question)}</p><div class="grid">'
        for i,(path,name,note) in enumerate(entries):
            code=str(t+1)+ascii_uppercase[i]
            data=Path(path).read_bytes()
            if data[:4]!=b'\x89PNG': raise ValueError(path)
            mapping[code]=dict(name=name,notes=note,sha256=hashlib.sha256(data).hexdigest())
            block+=f'<article><header><b>{code}</b><span class="key" hidden>{html.escape(name)}</span><button onclick="enlarge(this)">放大 ↗</button></header>'
            block+=f'<img alt="图 {code}" onclick="enlarge(this)" src="data:image/png;base64,{base64.b64encode(data).decode()}">'
            block+='<div class="scores">'
            for j,label in enumerate(['层次','清晰度','审美']):
                opts='<option value="">—</option>'+''.join(f'<option>{v}</option>' for v in range(1,6))
                block+=f'<label>{label} <select aria-label="{code} {label}" id="{code}-{j}">{opts}</select></label>'
            block+=f'<label><input id="{code}-err" type="checkbox">科学疑点</label></div><textarea id="{code}-comment" placeholder="哪一点最吸引你，或最容易误读？"></textarea><p hidden class="key">{html.escape(note)}</p></article>'
        output.append(block+'</div></section>')
    page=TEMPLATE.replace('@@tabs',controls).replace('@@content',''.join(output)).replace('@@key',json.dumps(mapping,ensure_ascii=False).replace('<',r'\u003c'))
    Path(outfile).write_text(page,encoding='utf8')
    Path(outfile).with_suffix('.key.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2),encoding='utf8')

TEMPLATE="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>图稿盲评 · Figure Atlas</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f0f1ed;color:#192d32;font:15px/1.62 system-ui,"Microsoft YaHei",sans-serif}
main{max-width:1720px;margin:auto;padding:3vw 3.4vw}small{font:700 12px monospace;letter-spacing:.16em;color:#126353}
h1{font:600 clamp(26px,3.3vw,50px)/1.25 Georgia,"Songti SC",serif;margin:8px 0 12px}h2{font-size:23px;margin:26px 0 6px}p{margin:0 0 16px;color:#425559}
nav,header,.scores{display:flex;align-items:center;gap:10px;flex-wrap:wrap}nav{border-bottom:1px solid #a8b7b4;padding:10px 0 16px}button,select{border:1px solid #bdc9c6;background:white;border-radius:6px;padding:8px 13px;cursor:pointer;color:inherit;font:inherit}
button:hover,.active,#reveal{background:#144d45;color:white}button:focus-visible{outline:3px solid #d68e4a}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}article,dialog{background:white;border:1px solid #d4dbd7;border-radius:10px;overflow:hidden}header{padding:13px 17px}header b{font:600 21px monospace}header button{margin-left:auto;padding:3px 10px;font-size:13px}img{display:block;width:100%;cursor:zoom-in}.scores{margin:10px 18px;padding-top:12px;border-top:1px solid #e2e7e4;justify-content:space-between}select{padding:3px 7px}textarea{margin:0 18px 14px;width:calc(100% - 36px);height:46px;border:1px solid #e2e7e4;resize:vertical;padding:10px;font:inherit;border-radius:5px}
article p{padding:0 18px;font-size:14px}.key{color:#075949}dialog{width:97vw;max-width:97vw;max-height:97vh;padding:0;overflow:auto}dialog header{position:sticky;top:0;background:#fff}dialog::backdrop{background:#001915ad}body.gray img{filter:grayscale(1)}.solo{grid-template-columns:1fr;max-width:1100px;margin:auto}#progress{margin-left:auto;font-size:13px}footer{font-size:14px;margin:28px 0;max-width:960px;color:#506465}
@media(max-width:970px){.grid{grid-template-columns:1fr}.scores{font-size:13px}button{padding:7px 9px}nav{gap:5px}}
</style><main><small>FIGURE ATLAS　/　BLIND REVIEW　·　01</small><h1>如果只能留下一张，你会选哪张？</h1>
<p>先看五秒，再放大核对细节。每项 1–5 分，1 分代表需要重画，3 分代表可读但要修改，5 分代表几乎不用改。科学疑点单独记录。</p><nav>@@tabs<span id="progress"></span>
<button onclick="document.body.classList.toggle('gray');this.classList.toggle('active')">灰度</button><button onclick="document.querySelectorAll('.grid').forEach(g=>g.classList.toggle('solo'));this.classList.toggle('active')">单列</button>
<button id="reveal" onclick="reveal()">揭晓方法</button><button onclick="saveScores()">导出评分</button></nav>@@content
<footer>同题采用相同材料与尺寸，按题独立打乱顺序。每种方法各一次，由同系列模型分别执行对应工作流。结果只反映本次样图。评分保存在本页会话中，关闭前请导出。揭晓前导出的文件不含方法名。页面完全离线，浏览器中打开可使用全部功能。</footer></main>
<dialog><header><b></b><button onclick="zoom()">切换倍率</button><button onclick="dlg.close()">关闭 ×</button></header><img alt="放大图" onclick="zoom()"></dialog>
<script>
const $=s=>document.querySelector(s),all=s=>Array.from(document.querySelectorAll(s)),dlg=$('dialog'),key=@@key;
let shown=false;
function switchTo(n){all('section').forEach((el,i)=>el.hidden=i!==n);all('.tab').forEach((el,i)=>el.classList.toggle('active',i===n))}
function enlarge(el){let card=el.closest('article');$('dialog img').src=card.querySelector('img').src;$('dialog img').style.width='100%';$('dialog b').textContent=card.querySelector('b').textContent;dlg.showModal();dlg.scrollTo(0,0)}
function zoom(){let el=$('dialog img');el.style.width=el.style.width==='100%'?'175%':'100%'}
function reveal(){shown=!shown;all('.key').forEach(e=>e.hidden=!shown);$('#reveal').textContent=shown?'隐藏方法':'揭晓方法'}
function progress(){$('#progress').textContent='已评 '+all('select').filter(e=>e.value).length+' / '+all('select').length}
document.addEventListener('change',progress);
function saveScores(){let out={};for(let k of Object.keys(key)){let get=s=>document.getElementById(k+'-'+s);out[k]={scores:['层次','清晰度','审美'].map((name,i)=>[name,Number(get(i).value)||null]),flag:get('err').checked,comment:get('comment').value,method:shown?key[k].name:undefined}}
let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)],{type:'application/json'}));a.download='review.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)}
switchTo(0);progress()
</script></html>"""

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description='Pass each entry as name=path/to/figure.png')
    p.add_argument('entries',nargs='+')
    p.add_argument('--seed',type=int,default=1736)
    p.add_argument('--out',default='review.html')
    args=p.parse_args()
    parsed=[x.split('=',1) for x in args.entries]
    build([('数据图','先看形态测量的重叠，再检查各特征差异。',[(path,name,'') for name,path in parsed])],args.out,args.seed)
