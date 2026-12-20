import io,re,math,hashlib,shutil,threading
from itertools import groupby
from importlib.util import find_spec
import numpy as np
import pdfplumber
import pypdfium2 as pdfium
from PIL import ImageFilter

LOCK=threading.RLock()
TYPES={'C':'Column','W':'Wall','D':'Door'}
def digest(b):return hashlib.sha256(b).hexdigest()
def ocr_ready():return bool(shutil.which('tesseract') and find_spec('pytesseract'))

def viewport(point,size,zoom,rotation,offset=(0,0),inverse=False):
    w,h=size;x,y=point;dx,dy=offset
    if rotation not in (0,90,180,270) or zoom<=0:raise ValueError('Invalid viewport')
    if inverse:
        x,y=(x-dx)/zoom,(y-dy)/zoom
        return {0:(x,y),90:(y,h-x),180:(w-x,h-y),270:(w-y,x)}[rotation]
    X,Y={0:(x,y),90:(h-y,x),180:(w-x,h-y),270:(y,w-x)}[rotation]
    return X*zoom+dx,Y*zoom+dy

def native(point,box):
    return point[0]-box[0],box[3]-point[1]

def validate(raw):
    if not raw.startswith(b'%PDF-') or b'%%EOF' not in raw[-2048:]:raise ValueError('Expected PDF with a valid trailer')
    with LOCK:
        try:
            with pdfium.PdfDocument(raw) as doc:
                if not 1<=len(doc)<=12:raise ValueError('Use 1 to 12 pages')
                for i in range(len(doc)):
                    w,h=doc.get_page_size(i)
                    if not (50<=min(w,h) and max(w,h)<=2500 and w*h<=3000000):raise ValueError('Unsupported sheet dimensions')
        except pdfium.PdfiumError:raise ValueError('Encrypted or malformed PDF') from None
    if re.search(rb'/Encrypt\b',raw):raise ValueError('Encrypted PDF')

def render(raw,n=1,limit=1600):
    with LOCK,pdfium.PdfDocument(raw) as doc:
        page=doc[n-1]
        scale=min(limit/max(page.get_size()),2)
        return page.render(scale=scale,draw_annots=False).to_pil().convert('RGB').copy()

def png(image):
    b=io.BytesIO();image.save(b,format='PNG');return b.getvalue()

def box(o):return [float(o[k]) for k in ('x0','top','x1','bottom')]
def centre(b):return ((b[0]+b[2])/2,(b[1]+b[3])/2)
def span(points):
    x,y=zip(*points);return [min(x),min(y),max(x),max(y)]

def raster(im,w,h):
    arr=np.asarray(im.convert('L'))
    details={'method':'scan','ocr':'not installed','edges':int((np.asarray(im.convert('L').filter(ImageFilter.FIND_EDGES))>120).sum())}
    if find_spec('cv2'):
        import cv2
        contours,_=cv2.findContours((arr<120).astype('uint8'),cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
        details['contours']=[cv2.boundingRect(c) for c in contours if cv2.contourArea(c)>100][:80]
    if ocr_ready():
        import pytesseract
        try:
            data=pytesseract.image_to_data(im,timeout=8,output_type=pytesseract.Output.DICT)
            words=[]
            for i,t in enumerate(data['text'][:1500]):
                if t.strip():
                    x,y,dx,dy=[data[k][i] for k in ['left','top','width','height']]
                    words.append(dict(text=t,x0=x*w/im.width,top=y*h/im.height,x1=(x+dx)*w/im.width,bottom=(y+dy)*h/im.height,quality=float(data['conf'][i])))
            details.update(ocr='Tesseract',words=words)
        except Exception:details['ocr']='OCR failed or timed out'
    return details

def extract(raw,role):
    validate(raw);pages=[]
    with pdfplumber.open(io.BytesIO(raw)) as doc:
        for n,p in enumerate(doc.pages,1):
            w,h=float(p.width),float(p.height)
            if len(p.chars)>60000 or len(p.lines)+len(p.rects)+len(p.curves)>20000:raise ValueError('Too many PDF primitives')
            words=p.extract_words(extra_attrs=['fontname'])
            meta=dict(method='native',words=words)
            if len(words)<3:
                meta=raster(render(raw,n),w,h);words=meta.pop('words',[])
            chunks=[]
            for _,ws in groupby(words,key=lambda z:round(z['top']/5)):
                line=list(ws);bounds=span([v for z in line for v in (box(z)[:2],box(z)[2:])])
                chunks.append(dict(text=' '.join(z['text'] for z in line)[:500],box=bounds,id=f'{role}:{n}:t{len(chunks)}'))
            text=' '.join(z['text'] for z in words)
            sheet=re.search(r'\bSHEET\s+([\w-]+)',text,re.I)
            rev=re.search(r'\bREV\s+([\w-]+)',text,re.I)
            refs={z['text']:centre(box(z)) for z in words if re.fullmatch('GRID[0-9]+',z['text'])}
            shapes=[]
            for o in p.rects+p.curves:
                path=o.get('path',[])
                if o['fill'] and len(path)==5 and [q[0] for q in path]==['m','l','l','l','h']:
                    pts=o['pts'][:4]
                    if abs(math.dist(pts[0],pts[2])-math.dist(pts[1],pts[3]))<.05:
                        shapes.append(pts)
            page=dict(id=f'{role}:{n}',role=role,n=n,hash=digest(raw),w=w,h=h,rotation=p.rotation,
                      sheet=sheet.group(1) if sheet else None,revision=rev.group(1) if rev else None,
                      title=next((v['text'] for v in chunks if 'PLAN' in v['text']),None),
                      chunks=chunks,refs=refs,shapes=shapes,lines=[o['pts'] for o in p.lines],**meta)
            page['words']=words
            page['unsupported']=bool(p.rotation or p.cropbox!=p.mediabox)
            pages.append(page)
    return pages

def calibrate(page):
    anchors=[]
    for z in page['words']:
        if not re.fullmatch(r'\d+(?:\.\d+)?',z['text']):continue
        unit=next((u for u in page['words'] if u['text'] in ('mm','m') and abs(u['top']-z['top'])<4 and 0<=u['x0']-z['x1']<8),None)
        if not unit:continue
        X,Y=(unit['x1']+z['x0'])/2,z['bottom']+2
        for a,b in page['lines']:
            length=math.dist(a,b)
            if length>40 and math.dist(((a[0]+b[0])/2,(a[1]+b[1])/2),(X,Y))<5:
                m=float(z['text'])*(.001 if unit['text']=='mm' else 1)
                if m>0:anchors.append(dict(endpoints=[a,b],m=m,ratio=m/length,box=box(z)))
                break
    ratios=[a['ratio'] for a in anchors]
    valid=len({tuple(a['endpoints'][0]) for a in anchors})>=2 and max(ratios)/min(ratios)<=1.01
    return dict(anchors=anchors,scale=sum(ratios)/len(ratios) if valid else None,status='verified' if valid else 'missing or conflicting anchors')

def detect(page):
    page.update(entities=[],issues=[],calibration=calibrate(page))
    if page['unsupported'] or page['method']!='native':
        page['calibration']=dict(scale=None,anchors=[],status='unsupported view')
        page['issues'].append('Scan or page rotation/crop • geometry withheld')
        return
    used=set()
    for z in page['words']:
        key=z['text']
        if not re.fullmatch('[WCD][0-9]+',key):continue
        options=[]
        for i,pts in enumerate(page['shapes']):
            a,b,c,d=pts;w=math.dist(a,b);h=math.dist(b,c)
            if min(w,h)<3:continue
            ratio=max(w,h)/min(w,h)
            if not {'W':ratio>5,'C':ratio<2 and max(w,h)<31,'D':ratio<1.1 and 31<=w<=60}[key[0]]:continue
            distance=math.dist(((c[0]+d[0])/2,(c[1]+d[1])/2),(centre(box(z))[0],z['bottom']+2))
            if distance<6:options.append((i,w,h,pts))
        if len(options)!=1 or options[0][0] in used or any(e['label']==key for e in page['entities']):
            page['issues'].append('Ambiguous geometry '+key);continue
        i,w,h,pts=options[0];used.add(i)
        page['entities'].append(dict(id=page['id']+':'+key,label=key,kind=TYPES[key[0]],points=pts,box=span(pts),label_box=box(z),width=w,height=h,method='printed ID + filled rectangle'))
    for i,pts in enumerate(page['shapes']):
        if i in used:continue
        w,h=math.dist(pts[0],pts[1]),math.dist(pts[1],pts[2])
        if min(w,h)>=10 and max(w,h)<61 and max(w,h)/min(w,h)<2:page['issues'].append('Unassigned rectangular symbol')
    if not page['entities']:page['issues'].append('No supported elements')
    if len(page['entities'])>300:raise ValueError('Too many elements')
