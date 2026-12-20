import base64,sqlite3,json,time,uuid,os,threading,contextlib
from pathlib import Path
from typing import Literal
from pydantic import BaseModel,Field,ConfigDict
from .workflow import run,Provider,digest
from .extraction import validate
from .quantities import parse_boq
from .provider import ROOT

DATA = Path(os.getenv("PLANDELTA_DATA") or os.getenv("PLANTRACE_DATA") or ROOT / "data" / "local").resolve()


def database_path() -> Path:
    """Keep existing review history in place when upgrading."""
    current = DATA / "plandelta.db"
    previous = DATA / "plantrace.db"
    return previous if previous.is_file() and not current.exists() else current


MAX=5*1024*1024
def uid():return uuid.uuid4().hex
class Input(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
class Project(Input):
    name:str=Field(min_length=1,max_length=90)
class Upload(Input):
    role:Literal['A','B','spec','boq']
    name:str=Field(min_length=1,max_length=180)
    data:str=Field(max_length=7000000)
class Start(Input):
    sources:dict[Literal['A','B','spec','boq'],str]
    optin:bool=False
class Review(Input):
    target:str=Field(max_length=150)
    decision:Literal['accept','correct','reject','reopen','release']
    reviewer:str=Field(min_length=1,max_length=80)
    note:str=Field(min_length=1,max_length=600)
    correction:str=Field(default='',max_length=200)
    seq:int=0
class Question(Input):
    question:str=Field(min_length=1,max_length=350)
    optin:bool=False

@contextlib.contextmanager
def db():
    con=sqlite3.connect(database_path(), timeout=10)
    con.row_factory=sqlite3.Row
    con.execute('PRAGMA foreign_keys=ON')
    try:
        with con:yield con
    finally:con.close()

def migrate():
    DATA.mkdir(exist_ok=True,parents=True)
    with db() as c:
        c.execute('PRAGMA journal_mode=WAL')
        c.executescript((ROOT/'backend/schema.sql').read_text())

def one(c,sql,*args):
    row=c.execute(sql,args).fetchone()
    if row is None:raise LookupError('Not found')
    return dict(row)
def many(c,sql,*args):return [dict(v) for v in c.execute(sql,args)]

def project(name,demo=False):
    key=uid()
    with db() as c:c.execute('insert into projects values (?,?,?,?)',(key,name,time.time(),demo))
    return key
def upload(pid,u):
    with db() as c:
        one(c,'select id from projects where id=?',pid)
        try:
            raw=base64.b64decode(u.data,validate=True)
            if not 0<len(raw)<=MAX:raise ValueError('File must be 1 byte to 5 MiB')
            if u.role=='boq':
                if not u.name.lower().endswith(('.csv','.xlsx')) or u.name.lower().endswith('.xlsx')!=raw.startswith(b'PK'):raise ValueError('Expected CSV or XLSX')
                if not parse_boq(raw):raise ValueError('Empty BOQ')
            else:
                if not u.name.lower().endswith('.pdf'):raise ValueError('Expected PDF')
                validate(raw)
        except ValueError:raise
        except Exception:raise ValueError('Unreadable source document') from None
        key=uid();h=digest(raw)
        c.execute('BEGIN IMMEDIATE')
        existing=c.execute('select id from documents where project=? and role=? and hash=?',(pid,u.role,h)).fetchone()
        if existing:return dict(id=existing[0],reused=True)
        with (DATA/key).open('xb') as stream:stream.write(raw)
        c.execute('insert into documents values (?,?,?,?,?,?)',(key,pid,u.role,u.name.replace('\\','/').split('/')[-1],h,time.time()))
        return dict(id=key,reused=False)
def source(c,pid,i):
    d=one(c,'select * from documents where id=? and project=?',i,pid)
    raw=(DATA/d['id']).read_bytes()
    if digest(raw)!=d['hash']:raise ValueError('Source integrity check failed')
    return raw
def queue(pid,start):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        if not {'A','B'}<=start.sources.keys():raise ValueError('Choose revisions A and B')
        for role,i in start.sources.items():one(c,'select id from documents where project=? and role=? and id=?',pid,role,i)
        key=uid();s=json.dumps(start.sources,sort_keys=True)
        row=c.execute("select id from jobs where project=? and sources=? and optin=? and status in ('queued','running')",(pid,s,start.optin)).fetchone()
        if row:return row[0]
        c.execute("insert into jobs(id,project,sources,optin,status,stage,created) values (?,?,?,?,'queued','Waiting',?)",(key,pid,s,start.optin,time.time()))
        return key
def demo():
    from scripts.fixtures import bundle
    pid=project('North Quay Studio',True)
    ids={k:upload(pid,Upload(role=k,name='Studio_'+k+('.csv' if k=='boq' else '.pdf'),data=base64.b64encode(v).decode()))['id'] for k,v in bundle()[0].items()}
    return dict(project=pid,job=queue(pid,Start(sources=ids)))
def work():
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        c.execute("update jobs set status='failed',error='Retry limit reached' where status='running' and lease<? and attempts>=2",(time.time(),))
        job=c.execute("select * from jobs where status='queued' or (status='running' and lease<?) order by created limit 1",(time.time(),)).fetchone()
        if not job:return False
        j=job['id'];attempt=job['attempts']+1
        c.execute("update jobs set status='running',lease=?,attempts=?,stage='Reading PDFs' where id=?",(time.time()+240,attempt,j))
    def progress(stage,r):
        with db() as c:
            if not c.execute("update jobs set stage=?,result=?,lease=? where id=? and attempts=?",(stage,json.dumps(r),time.time()+240,j,attempt)).rowcount:raise ValueError('Expired lease')
    try:
        with db() as c:files={k:source(c,job['project'],i) for k,i in json.loads(job['sources']).items()}
        r=run(files,Provider(DATA,bool(job['optin'])),progress)
        with db() as c:
            if not c.execute("update jobs set status='ready',stage='Review',result=? where id=? and attempts=?",(json.dumps(r),j,attempt)).rowcount:return False
            for k in ['pages','changes','quantities','boq']:
                for v in r[k]:
                    c.execute('insert or replace into records values(?,?,?,?)',(j,k,v['id'],json.dumps(v)))
    except Exception as exc:
        with db() as c:c.execute("update jobs set status='failed',error=? where id=? and attempts=?",(f'{type(exc).__name__} during processing. Check PDF content, supported sheet conventions and file limits.',j,attempt))
    return True
def loop():
    while True:
        try:
            if not work():time.sleep(.35)
        except sqlite3.Error:time.sleep(1)
def start_worker():
    migrate();threading.Thread(target=loop,daemon=True).start()

def detail(c,pid,j):
    job=one(c,'select * from jobs where id=? and project=?',j,pid)
    job['sources']=json.loads(job['sources'])
    r=json.loads(job['result'] or '{}');job['result']=r
    events=many(c,'select * from audit where job=? order by seq',j)
    decisions={e['target']:e for e in events if e['decision']!='release'}
    required=[v['id'] for k in ['changes','quantities'] for v in r.get(k,[])]
    pending=[i for i in required if i not in decisions or decisions[i]['decision']=='reopen']
    blockers=list(r.get('issues',[]))
    for q in r.get('quantities',[]):
        if q['status'] in ['unmeasurable','ambiguous','unmapped','incompatible unit','invalid row','missing row']:blockers.append(q['kind']+' • '+q['status'])
    return dict(**job,audit=events,decisions=decisions,pending=pending,blockers=blockers,
                released=bool(events and events[-1]['decision']=='release' and not blockers and not pending))
def review(pid,j,d):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        job=detail(c,pid,j);r=job['result']
        if job['status']!='ready':raise ValueError('Comparison not ready')
        if d.seq!=(job['audit'][-1]['seq'] if job['audit'] else 0):raise ValueError('Review changed. Refresh before continuing.')
        if d.decision=='release':
            if d.target!='*' or job['pending'] or job['blockers'] or job['released']:raise ValueError('Cannot release this comparison')
            original={'version':r['version']}
        else:
            original=next((v for v in r['changes']+r['quantities'] if v['id']==d.target),None)
            if not original or (d.decision=='correct' and not d.correction):raise ValueError('Check finding ID or enter a correction')
            if original.get('action')=='uncertain' and d.decision=='accept':raise ValueError('Reject or correct uncertain identity')
        c.execute('insert into audit(job,target,decision,reviewer,note,original,correction,config,created) values(?,?,?,?,?,?,?,?,?)',
            (j,d.target,d.decision,d.reviewer,d.note,json.dumps(original),d.correction if d.decision=='correct' else '',r['config'],time.time()))
        return detail(c,pid,j)
