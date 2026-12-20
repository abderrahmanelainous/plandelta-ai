import csv,io,textwrap
from reportlab.pdfgen.canvas import Canvas
from .qa import fmt

def safe(x):
    if not isinstance(x,str):return x
    return "'"+x if x.lstrip().startswith(('=','+','-','@')) or x.startswith(('\t','\n','\r')) else x

def output(job,ext,reviewed):
    if job['status']!='ready' or (reviewed and not job['released']):raise ValueError('Reviewed export requires a current release')
    r=job['result'];label='REVIEWED' if reviewed else 'DRAFT'
    rows=[]
    for v in r['changes']+r['quantities']:
        d=job['decisions'].get(v['id'],{})
        ent='action' in v
        a,b=[(v[k] or {}).get('value') if ent else v[k] for k in 'AB']
        unit=(v['A'] or v['B'])['unit'] if ent else v['unit']
        region=' | '.join(str(v[k]['box']) for k in 'AB' if ent and v[k])
        rows.append([label,job['id'],r['config'],v['id'],v.get('action',v.get('status')),a,b,v['delta'],unit,v.get('boq'),v.get('variance'),','.join(v['evidence']),region,d.get('decision','pending'),d.get('correction',''),d.get('reviewer',''),d.get('note','')])
    if ext=='csv':
        s=io.StringIO();w=csv.writer(s)
        w.writerow('release comparison config finding status A B delta unit BOQ variance sources regions decision correction reviewer note'.split())
        for row in rows:w.writerow(list(map(safe,row)))
        for issue in job['blockers']:w.writerow([label,job['id'],r['config'],'blocker',safe(issue)])
        return s.getvalue().encode('utf-8-sig')
    b=io.BytesIO();c=Canvas(b,pagesize=(595,842));y=0
    c.setTitle('PlanDelta AI - Revision review')
    c.setAuthor('PlanDelta AI')
    def line(text,bold=False):
        nonlocal y
        for s in textwrap.wrap(str(text),98,break_long_words=True):
            if y<55:
                if y:c.showPage()
                c.setFillColor('#12304a');c.rect(0,770,595,72,fill=1,stroke=0)
                c.setFillColor('#63eccd')
                c.setFont('Helvetica-Bold',18)
                c.drawString(35,802,'PlanDelta AI')
                c.setFillColor('#ffffff')
                c.setFont('Helvetica',10)
                c.drawString(35,783,'Drawing Revision Analysis & Quantity Verification')
                c.setFont('Helvetica-Bold',12)
                c.drawRightString(560,797,label)
                c.setFont('Helvetica',9);c.setFillColor('#24455a');c.drawString(35,25,'Synthetic-scope decision support only. No engineering approval, safety certification or costing.')
                y=740
            c.setFont('Helvetica-Bold' if bold else 'Helvetica',10 if bold else 9)
            c.drawString(35,y,s);y-=14
    line('Comparison '+job['id']+'   /   v'+r['version']+'   /   '+r['config'],True)
    for k,h in r['hashes'].items():line(k+'   SHA256   '+h)
    for p in r['pages']:line(f"{p['id']}   {p.get('sheet') or 'Document'}   rev {p.get('revision') or '-'}   {p.get('calibration',{}).get('status','')}")
    for issue in job['blockers']:line('BLOCKED   '+issue,True)
    for row in rows:
        y-=7;line(f'{row[3]}   /   {row[4]}   /   {row[13]}',True)
        line(f'A {fmt(row[5])}   B {fmt(row[6])}   delta {fmt(row[7])} {row[8]}    BOQ {fmt(row[9])}    variance {fmt(row[10])}')
        line('Evidence   '+row[11]+'   '+row[12])
        if row[15]:line('Reviewer '+row[15]+'   '+row[16]+'   Human correction: '+row[14])
    if reviewed:line('Report released by '+job['audit'][-1]['reviewer']+' • '+job['audit'][-1]['note'],True)
    c.save();return b.getvalue()
