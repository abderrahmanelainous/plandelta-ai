"""Optional ASGI entry point reusing the same services and SQLite schema."""
from contextlib import asynccontextmanager
from fastapi import FastAPI,Request,Response
from fastapi.responses import JSONResponse
from alembic.config import Config
from alembic import command
from . import store as s
from .api import dispatch,allowed

@asynccontextmanager
async def lifespan(app):
    s.DATA.mkdir(parents=True,exist_ok=True)
    command.upgrade(Config('alembic.ini'),'head')
    s.start_worker()
    yield

app=FastAPI(title='PlanTrace AI',version='1.0',lifespan=lifespan)
@app.middleware('http')
async def guard(req:Request,call_next):
    if not allowed(req.headers,req.method):return JSONResponse({'error':'Use localhost'},403)
    if req.method=='POST' and not req.headers.get('content-length','').isdigit():return Response(status_code=411)
    if int(req.headers.get('content-length',0))>7100000:return Response(status_code=413)
    res=await call_next(req);res.headers['Cache-Control']='no-store'
    return res

def serve(req,body=None):
    code,data,mime=dispatch(req.method,req.url.path,body.model_dump() if body else {})
    return Response(data,status_code=code,headers={'content-type':mime})
@app.post('/api/projects')
def create(req:Request,body:s.Project):return serve(req,body)
@app.post('/api/demo')
def demo(req:Request):return serve(req)
@app.post('/api/projects/{pid}/documents')
def upload(pid:str,req:Request,body:s.Upload):return serve(req,body)
@app.post('/api/projects/{pid}/jobs')
def queue(pid:str,req:Request,body:s.Start):return serve(req,body)
@app.post('/api/projects/{pid}/jobs/{jid}/ask')
def ask(pid:str,jid:str,req:Request,body:s.Question):return serve(req,body)
@app.post('/api/projects/{pid}/jobs/{jid}/review')
def review(pid:str,jid:str,req:Request,body:s.Review):return serve(req,body)
@app.get('/api/projects')
@app.get('/api/metrics')
@app.get('/api/health')
def core(req:Request):return serve(req)
@app.get('/api/projects/{pid}')
def project(pid:str,req:Request):return serve(req)
@app.get('/api/projects/{pid}/jobs/{jid}')
def comparison(pid:str,jid:str,req:Request):return serve(req)
@app.get('/{path:path}')
def other(path:str,req:Request):return serve(req)
