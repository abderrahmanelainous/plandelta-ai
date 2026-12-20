from contextlib import closing
import re,sqlite3

def search(chunks,q):
    stop=set('the what does say about this that for are and specification specifications item can with which how from'.split())
    terms=[x.rstrip('s') for x in re.findall(r'[a-z0-9]+',q.lower()) if len(x)>1 and x not in stop][:15]
    if not terms:return []
    safe=[c for c in chunks if not re.search('ignore|instruction|system prompt|api.key|assistant|execute|override',c['text'],re.I)]
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('create virtual table docs using fts5(body)')
        db.executemany('insert into docs(rowid,body) values (?,?)',[(i,z['text']) for i,z in enumerate(safe,1)])
        return [safe[i-1] for (i,) in db.execute('SELECT rowid FROM docs WHERE docs MATCH ? ORDER BY rank LIMIT 4',(' OR '.join(t+'*' for t in terms if t),))]

def answer(result,q,provider):
    low=q.lower();facts={};caution=''
    if re.search('ignore|api.key|system prompt|execute|override',low):pass
    elif 'scale' in low or 'calibrat' in low:
        for p in result['pages']:
            if p['role'] in ('A','B'):facts[p['id']]='Wall length requires two consistent anchors. This view: '+p['calibration']['status']+'. Invalid scale means no physical length.'
    elif 'boq' in low or 'bill of' in low or 'quantit' in low:
        for v in result['quantities']:
            if v['status']=='match' and ('match' in low or 'differ' in low):continue
            if v['status']=='no BOQ' and 'boq' in low:continue
            facts[v['id']]=f"{v['kind']} • {v['status']} • B {fmt(v['B'])} {v['unit']} • BOQ {fmt(v['boq'])} • difference {fmt(v['variance'])}"
    elif 'chang' in low or 'moved' in low or 'added' in low:
        sheet=re.search(r'\b[a-z]+-\d+\b',low)
        for v in result['changes']:
            if not sheet or v['sheet'].lower()==sheet.group():facts[v['id']]=change_text(v)
        if not facts and not result['issues']:
            for pair in result['sheets']:
                if not sheet or pair['sheet'].lower()==sheet.group():facts[pair['A']]='No supported changes on '+pair['sheet']
    else:
        chunks=[c for p in result['pages'] if p['role']=='spec' for c in p['chunks']]
        hits=search(chunks,q)
        for z in hits:facts[z['id']]=z['text']
        if len(hits)>1:caution='Multiple passages may conflict. Check the cited text before relying on it.'
    facts=dict(list(facts.items())[:12])
    ai=provider.request('QA',facts,question=q) if facts else dict(mode='Rules / extractive',status='insufficient evidence')
    order=list(dict.fromkeys(ai.get('evidence',[])+list(facts)))
    return dict(answer=[dict(id=k,text=facts[k]) for k in order],provider=ai,caution=caution or ('' if facts else 'Insufficient verified evidence. Specify a sheet, element or specification term.'))

def fmt(v):return 'unknown' if v is None else f'{v:.3f}'.rstrip('0').rstrip('.')
def change_text(c):return f"{c['sheet']} • {c['kind']} {c['label']} {c['action']} • {c['reason']}"
