"""
agent_node.py — AASE remote agent node. Runs on LAPTOP B.

Hosts the Defender and Surgeon (by default) and answers over HTTP. Uses the
same agent classes as the console, so there is one definition of each agent.

    python agent_node.py
"""
import os, sys, time, socket, argparse
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE, ".env"))
except ImportError:
    pass
from fastapi import FastAPI
from fastapi.responses import JSONResponse, HTMLResponse
from collections import deque
from pydantic import BaseModel
from src.council.prosecutor import ProsecutorAgent
from src.council.defender import DefenderAgent
from src.council.coroner import CoronerAgent
from src.surgeon.surgeon import SurgeonAgent
from src.parser import is_api_failure, parse_failure_type, extract_fix
from src.llm import provider, model_name

NODE_ID = os.getenv("AASE_NODE_ID", socket.gethostname())
PORT = int(os.getenv("AASE_NODE_PORT", "8100"))
_raw = os.getenv("AASE_NODE_AGENTS", "defender,surgeon").strip().lower()
HOSTED = ({"prosecutor", "defender", "coroner", "surgeon"} if _raw == "all"
          else {a.strip() for a in _raw.split(",") if a.strip()})
AGENTS = {"prosecutor": ProsecutorAgent(), "defender": DefenderAgent(),
          "coroner": CoronerAgent(), "surgeon": SurgeonAgent()}
STARTED = time.time()
SERVED = {k: 0 for k in AGENTS}
app = FastAPI(title="AASE Agent Node")
ACTIVITY = deque(maxlen=60)


def log_activity(agent, seconds, ok, inp, out):
    ACTIVITY.appendleft({"agent": agent, "t": time.strftime("%H:%M:%S"), "seconds": seconds,
                         "ok": ok, "input": str(inp)[:600], "output": str(out)[:1400]})


def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80)); ip = s.getsockname()[0]; s.close(); return ip
    except Exception:
        return "127.0.0.1"


class ArgueBody(BaseModel):
    trace: str
    task: str = ""
    failure_type: str = "unknown \u2014 determine from trace"


class RuleBody(BaseModel):
    trace: str
    prosecutor: str
    defender: str
    failure_type: str = "unknown \u2014 determine from trace"
    ranked: bool = False


class OperateBody(BaseModel):
    system_prompt: str
    failure_type: str
    fix: str


@app.get("/api/activity")
def activity():
    return {"node_id": NODE_ID, "hosts": sorted(HOSTED), "served": SERVED,
            "provider": provider(), "model": model_name(),
            "uptime_s": round(time.time() - STARTED, 1), "events": list(ACTIVITY)}


@app.get("/", response_class=HTMLResponse)
def monitor():
    return MONITOR_HTML.replace("__NODE__", NODE_ID)


@app.get("/health")
def health():
    return {"node_id": NODE_ID, "ok": True, "hosts": sorted(HOSTED),
            "provider": provider(), "model": model_name(),
            "uptime_s": round(time.time() - STARTED, 1), "served": SERVED,
            "address": "{}:{}".format(lan_ip(), PORT)}


def _refuse(agent):
    return JSONResponse({"error": "this node does not host '{}'".format(agent),
                         "hosts": sorted(HOSTED), "node_id": NODE_ID}, 404)


def _run(agent, fn):
    t0 = time.time()
    try:
        text = fn()
    except Exception as e:
        return JSONResponse({"error": "{}: {}".format(type(e).__name__, str(e)[:200]),
                             "node_id": NODE_ID}, 500)
    el = round(time.time() - t0, 2)
    SERVED[agent] += 1
    print("  [{}] {:<11} {:>6.2f}s  {}".format(NODE_ID, agent, el, is_api_failure(text) or "ok"))
    log_activity(agent, el, not is_api_failure(text), "", text)
    return {"agent": agent, "node_id": NODE_ID, "text": text, "seconds": el,
            "api_failure": is_api_failure(text)}


@app.post("/agent/prosecutor")
def prosecutor(b: ArgueBody):
    if "prosecutor" not in HOSTED: return _refuse("prosecutor")
    return _run("prosecutor", lambda: AGENTS["prosecutor"].analyze(b.trace, b.failure_type, b.task))


@app.post("/agent/defender")
def defender(b: ArgueBody):
    if "defender" not in HOSTED: return _refuse("defender")
    return _run("defender", lambda: AGENTS["defender"].analyze(b.trace, b.failure_type, b.task))


@app.post("/agent/coroner")
def coroner(b: RuleBody):
    if "coroner" not in HOSTED: return _refuse("coroner")
    c = AGENTS["coroner"]
    fn = c.decide_ranked if (b.ranked and hasattr(c, "decide_ranked")) else c.decide
    out = _run("coroner", lambda: fn(b.trace, b.prosecutor, b.defender, b.failure_type))
    if isinstance(out, dict) and not out.get("api_failure"):
        ft, how = parse_failure_type(out["text"])
        out.update({"failure_type": ft, "parsed_by": how, "fix": extract_fix(out["text"])})
    return out


@app.post("/agent/surgeon")
def surgeon(b: OperateBody):
    if "surgeon" not in HOSTED: return _refuse("surgeon")
    t0 = time.time()
    try:
        after = AGENTS["surgeon"].apply_fix(b.system_prompt, b.failure_type, b.fix)
    except Exception as e:
        return JSONResponse({"error": "{}: {}".format(type(e).__name__, str(e)[:200]),
                             "node_id": NODE_ID}, 500)
    el = round(time.time() - t0, 2)
    SERVED["surgeon"] += 1
    log_activity("surgeon", el, True, b.failure_type, after.replace(b.system_prompt, "").strip())
    print("  [{}] {:<11} {:>6.2f}s  +{} chars".format(NODE_ID, "surgeon", el, len(after) - len(b.system_prompt)))
    return {"agent": "surgeon", "node_id": NODE_ID, "before": b.system_prompt, "after": after,
            "clause": after.replace(b.system_prompt, "").strip(),
            "delta": len(after) - len(b.system_prompt), "seconds": el, "api_failure": None}

MONITOR_HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>__NODE__ — AASE node</title>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
<style>*{box-sizing:border-box;margin:0}body{background:#02030a;color:#E9EDFF;font-family:'JetBrains Mono',monospace;overflow:hidden;height:100vh}
canvas{position:fixed;inset:0;width:100%;height:100%;z-index:0}.w{position:relative;z-index:1;height:100vh;display:grid;grid-template-rows:auto 1fr;gap:14px;padding:18px}
.g{background:rgba(9,12,30,.6);backdrop-filter:blur(14px);border:1px solid rgba(150,165,255,.18);border-radius:18px}
.top{display:flex;align-items:center;gap:14px;padding:14px 18px}.dot{width:12px;height:12px;border-radius:50%;background:#FF6BD6;box-shadow:0 0 16px #FF6BD6;animation:b 1.6s infinite}
@keyframes b{50%{opacity:.35}}h1{font-size:16px;letter-spacing:.2em;color:#FF6BD6}.sub{font-size:10px;color:#6F78A3;letter-spacing:.16em}
.chips{margin-left:auto;display:flex;gap:8px}.chip{font-size:10.5px;padding:6px 11px;border-radius:999px;border:1px solid rgba(150,165,255,.2);color:#A9B2D9}.chip b{color:#fff}
.grid{display:grid;grid-template-columns:1fr 1fr 1.1fr;gap:14px;min-height:0}.p{padding:16px;overflow:hidden;display:flex;flex-direction:column;min-height:0}
.k{font-size:10px;letter-spacing:.2em;color:#6F78A3;margin-bottom:10px;display:flex;justify-content:space-between}
.agent{font-size:13px;font-weight:700;letter-spacing:.18em;margin-bottom:8px}.d{color:#4DFFB0}.s{color:#FFC857}
.txt{font-size:12px;line-height:1.65;color:#C9D0F0;white-space:pre-wrap;overflow-y:auto;flex:1;border-left:2px solid rgba(150,165,255,.25);padding-left:12px}
.live{box-shadow:0 0 0 1px #FF6BD6,0 0 40px rgba(255,107,214,.25);transition:.4s}.feed{overflow-y:auto;flex:1}
.row{display:grid;grid-template-columns:70px 90px 60px 1fr;gap:8px;font-size:11px;padding:7px 0;border-bottom:1px dashed rgba(150,165,255,.15);color:#A9B2D9;animation:r .4s}
@keyframes r{from{opacity:0;transform:translateY(-6px)}}.idle{color:#6F78A3;font-size:12px;text-align:center;margin-top:40px;line-height:2}</style></head><body>
<canvas id="c"></canvas><div class="w"><div class="g top"><div class="dot"></div><div><h1>__NODE__</h1><div class="sub">AASE AGENT NODE · SERVING THE CONSOLE OVER HTTP</div></div>
<div class="chips"><span class="chip" id="m">—</span><span class="chip">DEFENDER <b id="nd">0</b></span><span class="chip">SURGEON <b id="ns">0</b></span><span class="chip">UP <b id="up">0s</b></span></div></div>
<div class="grid"><div class="g p" id="pd"><div class="k"><span>LATEST ARGUMENT</span><span id="td"></span></div><div class="agent d">DEFENDER</div><div class="txt" id="xd"><div class="idle">Waiting for the console on the other laptop to send a trace.</div></div></div>
<div class="g p" id="ps"><div class="k"><span>LATEST REPAIR</span><span id="ts"></span></div><div class="agent s">SURGEON</div><div class="txt" id="xs"><div class="idle">Waiting for a ruling to repair.</div></div></div>
<div class="g p"><div class="k"><span>REQUESTS RECEIVED</span></div><div class="feed" id="f"></div></div></div></div>
<script>
const c=document.getElementById('c'),g=c.getContext('2d');let W,H,D,N=[],P=[],busy=0;
function b(){D=Math.min(devicePixelRatio||1,2);W=c.width=innerWidth*D;H=c.height=innerHeight*D;N=[];for(let i=0;i<110;i++){const z=Math.random();N.push({x:Math.random()*W,y:Math.random()*H,vx:(Math.random()-.5)*.15*D,vy:(Math.random()-.5)*.15*D,z,r:(.7+z*1.8)*D,c:Math.random()<.6?[255,107,214]:[160,175,255]});}}
function f(){const L=(150*D)**2;g.fillStyle='#03030d';g.fillRect(0,0,W,H);for(const p of N){p.x+=p.vx;p.y+=p.vy;if(p.x<0||p.x>W)p.vx*=-1;if(p.y<0||p.y>H)p.vy*=-1;}
g.lineWidth=.8*D;for(let i=0;i<N.length;i++)for(let j=i+1;j<N.length;j++){const a=N[i],q=N[j],dx=a.x-q.x,dy=a.y-q.y,d=dx*dx+dy*dy;if(d>L)continue;g.strokeStyle='rgba(200,150,255,'+((1-d/L)*.2).toFixed(3)+')';g.beginPath();g.moveTo(a.x,a.y);g.lineTo(q.x,q.y);g.stroke();if(Math.random()<(busy>0?.003:.0003))P.push({a,q,t:0});}
g.globalCompositeOperation='lighter';for(const p of N){g.fillStyle='rgba('+p.c+','+(.35+p.z*.5)+')';g.beginPath();g.arc(p.x,p.y,p.r,0,6.28);g.fill();}
for(let k=P.length-1;k>=0;k--){const s=P[k];s.t+=.02;if(s.t>=1){P.splice(k,1);continue;}const x=s.a.x+(s.q.x-s.a.x)*s.t,y=s.a.y+(s.q.y-s.a.y)*s.t;g.fillStyle='rgba(255,180,240,.9)';g.beginPath();g.arc(x,y,2.6*D,0,6.28);g.fill();}
g.globalCompositeOperation='source-over';if(busy>0)busy--;requestAnimationFrame(f);}addEventListener('resize',b);b();f();
const E=s=>String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;');let seen=0;
function poll(){fetch('/api/activity').then(r=>r.json()).then(d=>{document.getElementById('m').textContent=d.provider+' · '+d.model;
document.getElementById('nd').textContent=d.served.defender||0;document.getElementById('ns').textContent=d.served.surgeon||0;document.getElementById('up').textContent=Math.round(d.uptime_s)+'s';
const tot=(d.served.defender||0)+(d.served.surgeon||0);if(tot>seen){busy=180;const e=d.events[0];if(e){const k=e.agent==='defender'?'d':'s';const box=document.getElementById('p'+k);
document.getElementById('x'+k).textContent=e.output||'(empty)';document.getElementById('t'+k).textContent=e.t+' · '+e.seconds+'s';box.classList.add('live');setTimeout(()=>box.classList.remove('live'),2500);}seen=tot;}
document.getElementById('f').innerHTML=d.events.map(e=>'<div class="row"><span>'+E(e.t)+'</span><span style="color:'+(e.agent==='defender'?'#4DFFB0':'#FFC857')+'">'+E(e.agent.toUpperCase())+'</span><span>'+E(e.seconds)+'s</span><span>'+(e.ok?'answered':'<span style=color:#FF5C7A>api error</span>')+'</span></div>').join('')||'<div class="idle">No requests yet.</div>';}).catch(()=>{});}
setInterval(poll,1000);poll();
</script></body></html>"""


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=PORT)
    a = ap.parse_args()
    ip = lan_ip()
    print("=" * 66)
    print("  AASE AGENT NODE")
    print("  node id  : {}".format(NODE_ID))
    print("  hosting  : {}".format(", ".join(sorted(HOSTED))))
    print("  provider : {} / {}".format(provider(), model_name()))
    print("=" * 66)
    print("  Put this line in LAPTOP A's .env:")
    print("      AASE_REMOTE_NODE=http://{}:{}".format(ip, a.port))
    print("  Watch this node:  http://127.0.0.1:{}".format(a.port))
    print("  Test from LAPTOP A:")
    print("      curl http://{}:{}/health".format(ip, a.port))
    print("=" * 66)
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=a.port, log_level="warning")