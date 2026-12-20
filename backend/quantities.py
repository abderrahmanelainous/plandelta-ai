import csv,io,math,zipfile

def parse_boq(data):
    if not data:return []
    if data.startswith(b'PK'):
        import openpyxl
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if len(z.infolist())>100 or sum(i.file_size for i in z.infolist())>8000000:raise ValueError('Workbook too large')
        wb=openpyxl.load_workbook(io.BytesIO(data),read_only=True,data_only=False)
        try:
            if (wb.active.max_row or 0)>501 or (wb.active.max_column or 0)>12:raise ValueError('Workbook exceeds limits')
            rows=iter(wb.active.values)
            headers=next(rows,())
            records=[dict(zip(headers,row)) for row in rows]
        finally:wb.close()
    else:
        reader=csv.DictReader(io.StringIO(data.decode('utf-8-sig')))
        headers=reader.fieldnames or []
        records=list(reader)
    if not {'item_id','label','quantity','unit'}<=set(headers) or len(records)>500 or len(headers)!=len(set(headers)):raise ValueError('Expected unique item_id,label,quantity,unit columns and up to 500 rows')
    result=[]
    for i,row in enumerate(records):
        def val(k):return str(row.get(k) or '').strip()[:90]
        try:num=float(str(row.get('quantity')).replace(',','.'))
        except ValueError:num=None
        if num is not None and (not math.isfinite(num) or num<0):num=None
        result.append(dict(id=f'boq:{i+2}',item=val('item_id'),label=val('label'),amount=num,unit=val('unit').lower(),revision=val('revision') or 'B'))
    return result

def measure(e,scale):
    if e['kind']!='Wall':return 1
    if not scale:return None
    try:
        from shapely.geometry import LineString
        a,b,c,_=e['points'];length=max(LineString([a,b]).length,LineString([b,c]).length)
    except ImportError:length=max(e['width'],e['height'])
    return length*scale

def difference(a,b):return b-a if None not in (a,b) else None

def reconcile(pages,sheets,boq,changes):
    lines=[];matched=set()
    complete=len(sheets)*2==len(pages) and bool(sheets)
    for p in pages:
        for e in p['entities']:
            e['value']=measure(e,p['calibration']['scale']);e['unit']='m' if e['kind']=='Wall' else 'ea'
    for c in changes:
        c['delta']=difference(*[c[r]['value'] if c[r] else 0 for r in 'AB']) if c['action']!='uncertain' else None
    for kind in ('Wall','Column','Door'):
        unit='m' if kind=='Wall' else 'ea'
        vals={};ids=[]
        for r in 'AB':
            entities=[e for p in pages if p['role']==r for e in p['entities'] if e['kind']==kind]
            ids.extend(e['id'] for e in entities)
            values=[e['value'] for e in entities]
            vals[r]=sum(values) if complete and values and None not in values else None
        candidates=[z for z in boq if z['label'].lower() in [kind.lower(),kind.lower()+'s']]
        matched.update(z['id'] for z in candidates)
        row=candidates[0] if len(candidates)==1 else None
        amount=None
        if None in vals.values():status='unmeasurable'
        elif not candidates:status='missing row' if boq else 'no BOQ'
        elif not row or not row['item'] or sum(t['item']==row['item'] for t in boq)>1:status='ambiguous'
        elif row['amount'] is None or row['revision']!='B':status='invalid row'
        elif row['unit']!=unit and (unit,row['unit'])!=('m','mm'):status='incompatible unit'
        else:
            amount=row['amount']/(1000 if row['unit']=='mm' else 1)
            status='match' if abs(vals['B']-amount)<=(.01 if unit=='m' else 0) else 'mismatch'
        lines.append(dict(id='Q:'+kind,kind=kind,unit=unit,**vals,delta=difference(vals['A'],vals['B']),boq=amount,
                          variance=difference(amount,vals['B']),status=status,evidence=ids+[z['id'] for z in candidates],
                          definition='Full long edge including glazing' if unit=='m' else 'Unique labelled symbols'))
    for row in boq:
        if row['id'] not in matched:lines.append(dict(id='Q:'+row['id'],kind=row['label'],unit=row['unit'],A=None,B=None,delta=None,boq=row['amount'],variance=None,status='unmapped',evidence=[row['id']],definition='No matching category'))
    return lines
