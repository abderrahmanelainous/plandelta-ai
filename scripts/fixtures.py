"""Fictional drawings. Only this module and the scorer know the fixture grammar."""
import io, json, random, argparse
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
import pypdfium2 as pdfium

W,H=840,640

def layout(seed,case):
    r=random.Random(seed)
    x=r.randint(265,305)
    y=r.randint(306,342)
    z=r.randint(522,561)
    a=dict(W1=[97,107,644,7],W2=[97,512,644,7],W3=[97,114,7,398],
           W4=[734,114,7,398],W5=[x,114,6,145],W6=[z,114,6,145],
           W7=[104,y,140,6],W8=[335,y,170,6],W9=[591,y,143,6],
           W10=[x,394,6,118],W11=[z,394,6,118],C1=[169,189,16,16],
           C2=[432,190,16,16],C3=[685,433,16,16],D1=[x+6,259,40,40],
           D2=[z+6,259,40,40],D3=[x+6,354,40,40],D4=[z+6,354,40,40])
    if seed%3==1: a.update(C5=[641,184,18,18])
    if seed%3==2: a.update(W12=[412,422,6,90])
    b={k:v[:] for k,v in a.items()}
    edits={'W8':'resized','D2':'moved','C2':'resized','C4':'added','C3':'removed'}
    use={'mixed':list(edits),'wall':['W8'],'door':['D2'],'column':['C2'],'add_remove':['C4','C3'],'scan':['W8'],'missing':['W8'],'conflict':['W8'],'duplicate':['W8'],'lost_refs':['W8'],'renumber':['W8']}.get(case,[])
    if 'W8' in use:b['W8'][2]+=r.randint(31,65)
    if 'D2' in use:b['D2'][0]+=r.randint(38,70)
    if 'C2' in use:b['C2']=[428,186,24,24]
    if 'C4' in use:b['C4']=[133,431,18,18]
    if 'C3' in use:del b['C3']
    return a,b,{k:edits[k] for k in use}

def draw(c,items,rev,sheet,case,seed):
    c.saveState()
    def stroke(s,w=1):
        c.setStrokeColor(s);c.setLineWidth(w)
    def line(x,y,X,Y):c.line(x,H-y,X,H-Y)
    def rect(x,y,w,h,fill=0):c.rect(x,H-y-h,w,h,fill=fill)
    def note(x,y,s,size=10,bold=False,color='#29405a',center=False):
        c.setFillColor(color);c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
        (c.drawCentredString if center else c.drawString)(x,H-y,s)
    stroke('#8197a8',.7);rect(18,18,804,604)
    note(38,46,'NORTH QUAY    /    STUDIO  04',14,True)
    note(551,46,f'SHEET {sheet}    REV {rev}',15,True)
    note(38,590,'GROUND FLOOR PLAN',17,True)
    note(38,608,'ARCHITECTURE     /     FICTIONAL TRAINING SET',9)
    note(565,591,'01     FLOOR   /   00',12,True)
    note(565,606,'VERIFY DIMENSIONS ON SITE',9)
    line(18,563,822,563);line(550,563,550,622)
    if rev=='B' and case in ('shift','rotate','scale','mixed','rerender'):
        c.translate(W/2+6,H/2-4)
        k={'scale':.91,'mixed':.983,'rerender':.995}.get(case,1)
        c.scale(k,k)
        if case=='rotate':c.rotate(2.3)
        c.translate(-W/2,-H/2)
    stroke('#a5b7c4',.55)
    for i,x in enumerate([100,items['W5'][0]+3,items['W6'][0]+3,737]):
        c.setDash(4,4);line(x,91,x,535);c.setDash()
        c.circle(x,H-82,9);note(x,85,'ABCD'[i],9,True,center=True)
    for i,y in enumerate([110,items['W7'][1]+3,515]):
        c.setDash(4,4);line(77,y,765,y);c.setDash()
        c.circle(65,H-y,9);note(65,y+3,str(i+1),9,True,center=True)
    if case!='lost_refs' or rev=='A':
        for i,(x,y) in enumerate([(75,79),(765,79),(75,538),(765,538)]):
            stroke('#244761');line(x-5,y,x+5,y);line(x,y-5,x,y+5)
            note(x+6,y-4,f'GRID{i+1}',7,True)
    if case!='missing' or rev=='A':
        for i,(x,y,d) in enumerate([(117,544,200),(478,544,250)]):
            stroke('#4e718a',.7);line(x,y,x+d,y)
            for X in (x,x+d):line(X-4,y+4,X+4,y-4)
            m=d*25+(900 if i and rev=='B' and case=='conflict' else 0)
            note(x+d/2,y-4,f'{m} mm',10,True,center=True)
    # Thin furnishings and glazed openings are contextual, never measured.
    for x,y,name in [(193,228,'STUDIO'),(415,228,'WORKSPACE'),(640,228,'LOUNGE'),
                     (192,403,'MEETING'),(392,403,'OFFICE'),(641,403,'ARCHIVE')]:
        note(x,y,name,11,True,'#587388',True)
        note(x,y+13,'LEVEL  00',7,False,'#718699',True)
        stroke('#91a6b3',.8)
        Y=138 if y<300 else 464
        rect(x-54,Y,108,24);line(x,Y,x,Y+24)
        for X in (x-30,x+30):c.roundRect(X-10,H-Y-39,20,14,4)
    for key,(x,y,w,h) in items.items():
        stroke('#18314b',1.1)
        if key[0]=='D':
            c.setFillColor('#ffffff');rect(x,y,w,h,1)
            stroke('#ffffff',2);line(x+1,y,x+w,y);line(x+w,y,x+w,y+h-1)
            stroke('#254667',1.2);c.arc(x-w,H-y-2*h,x+w,H-y,0,90)
        else:
            c.setFillColor('#213b55' if key[0]=='W' else '#55768b');rect(x,y,w,h,1)
        note(x+w/2,y-4,key,9,True,center=True)
    for x in (132,355,604):
        stroke('#466380',.8);c.setFillColor('#ffffff')
        for y in (107,512):
            rect(x,y,88,7,1);line(x,y+3.5,x+88,y+3.5)
    stroke('#284962',1.1);line(786,155,786,117);line(780,131,786,117);line(792,131,786,117)
    note(786,110,'N',10,True,center=True)
    c.restoreState();c.showPage()

def pdf(drawer):
    buf=io.BytesIO();c=Canvas(buf,pagesize=(W,H),invariant=1);drawer(c);c.save()
    return buf.getvalue()

def bundle(seed=42,case='mixed'):
    a,b,changes=layout(seed,case)
    truth={'seed':seed,'case':case,'A':a,'B':b,'changes':changes,
           'expected':{r:{'Wall':sum(max(w,h)*.025 for k,(x,y,w,h) in v.items() if k.startswith('W')),
                          'Door':sum(k.startswith('D') for k in v),'Column':sum(k.startswith('C') for k in v)}
                       for r,v in [('A',a),('B',b)]},'anchors_mm':[5000,6250]}
    files={}
    for rev,items in [('A',a),('B',b)]:
        ids=['A-102' if rev=='B' and case=='renumber' else 'A-101']
        if rev=='B' and case=='duplicate':ids*=2
        files[rev]=pdf(lambda c:[draw(c,items,rev,s,case,seed) for s in ids])
        if case=='scan':
            doc=pdfium.PdfDocument(files[rev]);im=doc[0].render(scale=1.25).to_pil().convert('L');doc.close()
            rng=random.Random(seed)
            for _ in range(4000):im.putpixel((rng.randrange(im.width),rng.randrange(im.height)),rng.randrange(140,255))
            files[rev]=pdf(lambda c:c.drawImage(ImageReader(im),0,0,W,H))
    def spec(c):
        for i,t in enumerate(['NORTH QUAY / PROJECT NOTES','Walls follow the full marked centreline including glazing.',
                              'Door D2 requires a clear swing zone.','Columns use a rectangular section. Verify dimensions on site.',
                              'Door D2 requires a restricted swing zone.' if case=='conflict' else 'Archive glazing uses frosted glass.']):
            c.drawString(70,H-80-i*32,t)
    files['spec']=pdf(spec)
    files['boq']=b'item_id,label,quantity,unit,revision\n01,Wall,72000,mm,B\n02,Door,4,ea,B\n03,Column,4,ea,B\n'
    return files,truth

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=42);p.add_argument('--case',default='mixed')
    args=p.parse_args();root=Path('data/generated')/f'{args.seed}-{args.case}';root.mkdir(exist_ok=True,parents=True)
    files,t=bundle(args.seed,args.case)
    for k,v in files.items():(root/(k+('.csv' if k=='boq' else '.pdf'))).write_bytes(v)
    (root/'truth.json').write_text(json.dumps(t,indent=2))
    print(root)
