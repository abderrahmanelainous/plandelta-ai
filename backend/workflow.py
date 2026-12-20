import json,time
from typing import TypedDict
from .extraction import extract,detect,render,digest
from .geometry import pair
from .quantities import parse_boq,reconcile
from .provider import Provider,MODEL
from .qa import change_text

VERSION='1.0.0'
STAGES=['Document','Vision','Revision','Quantity','Verification','Reporting']
class State(TypedDict):
    data:dict

def run(files:dict,provider:Provider,progress=lambda *a:None,graph=True):
    hashes={k:digest(v) for k,v in files.items()}
    meta=dict(version=VERSION,model=MODEL,opt_in=provider.consent)
    r=dict(**meta,hashes=hashes,config=digest(json.dumps(meta,sort_keys=True).encode())[:16],trace=[])
    def step(stage):
        start=time.perf_counter()
        ai=dict(mode='Deterministic',status='computed')
        inputs=list(hashes);facts={}
        if stage=='Document':
            r['pages']=[p for k,v in files.items() if k!='boq' for p in extract(v,k)]
            r['boq']=parse_boq(files.get('boq'))
            p=next(v for v in r['pages'] if v['role']=='B')
            facts={c['id']:c['text'] for c in p['chunks'] if 'SHEET' in c['text']}
            if provider.consent and facts:
                im=render(files['B'],limit=1100)
                ai=provider.request(stage,facts,im.crop((0,0,im.width,im.height//5)))
            else:ai=provider.request(stage,facts)
        elif stage=='Vision':
            for p in r['pages']:
                if p['role']!='spec':detect(p)
                for k in ('shapes','lines','words'):p.pop(k,None)
            p=next(v for v in r['pages'] if v['role']=='B')
            if p['issues'] and provider.consent:
                facts={c['id']:c['text'] for c in p['chunks'] if any(k in c['text'] for k in ['W','D','C'])}
                ai=provider.request(stage,facts,render(files['B'],limit=700))
            else:ai['status']='geometry only'
        elif stage=='Revision':
            r['sheets'],r['changes'],r['issues']=pair([p for p in r['pages'] if p['role']!='spec'],files)
        elif stage=='Quantity':
            r['quantities']=reconcile([p for p in r['pages'] if p['role']!='spec'],r['sheets'],r['boq'],r['changes'])
        elif stage=='Verification':
            facts={z['id']:z['kind']+' • '+z['status'] for z in r['quantities']}
            facts.update({v['id']:change_text(v) for v in r['changes']})
            ai=provider.request(stage,facts)
        elif stage=='Reporting':
            facts={v['id']:change_text(v) for v in r['changes']}
            facts.update({v['id']:v['kind']+' • '+v['status'] for v in r['quantities']})
            ai=provider.request(stage,facts)
            r['summary']=ai.get('quotes',list(facts.values())[:3])
        r['trace'].append(dict(stage=stage,inputs=list(facts)[:12] or inputs,ms=round((time.perf_counter()-start)*1000,2),**ai))
        progress(stage,r)
        return {'data':r}
    try:
        if not graph:raise ImportError
        from langgraph.graph import StateGraph,START,END
    except ImportError:
        r['engine']='Sequential'
        for name in STAGES:step(name)
    else:
        r['engine']='LangGraph'
        g=StateGraph(State);last=START
        for name in STAGES:
            def node(state:State,s=name):return step(s)
            g.add_node(name,node);g.add_edge(last,name);last=name
        g.add_edge(last,END);g.compile().invoke({'data':r})
    return r
