import os,json,re
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pydantic import ValidationError
from . import store as s
from .provider import status,Provider,ROOT
from .extraction import render,png,ocr_ready
from .export import output
from .qa import answer
from .workflow import VERSION

def route(method,path,body=None):
    if method=='GET' and path=='/api/health':return dict(version=VERSION,ocr=ocr_ready(),provider=status())
    if method=='GET' and path=='/api/metrics':
        file=ROOT/'evaluation/metrics.json'
        return json.loads(file.read_text('utf8')) if file.exists() else {}
    if path=='/api/demo' and method=='POST':return s.demo()
    if path=='/api/projects':
        if method=='POST':return dict(id=s.project(s.Project.model_validate(body).name))
        with s.db() as c:return s.many(c,'select * from projects order by created desc')
    match=re.fullmatch(r'/api/projects/([a-f0-9]{32})(?:/(.*))?',path)
    if not match:raise LookupError
    pid,rest=match.groups()
    if method=='POST':
        if rest=='documents':return s.upload(pid,s.Upload.model_validate(body))
        if rest=='jobs':return dict(id=s.queue(pid,s.Start.model_validate(body)))
    with s.db() as c:
        project=s.one(c,'select * from projects where id=?',pid)
        if not rest and method=='GET':
            return dict(**project,documents=s.many(c,'select * from documents where project=? order by created desc',pid),jobs=s.many(c,'select id,status,stage,created from jobs where project=? order by created desc',pid))
        m=re.fullmatch(r'jobs/([a-f0-9]{32})(?:/(.+))?',rest or '')
        if not m:raise LookupError
        j,op=m.groups()
        job=s.detail(c,pid,j)
        if method=='GET':
            if not op:return job
            view=re.fullmatch(r'preview/(A|B|spec)/([1-9]\d?)',op)
            if view:
                role,n=view.groups()
                if not any(p['id']==role+':'+n for p in job['result'].get('pages',[])):raise LookupError
                return png(render(s.source(c,pid,job['sources'][role]),int(n))),'image/png'
            export=re.fullmatch(r'(draft|reviewed)\.(pdf|csv)',op)
            if export:
                state,ext=export.groups()
                return output(job,ext,state=='reviewed'),'application/pdf' if ext=='pdf' else 'text/csv'
        if method=='POST' and op=='review':return s.review(pid,j,s.Review.model_validate(body))
        if method=='POST' and op=='ask':
            if job['status']!='ready':raise ValueError('Analysis is not complete')
            q=s.Question.model_validate(body)
            return answer(job['result'],q.question,Provider(s.DATA,q.optin and job['optin']))
    raise LookupError

def dispatch(method,path,body=None):
    try:
        if path.startswith('/api/'):
            val=route(method,path,body)
            if isinstance(val,tuple):return 200,*val
            return 200,json.dumps(val,allow_nan=False).encode(),'application/json'
        if method!='GET':raise LookupError
        folder=ROOT/'frontend'
        if (folder/'dist/index.html').is_file():folder=folder/'dist'
        if path=='/':path='/index.html'
        if not re.fullmatch('/(?:assets/)?[a-zA-Z0-9_-]+\\.(html|js|css|svg)',path):raise LookupError
        file=folder/path[1:]
        if not file.is_file():raise LookupError
        return 200,file.read_bytes(),{'.js':'text/javascript','.css':'text/css','.html':'text/html','.svg':'image/svg+xml'}[file.suffix]+'; charset=utf-8'
    except LookupError:code,msg=404,'Unknown project, comparison or source'
    except ValidationError as exc:code,msg=422,'Check '+str(exc.errors()[0]['loc'])+' • '+exc.errors()[0]['msg']
    except (ValueError,UnicodeError) as exc:code,msg=400,str(exc)[:140]
    except Exception:code,msg=500,'Processing failed. Check local storage and input files.'
    return code,json.dumps({'error':msg}).encode(),'application/json'

def allowed(headers,method):
    host=headers.get('Host','')
    origin=headers.get('Origin')
    remote=os.getenv('PLANDELTA_PRIVATE_HOST') or os.getenv('PLANTRACE_PRIVATE_HOST','')
    if remote and re.fullmatch(r'[a-z0-9-]+\.app\.github\.dev',remote) and host in {remote,'localhost:8765','127.0.0.1:8765'} and (not origin or origin=='https://'+remote):
        return method!='POST' or headers.get('Content-Type','').split(';')[0]=='application/json'
    return bool(re.fullmatch(r'(?:127\.0\.0\.1|localhost)(?::\d+)?',host) and (not origin or origin in ['http://'+host,'https://'+host]) and (method!='POST' or headers.get('Content-Type','').split(';')[0]=='application/json'))

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if not allowed(self.headers,self.command):return self.send_error(403)
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<=n<=7100000:return self.send_error(413)
            body=json.loads(self.rfile.read(n)) if n else {}
        except (ValueError,RecursionError):return self.send_error(400)
        code,data,mime=dispatch(self.command,urlsplit(self.path).path,body)
        self.send_response(code);self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'")
        if mime in ('application/pdf','text/csv'):self.send_header('Content-Disposition','attachment; filename="PlanDelta-'+self.path.split('/')[-1]+'"')
        self.send_header('Content-Length',str(len(data)));self.end_headers()
        try:self.wfile.write(data)
        except OSError:pass
    do_POST=do_GET
    def log_message(self,*args):pass
if __name__=='__main__':
    s.start_worker()
    port=int(os.getenv('PLANDELTA_PORT') or os.getenv('PLANTRACE_PORT','8765'))
    print(f'PlanDelta AI at http://127.0.0.1:{port}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
