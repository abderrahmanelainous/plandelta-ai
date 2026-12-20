import math,itertools
import numpy as np
from .extraction import render,centre,span

def transform(p,m):
    x,y=p;a,b,tx,ty=m
    return a*x-b*y+tx,b*x+a*y+ty

def fit(x,y):
    p=np.array([complex(*z) for z in x]);q=np.array([complex(*z) for z in y])
    u=p-p.mean()
    k=np.vdot(u,q-q.mean())/max(np.vdot(u,u).real,1e-9)
    d=q.mean()-p.mean()*k
    return list(map(float,[k.real,k.imag,d.real,d.imag]))

def estimate(x,y,w,h,method):
    if len(x)<3:return None
    x=np.array(x);y=np.array(y)
    def errors(m):return np.linalg.norm(np.array([transform(p,m) for p in x])-y,axis=1)
    best=[]
    for i,j in itertools.islice(itertools.combinations(range(len(x)),2),150):
        if math.dist(x[i],x[j])<w*.12:continue
        idx=np.flatnonzero(errors(fit(x[[i,j]],y[[i,j]]))<2.5)
        if len(idx)>len(best):best=idx
    if len(best)<(10 if method=='ORB' else 3) or len(best)/len(x)<.68:return None
    m=fit(x[best],y[best]);s=math.hypot(*m[:2]);angle=math.degrees(math.atan2(m[1],m[0]))
    cov=float(np.prod(np.ptp(x[best],axis=0))/(w*h))
    rmse=float(np.sqrt(np.mean(errors(m)[best]**2)))
    if cov<.15 or not .72<s<1.35 or abs(angle)>10 or rmse>1.6:return None
    return dict(matrix=m,scale=s,angle=angle,inliers=len(best),matches=len(x),rmse=rmse,coverage=cov,method=method)

def align(a,b,files):
    keys=sorted(a['refs'].keys() & b['refs'].keys())
    out=estimate([b['refs'][k] for k in keys],[a['refs'][k] for k in keys],b['w'],b['h'],'GRID')
    if out:return out
    try:import cv2
    except ImportError:return None
    def features(p):
        im=np.asarray(render(files[p['role']],p['n']).convert('L'))
        mask=np.zeros_like(im);h,w=mask.shape
        mask[h//7:6*h//7,w//9:8*w//9]=255
        k,d=cv2.ORB_create(nfeatures=1200).detectAndCompute(im,mask)
        return [np.array(v.pt)*[p['w']/w,p['h']/h] for v in k],d
    x,dx=features(b);y,dy=features(a)
    if dx is None or dy is None:return None
    pairs=[r[0] for r in cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(dx,dy,k=2) if len(r)==2 and r[0].distance<.72*r[1].distance][:100]
    return estimate([x[z.queryIdx] for z in pairs],[y[z.trainIdx] for z in pairs],b['w'],b['h'],'ORB')

def iou(a,b):
    def area(z):return max(0,z[2]-z[0])*max(0,z[3]-z[1])
    i=area([max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])])
    return i/max(area(a)+area(b)-i,1e-9)

def compare(a,b,reg):
    left,right=a['entities'],b['entities'];n,m=len(left),len(right)
    costs=np.full((n,m+n),.75)
    projected=[span([transform(p,reg['matrix']) for p in e['points']]) for e in right]
    for i,u in enumerate(left):
        for j,v in enumerate(right):
            d=math.dist(centre(u['box']),centre(projected[j]))
            same=u['label']==v['label']
            shape=max(abs(math.log(u[k]/(v[k]*reg['scale']))) for k in ('width','height'))
            if u['kind']!=v['kind'] or shape>.85 or d>(130 if same else 16):
                costs[i,j]=10;continue
            costs[i,j]=(.03 if same else .4)+.23*(1-iou(u['box'],projected[j]))+.2*d/130+.2*shape
    try:
        from scipy.optimize import linear_sum_assignment
        idx=dict(zip(*linear_sum_assignment(costs)))
    except ImportError:
        idx={};taken=set()
        for val,i,j in sorted((costs[i,j],i,j) for i in range(n) for j in range(m) if costs[i,j]<.75):
            if i not in idx and j not in taken:idx[i]=j;taken.add(j)
    findings=[];used=set()
    def add(u,v,action,reason):
        e=u or v
        findings.append(dict(id=a['sheet']+':'+action+':'+e['label'],sheet=a['sheet'],kind=e['kind'],label=e['label'],action=action,A=u,B=v,reason=reason,evidence=[z['id'] for z in [u,v] if z]))
    for i,u in enumerate(left):
        j=idx.get(i,m)
        if j>=m:
            if any(z['label']==u['label'] for z in right):add(u,None,'uncertain','ID exceeds displacement or size gate')
            else:add(u,None,'removed','No compatible element in the revised view')
            continue
        v=right[j];used.add(j)
        if u['label']!=v['label']:add(u,v,'uncertain','Geometry overlaps but printed IDs disagree');continue
        size=max(abs(u[k]-v[k]*reg['scale']) for k in ('width','height'))
        d=math.dist(centre(u['box']),centre(projected[j]))
        if size>(1.5 if u['kind']=='Column' else 2):add(u,v,'resized',f'Matched ID • dimension changed by {size:.2f} registered pt')
        elif d>3:add(u,v,'moved',f'Matched ID • centre shifted {d:.2f} registered pt')
    for j,v in enumerate(right):
        if j not in used:
            if any(u['label']==v['label'] for u in left):continue
            add(None,v,'added','No compatible element in the original view')
    return findings

def pair(pages,files):
    sheets=[];issues=[];changes=[]
    ids=sorted({p['sheet'] for p in pages if p['sheet']})
    for p in pages:
        if not p['sheet']:issues.append(f"{p['id']} • missing sheet identifier")
        issues.extend(p['id']+' • '+s for s in p['issues'])
        if not p['calibration']['scale']:issues.append(p['id']+' • '+p['calibration']['status'])
    for key in ids:
        left,right=([p for p in pages if p['sheet']==key and p['role']==r] for r in 'AB')
        if len(left)!=1 or len(right)!=1:
            issues.append(key+' • '+('duplicate sheet' if max(len(left),len(right))>1 else 'added or renumbered sheet' if right else 'removed or renumbered sheet'));continue
        a,b=left[0],right[0]
        if not a['revision'] or not b['revision'] or a['revision']==b['revision'] or a['title']!=b['title']:
            issues.append(key+' • verify revision or title');continue
        if a['issues'] or b['issues']:continue
        reg=align(a,b,files)
        if not reg:issues.append(key+' • alignment failed');continue
        sheets.append(dict(sheet=key,A=a['id'],B=b['id'],alignment=reg))
        changes.extend(compare(a,b,reg))
    return sheets,changes,issues
