"""The session as a web page: one self-contained HTML file, built by code from
the saved record. No network; the one script is the fixed one below (allowed by
its hash), and the record's own text is always escaped."""

import base64
import hashlib
import re
from html import escape

from . import avatars, benchmark, chartview, knowledge, levels, mapview
from .snapshot import ONE_FAMILY

# name -> (role, accent, initial)
PEOPLE = {
    "lexi": ("Literature", "#7c3aed", "L"),
    "sage": ("Domain expert", "#0e7490", "S"),
    "flint": ("Critic", "#dc2626", "F"),
    "tinker": ("Experiment designer", "#047857", "T"),
    "verity": ("Fact-checker", "#b45309", "V"),
    "orchestrator": ("Runs the session", "#111827", "O"),
    "you": ("", "#4f46e5", "Y"),
}

_CSS_A = """
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:#fff;color:#111;font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,sans-serif}
.shell{display:grid;grid-template-columns:210px minmax(0,1fr)}
nav{position:sticky;top:0;align-self:start;height:100vh;overflow-y:auto;padding:26px 10px 30px 16px;border-right:1px solid #f0f0f3}
nav b{display:block;margin:0 0 18px 2px;font-size:18px;letter-spacing:-.02em}
nav ol{list-style:none;margin:0;padding:0;position:relative}
nav ol:before{content:"";position:absolute;left:8px;top:12px;bottom:12px;width:2px;background:#e5e7eb}
nav li{margin:0}
nav a{--c:#4f46e5;display:flex;gap:12px;align-items:center;padding:7px 0;color:#52525b;text-decoration:none;font-size:14px;line-height:1.3;position:relative}
nav a i{flex:0 0 18px;height:18px;border-radius:50%;background:#fff;border:2px solid var(--c);transition:.15s}
nav a.sub{font-size:12.5px;padding:4px 0}nav a.sub i{flex-basis:10px;height:10px;margin:0 4px}
nav a:hover{color:#111}nav a:hover i,nav a.on i{background:var(--c);box-shadow:0 0 0 4px color-mix(in srgb,var(--c) 18%,transparent)}
nav a.on{color:#111;font-weight:700}
main{width:100%;min-width:0;padding:0 28px 80px}
.sec>summary{display:flex;align-items:center;gap:10px;margin:40px 0 12px;list-style:none;color:#6b7280}.sec>summary::-webkit-details-marker{display:none}
.sec>summary h2{margin:0}.sec>summary:before{content:"▾";transition:transform .15s}.sec:not([open])>summary:before{transform:rotate(-90deg)}.sec>summary:after{content:"";flex:1;height:1px;background:#e8e8ec}
[id]{scroll-margin-top:72px}
.lvr{position:fixed;opacity:0;pointer-events:none}.v{display:none}
.seg .off{padding:6px 15px;border-radius:99px;font-weight:600;font-size:13px;color:#a1a1aa;white-space:nowrap;cursor:default}.levelbar{position:sticky;top:0;z-index:4;display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;padding:11px 0;background:rgba(255,255,255,.94);backdrop-filter:blur(8px);border-bottom:1px solid #f0f0f3;font-size:14px}
.seg{display:inline-flex;padding:3px;border-radius:99px;background:linear-gradient(90deg,#e0f2fe,#ede9fe,#fae8ff)}
.seg label{padding:6px 15px;border-radius:99px;cursor:pointer;font-weight:600;font-size:13px;color:#3f3f46;white-space:nowrap}
#lv-newcomer:checked~.shell .v-newcomer{display:block}#lv-newcomer:checked~.shell label[for=lv-newcomer]{background:#111827;color:#fff;box-shadow:0 2px 8px -2px rgba(0,0,0,.35)}#lv-newcomer:focus-visible~.shell label[for=lv-newcomer]{outline:2px solid #4f46e5;outline-offset:2px}
#lv-familiar:checked~.shell .v-familiar{display:block}#lv-familiar:checked~.shell label[for=lv-familiar]{background:#111827;color:#fff;box-shadow:0 2px 8px -2px rgba(0,0,0,.35)}#lv-familiar:focus-visible~.shell label[for=lv-familiar]{outline:2px solid #4f46e5;outline-offset:2px}
#lv-expert:checked~.shell .v-expert{display:block}#lv-expert:checked~.shell label[for=lv-expert]{background:#111827;color:#fff;box-shadow:0 2px 8px -2px rgba(0,0,0,.35)}#lv-expert:focus-visible~.shell label[for=lv-expert]{outline:2px solid #4f46e5;outline-offset:2px}
.position .v-newcomer,.position .v-familiar{font-weight:500;font-size:16px}.position ul{margin:6px 0}
.todo{font-size:12px;color:#92400e;margin:2px 0}.position .todo{font-weight:500}
header{padding:44px 0 8px}h1{font-size:30px;line-height:1.25;letter-spacing:-.025em;margin:12px 0}
h2{font-size:13px;letter-spacing:.09em;text-transform:uppercase;color:#6b7280;margin:52px 0 16px}
h3{font-size:16px;margin:22px 0 8px}p{margin:8px 0}ul{margin:8px 0;padding-left:20px}li{margin:5px 0}
a{color:#4f46e5;overflow-wrap:anywhere}code{background:#f4f4f5;border-radius:4px;padding:1px 5px;font-size:.88em}
.muted{color:#6b7280;font-size:13.5px}
.pill{display:inline-block;border-radius:99px;padding:2px 10px;font-size:12px;font-weight:600;background:#f4f4f5;color:#3f3f46;white-space:nowrap}
.good{background:#dcfce7;color:#166534}.bad{background:#fee2e2;color:#991b1b}.wait{background:#fef3c7;color:#92400e}
.card{border:1px solid #e8e8ec;border-radius:16px;padding:20px 22px;margin:14px 0;box-shadow:0 1px 2px rgba(0,0,0,.04),0 8px 24px -18px rgba(0,0,0,.18)}
.hero{border:0;background:linear-gradient(135deg,#eef2ff,#faf5ff 55%,#fff1f2);font-size:18px;line-height:1.6}
.label{font-size:12px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:#6b7280;margin-bottom:4px}
.who{display:flex;gap:11px;align-items:center;margin-bottom:10px}.who .pill{margin-left:auto}
.av{flex:0 0 46px;width:46px;height:46px;border-radius:50%;display:block}.av.initial{display:grid;place-items:center;color:#fff;font-weight:700;background:var(--c,#52525b)}
.av.big{width:60px;height:60px;margin:0 auto 6px;transition:transform .15s}.member:hover .av{transform:translateY(-3px) rotate(-4deg)}
.cast{display:flex;flex-wrap:wrap;gap:8px 26px;margin:22px 0 0}.member{text-align:center;min-width:76px}
.by{display:flex;gap:11px;align-items:center;margin:0 0 6px}.by .av{width:38px;height:38px;flex-basis:38px}
nav .face{flex:0 0 22px;width:22px;height:22px;margin:0 -2px;border-radius:50%;position:relative}
nav a.on .face,nav a:hover .face{box-shadow:0 0 0 3px color-mix(in srgb,var(--c) 40%,transparent)}
.name{font-weight:700;color:var(--c);line-height:1.2}.role{font-size:12px;color:#6b7280}
.take{border-top:4px solid var(--c)}.position{font-size:17px;font-weight:600;line-height:1.5}
.msg{display:flex;gap:11px;margin:16px 0;max-width:80%}.msg.r{flex-direction:row-reverse;margin-left:auto}
.bubble{background:color-mix(in srgb,var(--c) 7%,#fff);border:1px solid color-mix(in srgb,var(--c) 22%,#fff);border-radius:4px 18px 18px 18px;padding:11px 16px;min-width:0}
.r .bubble{border-radius:18px 4px 18px 18px}.bubble ul{margin:6px 0 2px}
details{margin-top:10px}summary{cursor:pointer;color:#4f46e5;font-size:14px;font-weight:600}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px;margin:8px 0}
th,td{text-align:left;vertical-align:top;padding:9px 12px;border-bottom:1px solid #eee}.hyps td.position{font-size:14.5px;min-width:220px}.hyps td:first-child{white-space:nowrap}.hyps td p{margin:0 0 6px}th{font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:#6b7280}
.two{display:grid;grid-template-columns:1fr 1fr;gap:14px}.two .card{margin:0}
.work{padding:12px 0;border-bottom:1px solid #f0f0f2}.work:last-child{border:0}
footer{margin-top:52px;color:#6b7280;font-size:13px;border-top:1px solid #eee;padding-top:16px}
"""

# The map's own styles, shared with the browser app so both draw it the same way.
MAP_CSS = """
.legend{display:flex;flex-wrap:wrap;gap:14px;margin:0 0 6px;font-size:12.5px;color:#52525b}
.key:before{content:"";display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px;vertical-align:-1px;border:1.5px solid}
.key.topic:before{background:#e0e7ff;border-color:#6366f1}.key.paper:before{background:#fff;border-color:#71717a}
.key.unverified:before{background:#fff;border-color:#d97706;border-style:dashed}.key.gap:before{background:#ffe4e6;border-color:#f43f5e;border-style:dashed}
.key.hyp:before{background:#fde68a;border-color:#d97706}.key.supports:before,.key.conflicts:before{width:18px;height:0;border-radius:0;border-width:2px 0 0;vertical-align:3px;border-color:#16a34a}
.key.conflicts:before{border-color:#dc2626;border-top-style:dashed}
.graph{position:relative;border:1px solid #e8e8ec;border-radius:18px;background:radial-gradient(circle,#ececf1 1px,#fff 1.4px) 0 0/22px 22px;overflow:hidden}
.graph svg{display:block;width:100%;height:auto;max-height:86vh;min-height:380px;touch-action:none;cursor:grab;user-select:none}
.e{stroke:#c4c6d0;stroke-width:1.4;transition:opacity .15s}.e.trunk{stroke:#e0e1e8;stroke-width:3}.e.also,.e.loose{stroke-dasharray:2 4}
.e.supports{stroke:#16a34a;stroke-width:2}.e.conflicts{stroke:#dc2626;stroke-width:2;stroke-dasharray:7 5}.e.builds_on{stroke:#6366f1;stroke-width:2}
.e.gap{stroke:#fb7185;stroke-dasharray:5 4}.e.tests{stroke:#f59e0b;stroke-width:2.5}
.n{cursor:pointer;transition:opacity .15s;outline:none}.n circle{stroke-width:2;fill:#fff;stroke:#71717a}
.n text{text-anchor:middle;font-size:12.5px;font-weight:600;fill:#111}
.n.root circle{fill:#111827;stroke:#111827}.n.root text{fill:#fff;font-size:13px}.n.root .arrow{stroke:#fff}
.n.topic circle{fill:#e0e7ff;stroke:#6366f1}.n.topic.finding circle{fill:#cffafe;stroke:#0891b2}.n.topic.setting circle{fill:#f3e8ff;stroke:#9333ea}
.n.gap circle{fill:#ffe4e6;stroke:#f43f5e;stroke-dasharray:7 5}
.n.hyp circle{fill:#fde68a;stroke:#d97706}.n.hyp.accepted circle{fill:#bbf7d0;stroke:#16a34a}.n.hyp.rejected circle{fill:#fecaca;stroke:#dc2626}
.n.paper text{font-size:10px;font-weight:600}.n.paper.unverified circle{stroke:#d97706;stroke-dasharray:4 3}
.n:hover circle,.n:focus circle,.n.on circle{stroke-width:4}.arrow{fill:none;stroke:#111;stroke-width:2.2;stroke-linecap:round}
.n.on .arrow{transform:rotate(180deg);transform-box:fill-box;transform-origin:center}
.graph.focus .n:not(.hot){opacity:.2}.graph.focus .e:not(.hot){opacity:.08}.graph.focus .e.hot{stroke-width:2.8}
.tools{position:absolute;left:10px;top:10px;display:flex;gap:6px;z-index:1}
.tools button,.close{border:1px solid #dcdce3;background:#fff;border-radius:99px;min-width:30px;height:30px;padding:0 10px;font:600 14px/1 inherit;cursor:pointer}
.pop{position:absolute;right:10px;top:10px;bottom:10px;width:min(340px,calc(100% - 20px));overflow-y:auto;background:rgba(255,255,255,.97);border:1px solid #e4e4e9;border-radius:14px;padding:14px 16px;font-size:13.5px;line-height:1.5;box-shadow:0 12px 40px -18px rgba(0,0,0,.35);z-index:2}
.pop>b{display:block;font-size:15px;padding-right:36px}.pop .close{position:absolute;right:10px;top:10px}.pop ul,.entry ul{padding-left:18px}.pop h4,.entry h4{margin:12px 0 2px;font-size:11.5px;text-transform:uppercase;letter-spacing:.07em;color:#6b7280}
.aslist{margin-top:12px}.entry{margin:6px 0 6px 6px;padding:8px 14px;border:1px solid #ececf0;border-radius:12px}.entry summary{color:#111}
"""

_CSS_B = """
.chart .ctitle{font-weight:700;font-size:16px;margin-bottom:10px}.ctitle .muted{font-weight:500;margin-left:6px}
.crow{display:grid;grid-template-columns:minmax(120px,230px) minmax(0,1fr) 62px;column-gap:14px;align-items:stretch}
.who2{display:flex;flex-direction:column;justify-content:center;padding:7px 0;line-height:1.3;font-size:13px}.who2 span{color:#52525b;font-size:12px}
.track{position:relative;min-height:38px}.track i{position:absolute;font-style:normal}
.grid{top:0;bottom:0;width:1px;background:#ecebe6}
.bar{top:0;bottom:0;width:2px;margin-left:-1px;background:#52525b}.bar.stop,.k.stop:before{background:#d03b3b}.bar.worthwhile,.k.worthwhile:before{background:#fab219}.bar.publishable,.k.publishable:before{background:#0ca30c}
.dot{top:50%;width:12px;height:12px;margin:-6px 0 0 -6px;border-radius:50%;box-shadow:0 0 0 2px #fff;z-index:1;cursor:help}
.dot.theirs{background:#2a78d6}.dot.theirs.hollow{background:#fff;border:2.5px solid #2a78d6}.dot.mine{background:#eb6834;border-radius:3px}
.ci{top:50%;height:2px;margin-top:-1px;background:#eb6834}
.num{align-self:center;text-align:right;font-weight:700;font-size:13px;font-variant-numeric:tabular-nums}
.axis .track{min-height:22px;border-top:1px solid #d6d5cf}.axis span{position:absolute;top:3px;transform:translateX(-50%);font-size:11.5px;color:#6b7280}
.k:before{content:"";display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px;vertical-align:-1px;background:#2a78d6}
.k.hollow:before{background:#fff;border:2.5px solid #2a78d6;width:6px;height:6px}.k.mine:before{background:#eb6834;border-radius:3px}.k.line:before{width:3px;height:14px;border-radius:0;vertical-align:-2px}
.goal{display:flex;gap:11px;margin-top:10px;padding:10px 14px;border-radius:12px;background:#fafaf9;border-left:4px solid #52525b;font-size:14px}
.goal.stop{border-color:#d03b3b}.goal.worthwhile{border-color:#fab219}.goal.publishable{border-color:#0ca30c}.goal .mark{font-weight:700}
dl{display:grid;grid-template-columns:180px minmax(0,1fr);gap:0;margin:0;overflow-wrap:anywhere}
dt,dd{margin:0;padding:9px 0;border-bottom:1px solid #f0f0f2}dt{font-weight:700;padding-right:22px}dt:target,dt:target+dd{background:#eef2ff}
a.term{color:inherit;text-decoration:underline dotted #8b8fa3;text-underline-offset:3px;cursor:help}
@media(max-width:600px){.shell{display:block}nav{position:sticky;z-index:3;height:auto;background:#fff;border:0;border-bottom:1px solid #eee;padding:8px 12px;overflow-x:auto}
nav b,nav a.sub{display:none}nav ol{display:flex;gap:16px;white-space:nowrap}nav ol:before{display:none}nav a{gap:7px;padding:3px 0}nav a i{flex-basis:12px;height:12px}
main{padding:0 16px 60px}.levelbar{position:static}.seg label{padding:6px 10px;font-size:12px}.crow{grid-template-columns:minmax(0,1fr) 58px}.who2,.crow>div:first-child{grid-column:1/-1;padding-bottom:0}.axis>div:first-child{display:none}.graph svg{min-height:420px}.pop{top:auto;left:10px;width:auto;max-height:70%}
.two{grid-template-columns:1fr}.msg{max-width:100%}h1{font-size:23px}dl{display:block}dt{border:0;padding-bottom:0}}
"""

CSS = _CSS_A + MAP_CSS + _CSS_B

SCRIPT = """
(function(){
var links=[].slice.call(document.querySelectorAll('nav a'));
function target(a){return document.getElementById(a.getAttribute('href').slice(1))}
function unfold(t){if(!t)return;var own=t.querySelector(':scope>details');if(own)own.open=true;for(var d=t.closest('details');d;d=d.parentElement.closest('details'))d.open=true}
document.addEventListener('click',function(e){var a=e.target.closest('a[href^="#"]');if(a)unfold(target(a))});
function spy(){var on=links[0];links.forEach(function(a){var t=target(a);if(t&&t.getClientRects().length&&t.getBoundingClientRect().top<140)on=a});
 if(innerHeight+scrollY>=document.documentElement.scrollHeight-4)on=links[links.length-1];
 links.forEach(function(a){a.classList.toggle('on',a===on)})}
addEventListener('scroll',spy,{passive:true});document.addEventListener('toggle',spy,true);unfold(document.getElementById(location.hash.slice(1)));spy();
var picks=[].slice.call(document.querySelectorAll('.lvr')),store='quorum-level';
picks.forEach(function(r){r.addEventListener('change',function(){try{localStorage.setItem(store,r.id)}catch(e){}spy()})});
try{var saved=localStorage.getItem(store);picks.forEach(function(r){if(r.id===saved)r.checked=true})}catch(e){}
var g=document.querySelector('.graph');if(!g)return;
var svg=g.querySelector('svg'),nodes=[].slice.call(g.querySelectorAll('.n')),lines=[].slice.call(g.querySelectorAll('.e')),
 pops=[].slice.call(g.querySelectorAll('.pop')),open=null,home=svg.getAttribute('viewBox'),drag=null,moved=false;
function light(id){g.classList.toggle('focus',!!id);var hot={};if(id){hot[id]=1;lines.forEach(function(l){var a=l.getAttribute('data-a'),b=l.getAttribute('data-b');
 if((a===id||b===id)&&!(id!=='root'&&l.classList.contains('trunk'))){hot[a]=1;hot[b]=1}})}
 nodes.forEach(function(n){n.classList.toggle('hot',!!hot[n.getAttribute('data-n')])});
 lines.forEach(function(l){var a=l.getAttribute('data-a'),b=l.getAttribute('data-b');l.classList.toggle('hot',!!id&&(a===id||b===id)&&!!hot[a]&&!!hot[b])})}
function show(id){open=id;pops.forEach(function(p){p.hidden=p.getAttribute('data-for')!==id;p.scrollTop=0});
 nodes.forEach(function(n){n.classList.toggle('on',n.getAttribute('data-n')===id)});light(id)}
nodes.forEach(function(n){var id=n.getAttribute('data-n');n.addEventListener('mouseenter',function(){if(!open)light(id)});
 n.addEventListener('mouseleave',function(){if(!open)light(null)});
 if(n.getAttribute('role')==='button'){n.addEventListener('click',function(){if(!moved)show(open===id?null:id)});
  n.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();show(open===id?null:id)}})}});
pops.forEach(function(p){p.querySelector('.close').addEventListener('click',function(){show(null)})});
function box(){return svg.getAttribute('viewBox').split(' ').map(Number)}
function zoom(f){if(!f){svg.setAttribute('viewBox',home);return}var v=box(),w=v[2]*f,h=v[3]*f;svg.setAttribute('viewBox',[v[0]+(v[2]-w)/2,v[1]+(v[3]-h)/2,w,h].join(' '))}
[].forEach.call(g.querySelectorAll('[data-zoom]'),function(b){b.addEventListener('click',function(){zoom(+b.getAttribute('data-zoom'))})});
svg.addEventListener('pointerdown',function(e){moved=false;drag={x:e.clientX,y:e.clientY,v:box()}});
addEventListener('pointermove',function(e){if(!drag)return;var dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>4)moved=true;if(!moved)return;
 var r=svg.getBoundingClientRect(),k=Math.max(drag.v[2]/r.width,drag.v[3]/r.height);svg.setAttribute('viewBox',[drag.v[0]-dx*k,drag.v[1]-dy*k,drag.v[2],drag.v[3]].join(' '))});
addEventListener('pointerup',function(){drag=null});
svg.addEventListener('click',function(e){if(moved){e.preventDefault();return}if(!e.target.closest('.n'))show(null)});
addEventListener('keydown',function(e){if(e.key==='Escape')show(null)});
})();
"""
SCRIPT_HASH = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()

_LINK = re.compile(r"arXiv:(\d{4}\.\d{4,5})|doi:(10\.[^\s<,;&)\]]+[^\s<,;&)\].])|(https?://[^\s<]+?)(?=[.,;:)\]]*(?:\s|$|<|&quot;|&#x27;))")


def _link(m) -> str:
    if m.group(1):
        url = f"https://arxiv.org/abs/{m.group(1)}"
    elif m.group(2):
        url = f"https://doi.org/{m.group(2)}"
    else:
        url = m.group(3)
    return f'<a href="{url}" target="_blank" rel="noopener">{m.group(0)}</a>'


def inline(text) -> str:
    """Escaped text with **bold**, `code` and paper links."""
    out = escape(str(text))
    out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    return _LINK.sub(_link, out).replace("-&gt;", "→")


def prose(text) -> str:
    """Dense text made skimmable: its own lines kept; a long single block becomes one bullet per sentence."""
    text = str(text or "").strip()
    if not text:
        return ""
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    if len(lines) == 1 and len(text) > 240:
        lines = ["- " + s for s in re.split(r"(?<=[.?!;])\s+(?=[A-Z(])", text)]
    out, items = [], []
    for line in lines + [""]:
        bullet = re.match(r"(?:[-*•]|\d+[.)])\s+(.*)", line)
        if bullet:
            items.append(f"<li>{inline(bullet.group(1))}</li>")
            continue
        if items:
            out.append("<ul>" + "".join(items) + "</ul>")
            items = []
        if line:
            out.append(f"<p>{inline(line.lstrip('# '))}</p>")
    return "".join(out)


def _title(key) -> str:
    return escape(str(key).replace("_", " ").capitalize())


def value(v) -> str:
    """Any saved value, so nothing in a record is hidden just because its shape is unexpected."""
    if v in (None, "", [], {}):
        return ""
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, dict):
        return "".join(f"<p><b>{_title(k)}:</b> {value(x) if isinstance(x, (dict, list)) else inline(x)}</p>" for k, x in v.items() if x not in (None, "", [], {}))
    if isinstance(v, list):
        if all(isinstance(x, dict) for x in v):
            keys = list(dict.fromkeys(k for x in v for k, y in x.items() if y not in (None, "", [], {})))
            head = "".join(f"<th>{_title(k)}</th>" for k in keys)
            rows = "".join("<tr>" + "".join(f"<td>{value(x.get(k))}</td>" for k in keys) + "</tr>" for x in v)
            return f'<div class="scroll"><table><tr>{head}</tr>{rows}</table></div>'
        return "<ul>" + "".join(f"<li>{value(x)}</li>" for x in v) + "</ul>"
    return inline(v)


def markdown_tables(text: str) -> str:
    """The code-built results markdown (headings, text and pipe tables) as HTML."""
    out, rows = [], []
    for line in text.splitlines() + [""]:
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                rows.append(cells)
            continue
        if rows:
            head = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
            body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
            out.append(f'<div class="scroll"><table><tr>{head}</tr>{body}</table></div>')
            rows = []
        if line.startswith("#"):
            out.append(f"<h3>{inline(line.lstrip('# '))}</h3>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
    return "".join(out)


def _person(name):
    first = str(name or "?").split()[0].strip(",:()") if str(name or "").strip() else "?"
    return PEOPLE.get(first.lower(), ("", "#52525b", first[:1].upper()))


def _cast() -> str:
    """The panel, introduced once, so each face has a name and a job."""
    people = "".join(f'<div class="member">{avatars.avatar(n, "av big")}<div class="name" style="color:{c}">{n.capitalize()}</div>'
                     f'<div class="role">{role}</div></div>' for n, (role, c, _) in PEOPLE.items() if n != "you")
    return f'<div class="cast">{people}</div>'


def _by(name: str, label: str) -> str:
    return f'<div class="by">{avatars.avatar(name)}<div class="label">{label}</div></div>'


def _confidence(c) -> str:
    c = str(c or "").strip()
    if not c:
        return ""
    low = c.lower()
    kind = "good" if low.startswith("high") else "bad" if low.startswith("low") else "wait"
    return f'<span class="pill {kind}" title="confidence">{escape(c)}</span>'


def _block(label, v, as_prose=False) -> str:
    body = prose(v) if as_prose and isinstance(v, str) else value(v)
    return f'<h3>{escape(label)}</h3>{body}' if body else ""


def _dicts(v):
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def _take(t: dict, record: dict, key: str) -> str:
    name = t.get("persona", "?")
    role, colour, _ = _person(name)
    extra = "".join(_block(label, t.get(key)) for label, key in (("Sources", "sources"), ("From your notes", "notes_used"), ("Open questions", "open_questions")))
    more = f"<details><summary>Sources and open questions</summary>{extra}</details>" if extra else ""
    return (f'<article class="card take" style="--c:{colour}"><div class="who">{avatars.avatar(name)}<div><div class="name">{escape(str(name))}</div>'
            f'<div class="role">{role}</div></div>{_confidence(t.get("confidence"))}</div>'
            f'<div class="position">{_voiced(record, key + ".position", t.get("position", ""), _lines)}</div>'
            f'{_details(_voiced(record, key + ".reasoning", t.get("reasoning"), prose))}{more}</article>')


def _details(html: str) -> str:
    """A take's reasoning, folded under its position until you open it."""
    return f'<details class="why"><summary>Details</summary>{html}</details>' if html else ""


def _bubble(name, to, text, right: bool, record=None, key: str = "") -> str:
    colour = _person(name)[1]
    target = f' <span class="muted">→ {escape(str(to))}</span>' if to else ""
    return (f'<div class="msg{" r" if right else ""}" style="--c:{colour}">{avatars.avatar(name)}'
            f'<div class="bubble"><span class="name">{escape(str(name))}</span>{target}{_voiced(record or {}, key, text, prose)}</div></div>')


def _voiced(record: dict, key: str, original, render, plain=None) -> str:
    """A block at each reading level. The level bar shows one; the original is the expert one."""
    source = levels.text_of(original)
    expert = (plain or render)(original)
    if not source or not record.get("levels"):
        return expert
    out = f'<div class="v v-expert">{expert}</div>'
    for level in levels.REWRITTEN:
        text = levels.version(record, level, key, source)
        body = render(text) if text else f'<div class="todo">Not yet rewritten for this level; showing the original.</div>{expert}'
        out += f'<div class="v v-{level}">{body}</div>'
    return out


def _lines(text) -> str:
    """Inline text that keeps its line breaks."""
    return inline(text).replace("\n\n", "<br><br>").replace("\n", "<br>")


def _level_bar(record: dict, live: bool = False) -> str:
    if live:  # while the panel works there is only its own wording; your level is written after the checkpoint
        mine = record.get("reading_level") if record.get("reading_level") in levels.LEVELS else "expert"
        stops = "".join(f'<label for="lv-expert">{levels.NAMES[x]}</label>' if x == "expert" else
                        f'<span class="off" title="Ready after the checkpoint">{levels.NAMES[x]}</span>' for x in levels.LEVELS)
        hint = ("You're reading the panel's own words as they come in." if mine == "expert" else
                f"You're reading the panel's own words as they come in. The “{levels.NAMES[mine]}” version is written after the checkpoint.")
        return f'<div class="levelbar"><b>How well do you know this field?</b><div class="seg">{stops}</div><span class="muted">{hint}</span></div>'
    stops = "".join(f'<label for="lv-{level}">{levels.NAMES[level]}</label>' for level in levels.LEVELS)
    hint = "Further left explains more. Expert shows the panel's own words."
    if not record.get("levels"):
        hint = (f'Easier versions aren\'t written yet. In Claude, run <code>/quorum:level {escape(str(record.get("project", "")))} '
                f'newcomer {escape(str(record.get("id", "")))}</code>')
    return f'<div class="levelbar"><b>How well do you know this field?</b><div class="seg">{stops}</div><span class="muted">{hint}</span></div>'


def _verdict(w: dict) -> str:
    if w.get("verified"):
        return '<span class="pill good">✓ found in a paper index</span>' + (' <span class="pill">in your sources</span>' if w.get("in_library") else "")
    if w.get("in_library"):
        return '<span class="pill">your file</span>'
    if w.get("checked"):
        return '<span class="pill bad">✗ could not verify</span>'
    return '<span class="pill wait">not checked</span>'


def _decisions(record: dict) -> str:
    out = []
    for d in reversed(record.get("decisions", [])):
        plan, sets = d.get("plan") or {}, d.get("results") or []
        results = markdown_tables(benchmark.results_markdown(plan, sets[-1]["parsed"])) if sets and plan.get("applicable") else '<p class="muted">No results received yet.</p>'
        prompt = f'<p class="muted">Experiment prompt: <code>{escape(d["experiment_prompt_path"])}</code></p>' if d.get("experiment_prompt_path") else ""
        out.append(f'<div class="card"><span class="pill good">Approved by you · {escape(str(d.get("approved_at", "")))}</span>'
                   f'<div class="position" style="margin-top:10px">{inline(d.get("outcome", ""))}</div>{prompt}{results}</div>')
    return "".join(out)


def _hyp_state(h: dict):
    """(css class, pill) for where a hypothesis stands. Only the human's call settles it."""
    if h["call"] and h["call"]["call"] != "open":
        c = h["call"]["call"]
        kind = {"accepted": "good", "rejected": "bad"}.get(c, "wait")
        return c, f'<span class="pill {kind}">{c} by you</span>'
    if h["reading"]:
        return "", f'<span class="pill wait">code reading: {escape(h["reading"]["verdict"])}</span>'
    return "", '<span class="pill">untested</span>'


def hypotheses_cards(record: dict) -> str:
    """The hypotheses as one table: each one, when to accept or reject it, how it is tested, and, once results are in, what they show."""
    rows, tags, settled = [], [], False
    for h in knowledge.hypotheses_view(record):
        _, pill = _hyp_state(h)
        key = f"hyp.{h['id']}"
        fixed = ' <span class="pill">fixed at approval</span>' if h["fixed"] else ""
        test = ""
        if h["treatment"] and h["baseline"]:
            on = f" on {', '.join(h['benchmarks'])}" if h["benchmarks"] else ""
            test = f'{escape(h["treatment"])} against {escape(h["baseline"])}{escape(on)}'
        result = ""
        if h["reading"]:
            result = f'<b>{escape(h["reading"]["verdict"])}</b>{value(h["reading"]["lines"])}'
        if h["call"] and h["call"].get("reason"):
            result += f'<p><b>Your reason:</b> {inline(h["call"]["reason"])}</p>'
        settled = settled or bool(result)
        tags.append((pill, fixed))
        rows.append((f'<td><b>{escape(h["id"])}</b><br>{{tags}}</td><td class="position">{_voiced(record, key + ".statement", h["statement"], inline)}</td>'
                     f'<td>{_voiced(record, key + ".accept_if", h["accept_if"], prose)}</td><td>{_voiced(record, key + ".reject_if", h["reject_if"], prose)}</td>'
                     f'<td>{test}</td>', result))
    if not rows:
        return ""
    # a tag every row shares says nothing row by row: say it once above the table
    same = [len(set(t[i] for t in tags)) == 1 and tags[0][i] for i in (0, 1)]
    if len(rows) == 1:
        same = [False, False]
    rows = [(cells.replace("<br>{tags}", "".join(t[i] for i in (0, 1) if not same[i]) and "<br>" + "".join(t[i] for i in (0, 1) if not same[i])), result) for (cells, result), t in zip(rows, tags)]
    said = [x for x in (same[0] and "are " + re.sub("<[^>]+>", "", tags[0][0]).strip().lower(), same[1] and "were fixed when you approved the plan") if x]
    note = f"All {len(rows)} " + " and ".join(said) if said and len(rows) > 1 else ""
    head = '<th></th><th>Hypothesis</th><th><span class="pill good">Accept if</span></th><th><span class="pill bad">Reject if</span></th><th>Test</th>' + ("<th>What the results show</th>" if settled else "")
    body = "".join(f"<tr>{cells}{f'<td>{result}</td>' if settled else ''}</tr>" for cells, result in rows)
    out = (f'<p class="muted">{note}.</p>' if note else "") + f'<div class="card"><div class="scroll"><table class="hyps"><tr>{head}</tr>{body}</table></div>'
    if settled:
        out += '<p class="muted">The results column is a conservative comparison of the reported intervals, not the plan\'s statistical test.</p>'
    if any(d.get("results") for d in record.get("decisions", [])):  # settled against results, never before
        out += '<p class="muted">To settle one, reply for example <code>accept H1</code> or <code>reject H2 because …</code></p>'
    return out + "</div>"


def glossary_list(entries: list) -> str:
    out = []
    for category, members in knowledge.glossary_groups(entries):
        rows = "".join(f'<dt id="term-{n}">{escape(e["term"])}</dt><dd>{escape(e["meaning"])}'
                       + (f' <span class="muted">Also: {escape(", ".join(e["also"]))}</span>' if e["also"] else "") + "</dd>"
                       for n, e in members)
        out.append(f'<h3>{escape(category)} <span class="muted">{len(members)}</span></h3><div class="card"><dl>{rows}</dl></div>')
    return "".join(out)


def mark_terms(html: str, entries: list) -> str:
    """Underlines each glossary term the first time it appears in a section, with its meaning on hover."""
    index = {}
    for n, e in enumerate(entries):
        for t in [e["term"]] + e["also"]:
            index.setdefault(escape(t).lower(), (n, e["meaning"]))
    if not index:
        return html
    terms = sorted(index, key=len, reverse=True)
    originals = {escape(t).lower(): escape(t) for e in entries for t in [e["term"]] + e["also"]}
    # acronyms and codes must match their case; ordinary words may start a sentence
    parts = [re.escape(originals[t]) if re.search(r"[A-Z].*[A-Z0-9]|\d", originals[t]) else f"(?i:{re.escape(originals[t])})" for t in terms]
    pattern = re.compile(r"(?<![\w&-])(?:" + "|".join(parts) + r")(?![\w])")
    skip, seen, out = 0, set(), []

    def wrap(m):
        n, meaning = index[m.group(0).lower()]
        if n in seen:
            return m.group(0)
        seen.add(n)
        return f'<a class="term" href="#term-{n}" title="{escape(meaning)}">{m.group(0)}</a>'

    for piece in re.split(r"(<[^>]+>)", html):
        tag = re.match(r"<(/?)([a-z0-9]+)", piece)
        if tag:
            if tag.group(2) in ("a", "h1", "h2", "summary", "th", "dl", "svg"):
                skip += -1 if tag.group(1) else 1
            if not tag.group(1) and (tag.group(2) == "section" or 'class="v ' in piece):
                seen = set()
        elif not skip and piece:
            piece = pattern.sub(wrap, piece)
        out.append(piece)
    return "".join(out)


def _switches(record: dict, live: bool = False) -> str:
    level = record.get("reading_level") if record.get("reading_level") in levels.LEVELS and not live else "expert"
    return "".join(f'<input type="radio" class="lvr" name="lv" id="lv-{x}"{" checked" if x == level else ""}>' for x in levels.LEVELS if x == "expert" or not live)


def _sections(record: dict):
    """Every full section of a session: [(anchor, title, html)], the stops inside them, and the glossary."""
    rec = record.get("recommendation") or {}
    lit = record.get("literature") or {}
    plan = record.get("benchmark_plan") or {}
    sections = []  # (anchor, title, html)

    if record.get("decisions"):
        sections.append(("decision", "Decision", _decisions(record)))


    takes, talk, stops = "", "", []  # stops: (anchor, label, colour, section) shown under their section in the rail
    rounds = _dicts(record.get("rounds"))
    for k, rnd in enumerate(rounds, start=1):
        name = f"Round {rnd.get('n', k)}"
        mine = "".join(f'<div id="r{k}-{j}">{_take(t, record, f"r{k}.take{j}")}</div>' for j, t in enumerate(_dicts(rnd.get("takes"))))
        if rnd.get("guidance"):
            mine = _bubble("You", "", rnd["guidance"], True) + mine
        here = len(stops)
        stops += [(f"r{k}-{j}", str(t.get("persona", "?")), _person(t.get("persona"))[1], "takes") for j, t in enumerate(_dicts(rnd.get("takes")))]
        turns = _dicts(rnd.get("discussion"))
        said = "".join(_bubble(t.get("persona", "?"), t.get("to"), t.get("text"), i % 2 == 1, record, f"r{k}.turn{i}") for i, t in enumerate(turns))
        if len(rounds) > 1:  # with more than one round, each section says which round
            mine, said = (f'<h3 id="r{k}">{name}</h3>{mine}' if mine else ""), (f'<h3 id="r{k}-talk">{name}</h3>{said}' if said else "")
            stops[here:here] = [(f"r{k}", name, "#4f46e5", "takes")] * bool(mine)  # the round's heading before its people
            stops += [(f"r{k}-talk", name, "#4f46e5", "discussion")] * bool(said)
        else:
            mine, said = (f'<div id="r{k}">{mine}</div>' if mine else ""), (f'<div id="r{k}-talk">{said}</div>' if said else "")
        takes, talk = takes + mine, talk + said
    if takes:
        sections.append(("takes", "Independent takes", takes))
    if talk:
        sections.append(("discussion", "Discussion", talk))

    # The recommendation and its plan, once: in short, why, the experiment, and everything else folded away.
    bars, words = chartview.build(record), benchmark.words(plan)
    label = {"benchmarks": words["measures"], "ethics_and_safety": "Ethics and safety", "compute_axis": words["cost"]}
    block = lambda k, v: _block(label.get(k) or str(k).replace("_", " ").capitalize(), v, True)
    lab = bool(plan) and not benchmark.is_computational(plan)
    short = ("summary", record["plain_summary"]) if record.get("plain_summary") else ("rec.summary", rec.get("summary", ""))
    body = f'<div class="card hero"><div class="label">In short</div>{_voiced(record, short[0], short[1], prose)}</div>' if levels.text_of(short[1]) else ""
    if levels.text_of(rec.get("reasoning")):
        body += f'<div class="card">{_by("Orchestrator", "Why")}{_voiced(record, "rec.reasoning", rec.get("reasoning"), prose)}</div>'
    main = ["conditions", "benchmarks", "success_criteria"] + (["design", "ethics_and_safety"] if lab else [])
    if plan.get("applicable") is False:
        body += f'<div class="card">{_by("Tinker", "The experiment")}<p>No experiment applies. {inline(plan.get("why_not", ""))}</p></div>'
    elif plan or bars:
        body += f'<div class="card">{_by("Tinker", "The experiment · designed by Tinker")}{bars}{"".join(block(k, plan[k]).replace("</h3>", "</h3>" + CONDITIONS_NOTE, 1) if k == "conditions" else block(k, plan[k]) for k in main if plan.get(k))}</div>'
    more = "".join(block(k, v) for k, v in plan.items() if k not in main + ["applicable", "objective", "why_not", "study_type"] and v not in (None, "", [], {}))
    for heading, key in (("How it differs from prior work", "differentiation"), ("How your notes shaped it", "context_alignment"),
                         ("Where the panel disagreed", "disagreements"), ("Open questions", "open_questions"), ("What was dropped, and why", "dropped")):
        if levels.text_of(rec.get(key)):
            more += f"<h3>{heading}</h3>" + _voiced(record, f"rec.{key}", rec.get(key), prose, lambda v: prose(v) if isinstance(v, str) else value(v))
    if more:
        body += f'<div class="card"><details><summary>More detail: the full plan, where the panel disagreed, open questions</summary>{more}</details></div>'
    if body:
        sections.append(("plan", f"Recommendation and study plan · {plan.get('study_type')}" if lab else "Recommendation and plan", body))

    mapped = mapview.build(record, _hyp_state)
    if lit and not mapped:
        mapped = (f'<div class="card muted">No knowledge map yet for this session. In Claude, run <code>/quorum:map '
                  f'{escape(str(record.get("project", "")))} {escape(str(record.get("id", "")))}</code>.</div>')
    papers = _by("Lexi", "Mapped by Lexi") + mapped if mapped else ""
    works = _dicts(lit.get("works"))
    if lit:
        found = sum(1 for w in works if w.get("verified"))
        papers += f'<div class="card">{prose(lit.get("landscape"))}{_block("Gaps", lit.get("gaps"))}</div>'
        if works:
            rows = "".join(f'<div class="work">{_verdict(w)} <a href="{escape(mapview.paper_url(w)[0])}" target="_blank" rel="noopener">'
                           f'{"open paper" if mapview.paper_url(w)[1] == "open" else "search for it"} ↗</a><div><b>{inline(w.get("citation", ""))}</b></div>'
                           f'<div class="muted">{inline(w.get("what_it_did", ""))}</div></div>' for w in works)
            papers += f'<div class="card"><details><summary>{len(works)} papers · {found} found by code in a paper index</summary>{rows}</details></div>'
    art = _dicts(record.get("prior_art"))
    if art:
        def _vclass(v):
            v = str(v).lower()
            return "good" if v.startswith("novel") else "bad" if "covered" in v else "wait"
        rows = "".join(
            f'<tr><td><b>{inline(c.get("idea", ""))}</b></td><td>{inline(c.get("closest_prior_work", ""))} {inline(c.get("link", ""))}</td>'
            f'<td>{inline(c.get("overlap", ""))}</td><td>{inline(c.get("difference", ""))}</td>'
            f'<td><span class="pill {_vclass(c.get("verdict", ""))}">{escape(str(c.get("verdict", "?")))}</span> {_verdict(c)}</td></tr>' for c in art)
        sections.append(("prior", "Prior art", _by("Lexi", "Checked by Lexi") +  # checked once the plan is made, so it comes after it
                         '<div class="card"><p class="muted">Lexi searched for the closest published work on the recommended direction and the others the group '
                         'seriously considered, so you can see what is new and what is already done.</p><div class="scroll"><table><tr><th>Direction</th><th>Closest prior work</th>'
                         f'<th>Already does</th><th>What is different</th><th>Verdict</th></tr>{rows}</table></div></div>'))
    if papers:  # the map of what exists comes right after the answer
        spot = next((i + 1 for i, s in enumerate(sections) if s[0] == "decision"), 0)
        sections.insert(spot, ("papers", "Literature map", papers))
        cards = hypotheses_cards(record)
        if cards:
            sections.insert(spot + 1, ("hypotheses", "Hypotheses", cards))

    facts = record.get("fact_check") or {}
    if facts.get("verified") or facts.get("flagged"):
        sections.append(("checks", "Fact check", _by("Verity", "Checked by Verity") + '<div class="two">'
                         f'<div class="card"><span class="pill good">Confirmed</span>{value(facts.get("verified"))}</div>'
                         f'<div class="card"><span class="pill bad">Flagged</span>{value(facts.get("flagged"))}</div></div>'))

    glossary = knowledge.normalize_glossary(record)
    if record.get("notes_summary"):
        sections.append(("notes", "Your notes", f'<div class="card">{prose(record["notes_summary"])}</div>'))
    if glossary:
        sections.append(("glossary", "Glossary", glossary_list(glossary)))
    elif sections:
        sections.append(("glossary", "Glossary", f'<div class="card muted">No glossary yet. In Claude, run <code>/quorum:map '
                         f'{escape(str(record.get("project", "")))} {escape(str(record.get("id", "")))}</code>.</div>'))
    return sections, stops, glossary


CONDITIONS_NOTE = '<p class="muted">Each condition is one setup the experiment runs; the names are the labels used in the code and the results file.</p>'
FOLDED = {"glossary", "decision"}  # sections that start closed


def session_fragment(record: dict, live: bool = False) -> str:
    """The full sections, for the browser app to show on its own page (styled by scoped_css).
    live: the session is still forming, so only the panel's own words (Expert) and no "no glossary yet"."""
    sections, _, glossary = _sections(record)
    if live:
        sections = [s for s in sections if s[0] != "glossary" or glossary]
    body = "".join(f'<details class="sec" id="{a}" data-t="{escape(t)}"{"" if a in FOLDED else " open"}><summary><h2>{t}</h2></summary>{h}</details>' for a, t, h in sections)
    body = mark_terms(body, glossary).replace('<use href="#av-', '<use href="/avatars.svg#av-')  # the app loads the drawings as a file
    return f'{_switches(record, live)}<div class="sv">{_level_bar(record, live)}{body}</div>'


def scoped_css() -> str:
    """The session page's styles, limited to the app's .sv box. Page-level rules are left out."""
    css = re.sub(r"@media[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", _CSS_A + _CSS_B)
    out = []
    for sel, rules in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        keep = []
        for one in sel.split(","):
            one = one.strip()
            if not one or re.match(r"^(\*|html|body|nav|\.shell|main|header|footer|h1|\.cast|\.member|\.av\.big)\b", one):
                continue
            keep.append(one.replace("~.shell", "~.sv") if one.startswith("#lv-") else one if one.startswith(".lvr") else ".sv " + one)
        if keep:
            out.append(",".join(keep) + "{" + rules + "}")
    return "\n".join(out)


def session_html(record: dict, run: str = "") -> str:
    """`run` is the browser app's run behind this session: the page it serves then has the answer box on it.
    A saved file can't take an answer, so it says what to type in Claude instead."""
    switches = _switches(record)
    sections, stops, glossary = _sections(record)
    nav = ""
    for anchor, title, _ in sections:
        nav += f'<li><a href="#{anchor}"><i></i>{title}</a></li>'
        for a, label, c, under in stops:
            if under == anchor:
                if label.startswith("Round "):  # a round reads like a section; the people in it stay small
                    nav += f'<li><a href="#{a}"><i></i>{escape(label)}</a></li>'
                    continue
                dot = avatars.avatar(label, "face") if avatars.key(label) in avatars.FACES else "<i></i>"
                nav += f'<li><a class="sub" style="--c:{c}" href="#{a}">{dot}{escape(label)}</a></li>'
    def fold(anchor, title, html):
        return f'<section id="{anchor}"><details class="sec"{"" if anchor in FOLDED else " open"}><summary><h2>{title}</h2></summary>{html}</details></section>'

    body = mark_terms("".join(fold(*s) for s in sections), glossary)
    status = str(record.get("status", ""))
    waiting = status in ("proposed", "follow-up proposed")
    if run or waiting:  # last on the page and in the rail
        nav += '<li><a href="#call"><i></i>Your call</a></li>'
        body += fold("call", "Your call", f'<div id="act" data-run="{escape(run)}"></div>' if run else
                     '<div class="card"><p>Reply in the Claude session with <code>approve</code>, <code>approve Sage</code>, or what to change.</p></div>')
    own = " 'self'" if run else ""  # the app's own script and styles, and talking to the app: nothing from anywhere else
    policy = f"default-src 'none'; style-src 'unsafe-inline'{own}; script-src 'sha256-{SCRIPT_HASH}'{own}" + ("; connect-src 'self'" if run else "")
    return ("<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f'<meta http-equiv=Content-Security-Policy content="{policy}">'
            f"<title>{escape(str(record.get('question', 'Quorum')))[:80]}</title><style>{CSS}</style>"
            f"{'<link rel=stylesheet href=/answer.css>' if run else ''}</head><body>"
            f'{avatars.SPRITE}{switches}<div class="shell"><nav><b>Quorum</b><ol>{nav}</ol></nav><main>{_level_bar(record)}<header>'
            f'<span class="pill {"wait" if waiting else "good"}">{escape(status)}</span>'
            f"<h1>{inline(record.get('question', '(no question)'))}</h1>"
            f'<div class="muted">{escape(str(record.get("project", "")))} · session {escape(str(record.get("id", "")))} · updated {escape(str(record.get("updated", "")).replace("T", " "))}</div>'
            f"{_cast()}</header>{body}<footer>{escape(ONE_FAMILY)} Built by code from the saved session record.</footer></main></div>"
            f"<script>{SCRIPT}</script>{'<script src=/app.js></script>' if run else ''}</body></html>")
