const paths={
 logo:'M2 7 12 2 22 7 12 12Z M2 12 12 17 22 12 M2 17 12 22 22 17',
 folder:'M3 6Q3 4 5 4H10L13 7H21V19H3Z',compare:'M12 2V22 M8 5H3V19H8 M16 5H21V19H16 M6 12H9 M15 12H18',
 table:'M3 4H21V20H3Z M3 10H21 M3 15H21 M10 10V20',
 chat:'M3 4H21V17H11L5 21V17H3Z M8 9H16 M8 13H13',
 review:'M9 5H5V21H19V5H15 M9 3H15V7H9Z M8 13L11 16 16 11',
 chart:'M4 3V20H21 M8 16V12 M13 16V8 M18 16V4',
 settings:'M2 6H8 M12 6H22 M2 18H14 M18 18H22 M8 3H12V9H8Z M14 15H18V21H14Z',
 down:'M6 9L12 15 18 9',right:'M9 6L15 12 9 18',export:'M12 3V15 M7 10L12 15 17 10 M4 15V20H20V15',
 plus:'M4 12H20 M12 4V20',minus:'M4 12H20',fit:'M9 4H4V9 M15 4H20V9 M4 15V20H9 M20 15V20H15',
 check:'M4 12L10 18 20 6',close:'M5 5L19 19 M19 5L5 19',
 target:'M12 2V7 M12 17V22 M2 12H7 M17 12H22 M12 4A8 8 0 1 0 12.01 4',
 file:'M5 3H14L19 8V21H5Z M14 3V9H19 M9 13H15 M9 17H13',
 resized:'M4 10V4H10 M14 20H20V14 M4 4L20 20',
 moved:'M2 12H22 M6 8L2 12 6 16 M18 8L22 12 18 16 M12 2V22 M8 6L12 2 16 6 M8 18L12 22 16 18',
 added:'M4 12H20 M12 4V20',removed:'M4 12H20',uncertain:'M12 6V13 M12 17V18',
 clock:'M12 3A9 9 0 1 0 12.01 3 M12 7V12L16 14',
 cloud:'M5 18A4 4 0 0 1 5 10A7 7 0 0 1 19 10A4 4 0 0 1 19 18Z',
 spark:'M11 3L13 10 20 12 13 14 11 21 9 14 2 12 9 10Z M19 2V7 M16.5 4.5H21.5',
 upload:'M12 17V3 M6 9L12 3 18 9 M4 16V21H20V16',
 eye:'M2 12Q12 -3 22 12Q12 27 2 12 M12 9A3 3 0 1 0 12.01 9'}
const I=k=>'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[k]+'"/></svg>'
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;")
export const fmt=(n,unit='')=>n==null?'—':Number(n.toFixed(3))+' '+unit
const opts=(arr,v)=>arr.map(([k,s])=>'<option value="'+esc(k)+'" '+(k===v?'selected':'')+'>'+esc(s)+'</option>').join('')
const btn=(act,title,icon='',style='',extra='')=>`<button class="${style}" data-act="${esc(act)}" ${extra}>${icon?I(icon):''}${title}</button>`
const icon=(a,k,t)=>btn(a,'',k,'icon',`title="${t}" aria-label="${t}"`)
const nav={folder:'Projects',compare:'Compare',table:'Quantities',chat:'Ask PlanDelta',review:'Review log',chart:'Benchmark'}
const colors={resized:'#1665d8',moved:'#8542bb',added:'#00865e',removed:'#d64337',uncertain:'#995004'}
const $=q=>document.querySelector(q)
const modal=$('#dialog')
let root,project,job,pair,result,health,projects=[],view='compare',mode='overlay',filter='all',selected='',zoom=1,dx=0,dy=0,idx=0,metrics,loading=false,qa,timer
const path=()=>'/api/projects/'+project.id
const jobpath=()=>path()+'/jobs/'+job.id
const list=()=>result?.changes.filter(c=>c.sheet===pair?.sheet)||[]
const find=id=>[...result.changes,...result.quantities].find(c=>c.id===id)
function notify(s){$('#toast').textContent=s;clearTimeout(timer);timer=setTimeout(()=>$('#toast').textContent='',4400)}
async function api(url,body){
 const response=await fetch(url,body?{method:'POST',body:JSON.stringify(body),headers:{'Content-Type':'application/json'}}:{})
 if(!response.ok)throw new Error((await response.json().catch(()=>({}))).error||'Request failed ('+response.status+')')
 return response.json()
}
async function openProject(id,jid){
 project=await api('/api/projects/'+id);localStorage.setItem('project',id)
 selected='';filter='all';idx=0;qa=null;zoom=1;dx=dy=0;job=null;result=null;pair=null
 if(!jid)jid=project.jobs[0]?.id
 if(!jid){view='folder';paint();return}
 view='compare'
 do{
  job=await api(path()+'/jobs/'+jid)
  if(['ready','failed'].includes(job.status))break
  paint();await new Promise(r=>setTimeout(r,400))
 }while(true)
 if(job.status==='ready'){result=job.result;pair=result.sheets[0]}
 paint()
}
async function startDemo(){
 const d=await api('/api/demo',{});projects=await api('/api/projects');await openProject(d.project,d.job)
}
function paint(){
 const running=job&&!['failed','ready'].includes(job.status)
 const pane=running?progress():view==='folder'?overview():view==='chart'?benchmark():!result?empty(job?.error||'Choose a project to begin.'):({compare:workspace,table:quantities,chat:ask,review:audit}[view])()
 root.innerHTML=`<div class="shell"><aside><div class="brand"><span>${I('logo')}</span>PlanDelta <small>AI</small></div>
 <div class="section">Workspace</div><nav>${Object.entries(nav).map(([k,v])=>btn('nav:'+k,v,k,view===k?'active':'',(running?'disabled':'')+' aria-label="'+v+'"')).join('')}</nav>
 <div class="bottom">${btn('settings','Provider settings','settings')}<div class="user"><b>AE</b><div>Abderrahman<small>Local reviewer</small></div></div></div></aside>
 <main><header><div class="crumb">${I('folder')}<select id="project" aria-label="Current project" ${running?'disabled':''}>${opts(projects.map(p=>[p.id,p.name]),project?.id)}</select>${I('right')}<span>${nav[view]}</span></div>
 ${btn('settings',job?.result?.trace?.some(t=>t.mode.startsWith('Gemini'))?'Gemini assisted':'Rules mode','cloud','provider')}${btn('nav:folder','New analysis','plus','outline',running?'disabled':'')}</header>
 <div class="body">${pane}</div></main></div>`
}
function title(t,sub,buttons=''){return `<div class="title"><div><h1>${t}</h1><div class="muted">${sub}</div></div><div class="actions">${buttons}</div></div>`}
function exportBtn(){return btn('export','Export','export','primary')}
function empty(t){return `<div class="box empty">${I('file')}<h2>${esc(t)}</h2>${btn('nav:folder','Open projects','folder','primary')}</div>`}
function progress(){return title('Analyzing drawings',esc(project.name))+`<div class="box pad" aria-live="polite"><h2>${esc(job.stage)}</h2><progress max="6" value="${job.result.trace?.length||0}"></progress>${trace()}</div>`}
function trace(){return (job.result.trace||[]).map(t=>`<div class="row"><b>${t.stage}</b> <span>${esc(t.mode)} · ${esc(t.status)} · ${t.ms} ms ${t.tokens!=null?t.tokens+' tokens':''}</span></div>${(t.quotes||[]).map((s,i)=>'<p>'+esc(t.evidence[i])+' · '+esc(s)+'</p>').join('')}`).join('')}
function overview(){
 return title('Projects','Choose a revision pair or import a fictional project.',btn('demo','Load demo','logo','outline')+btn('create','New project','plus','primary'))+
 `<div class="columns"><div class="box pad"><h2>${esc(project?.name)}</h2><p>One PDF per revision, up to 12 sheets each. Maximum 5 MiB per file.</p>
 <form id="upload">${[['A','Revision A'],['B','Revision B'],['spec','Specification · optional'],['boq','Bill of quantities · optional']].map(([k,v])=>{
 const docs=project.documents.filter(d=>d.role===k)
 return `<fieldset><legend>${v}</legend><select name="${k}" aria-label="${v} document">${opts([['',k.length>1?'None':'Choose a document'],...docs.map(d=>[d.id,d.name+' · '+d.hash.slice(0,7)])],docs[0]?.id)}</select><input aria-label="Upload ${v}" type="file" name="file${k}" accept="${k==='boq'?'.csv,.xlsx':'.pdf'}"></fieldset>`}).join('')}
 ${consent()}<p class="muted">New files take precedence over selected documents. Use synthetic plans only.</p>${btn('','Run analysis','compare','primary')}</form></div>
 <div class="box pad"><h2>Analysis history</h2>${project.jobs.map(j=>btn('load:'+j.id,new Date(j.created*1000).toLocaleString()+' · '+j.status,'clock','row')).join('')||'<p>No comparisons yet.</p>'}<h3>Source documents</h3>${project.documents.map(d=>`<p>${esc(d.name)}<small>SHA256 · ${d.hash}</small></p>`).join('')}</div></div>`
}
function consent(){return health.provider.enabled&&health.provider.configured?'<label class="consent"><input type="checkbox" name="optin"> Allow Gemini for these synthetic inputs. API charges may apply.</label>':''}
function sheetImage(role){
 const p=result.pages.find(z=>z.id===pair[role])
 const over=mode==='overlay'
 const [x,y,t,u]=pair.alignment.matrix
 const trans=over&&role==='B'?`matrix(${x} ${y} ${-y} ${x} ${t} ${u})`:''
 return `<g transform="${trans}"><image style="clip-path:${over&&role==='B'?'inset(10% 4% 13% 4%)':'none'}" width="${p.w}" height="${p.h}" href="${jobpath()}/preview/${role}/${p.n}" opacity="${over&&role==='B'?.56:1}"/>
 ${list().map((c,i)=>{
 const e=c[role];if(!e||filter!=='all'&&c.action!==filter)return ''
 const [l,top,r,b]=e.box;const color=colors[c.action]
 const mark=(!over||role==='B'||!c.B)
 return `<g data-act="select:${esc(c.id)}" class="mark" opacity="${selected&&selected!==c.id?.46:1}"><rect x="${l-5}" y="${top-5}" width="${r-l+10}" height="${b-top+10}" rx="3" stroke="${color}" stroke-width="${selected===c.id?4:2.6}" stroke-dasharray="${role==='A'?'6 3':'none'}" fill="${color}" fill-opacity=".23"/>
 ${mark?`<circle cx="${r+7}" cy="${top-7}" r="12" fill="${color}" stroke="white" stroke-width="2"/><text x="${r+7}" y="${top-2}" text-anchor="middle" fill="white" font-size="14" font-weight="700">${i+1}</text>`:''}</g>`
 }).join('')}</g>`
}
function canvas(){
 return `<div class="stage box"><div class="bar"><div class="seg">${btn('mode:overlay','Overlay','logo',mode==='overlay'?'on':'')}${btn('mode:split','Side by side','compare',mode==='split'?'on':'')}</div>
 ${btn('alignment','Aligned','target','aligned')}</div>
 <div class="drawing"><div class="sheets" style="transform:translate(${dx}px,${dy}px) scale(${zoom})">${(mode==='overlay'?['A']:['A','B']).map(r=>{
 const p=result.pages.find(z=>z.id===pair[r])
 return `<div class="paper">${mode==='split'?'<strong>Revision '+r+'</strong>':''}<svg role="img" aria-label="Drawing ${r}" viewBox="0 0 ${p.w} ${p.h}">${sheetImage(r)}${mode==='overlay'?sheetImage('B'):''}</svg></div>`}).join('')}</div>
 <div class="tools">${icon('out','minus','Zoom out')}<b>${Math.round(zoom*100)}%</b>${icon('in','plus','Zoom in')}<i></i>${icon('fit','fit','Fit drawings')}</div></div>
 <div class="legend">${Object.keys(colors).filter(k=>list().some(z=>z.action===k)).map(k=>`<span style="--c:${colors[k]}">${I(k)}${k}</span>`).join('')}<span class="muted">A dashed · B solid</span></div></div>`
}
function workspace(){
 const warnings=job.blockers.length?btn('issues',job.blockers.length+' flags','uncertain','warn'):''
 const head=title('Revision comparison',pair?`<select id="sheet" aria-label="Sheet">${opts(result.sheets.map((s,i)=>[i,s.sheet]),idx)}</select><span class="sep">/</span>${esc(result.pages.find(p=>p.id===pair.A).title||'Drawing')} <span class="sep">·</span> <span class="rev">Rev A → Rev B</span>`:'Sheet pairing needs review',warnings+btn('trace','Run details','clock','outline')+exportBtn())
 if(!pair)return head+`<div class="box pad"><h2>No reliable comparison</h2>${job.blockers.map(s=>'<p>'+esc(s)+'</p>').join('')}${result.pages.map(p=>btn('page:'+p.id,esc(p.id),'file','outline')).join('')}</div>`
 const items=list()
 const c=items.find(v=>v.id===selected)
 return head+`<div class="work">${canvas()}<section class="box findings">
 <div class="panelhead"><h2>Changes <em>${items.length}</em></h2><select aria-label="Filter changes" id="filter">${opts([['all','All types'],...[...new Set(items.map(c=>c.action))].map(k=>[k,k[0].toUpperCase()+k.slice(1)])],filter)}</select></div>
 <div class="scroll">${items.map((v,i)=>{
 if(filter!=='all'&&filter!==v.action)return ''
 const d=job.decisions[v.id],unit=(v.A||v.B).unit
 const info=v.kind==='Wall'?fmt(v.A?.value,unit)+' → '+fmt(v.B?.value,unit):v.action==='moved'?'Position changed':v.action==='resized'?'Section changed':v.action==='added'?'Only in revision B':v.action==='removed'?'Only in revision A':'Check identity'
 return `<button class="finding ${v===c?'chosen':''}" data-act="select:${esc(v.id)}" style="--c:${colors[v.action]}"><b class="num">${i+1}</b><div><b>${v.kind} ${esc(v.label)}</b><small>${info}</small></div><span class="tag">${d&&d.decision!=='reopen'?I('check'):I(v.action)}${v.action}</span></button>`}).join('')||'<p class="pad">No supported changes found.</p>'}
 ${c?details(c):''}</div>
 <div class="reviewfoot"><div class="row"><b>Review progress</b><span>${result.changes.length+result.quantities.length-job.pending.length} / ${result.changes.length+result.quantities.length}</span></div>
 <progress value="${result.changes.length+result.quantities.length-job.pending.length}" max="${result.changes.length+result.quantities.length}"></progress>${btn('nav:review','Open review log','review','outline wide')}</div></section></div>`
}
function changeMeasure(c) {
 const e=c.A||c.B
 if(e.unit!=='m'||c.delta==null)return ''
 const sign=c.delta>0?'+':''
 return '<div class="measure"><span>Length change</span><b>'+sign+fmt(c.delta,'m')+'</b></div>'
}
function details(c){return `<div class="details"><h3>${c.kind} ${esc(c.label)}</h3>${changeMeasure(c)}<p>${esc(c.reason)}</p>${['A','B'].map(k=>c[k]?btn('page:'+c[k].id,'Rev '+k+' · '+esc(c[k].id),'file','link'):'<p>Absent in '+k+'</p>').join('')}<div>${btn('decide:'+c.id,'Review finding','review','primary wide')}</div></div>`}
function quantities(){
 return title('Quantities & BOQ','Revision B minus A · Variance is B minus the bill of quantities.',exportBtn())+
 `<div class="box pad"><div class="overflow"><table><thead><tr>${['Category','Unit','A','B','Delta','BOQ','Variance','Status','Review'].map(x=>'<th>'+x+'</th>').join('')}</tr></thead><tbody>${result.quantities.map(q=>`<tr><td><b>${esc(q.kind)}</b></td><td>${esc(q.unit)}</td>${['A','B','delta','boq','variance'].map(k=>'<td>'+fmt(q[k])+'</td>').join('')}<td><span class="${q.status==='match'?'good':'bad'}">${q.status}</span></td><td>${btn('decide:'+q.id,job.decisions[q.id]?.decision||'Review','review','link')}</td></tr>`).join('')}</tbody></table></div>
 <h3>Calibration</h3>${result.pages.filter(p=>p.calibration).map(p=>btn('page:'+p.id,esc(p.id)+' · '+p.calibration.status+' · '+p.calibration.anchors.length+' anchors','target','outline')).join(' ')}
 <h3>BOQ source rows</h3>${result.boq.map(v=>'<p>'+esc([v.id,v.item,v.label,fmt(v.amount),v.unit,'Rev '+v.revision].join(' · '))+'</p>').join('')||'<p>No BOQ attached.</p>'}</div>`
}
function ask(){return title('Ask PlanDelta','Answers cite records from this comparison.')+`<div class="box pad"><h2>${I('spark')} Evidence search</h2><form id="ask"><div class="actions"><input name="q" required maxlength="350" aria-label="Question" placeholder="Ask about a sheet, quantity or specification…">${btn('','Ask','','primary')}</div>${job.optin?consent():''}</form>
 <div class="examples">${['What changed on sheet A-101?', "Which entries in the BOQ don’t match revision B?",'What does the specification say about door D2?', 'Can we measure a wall if the scale is invalid?'].map(q=>btn('example:'+q,q,'','outline')).join('')}</div>
 ${qa?`<h3>${esc(qa.q)}</h3><p>${esc(qa.provider.mode)} · ${esc(qa.provider.status)}</p><p>${esc(qa.caution)}</p>${qa.answer.map(v=>`<div class="row">${esc(v.text)}${btn('cite:'+v.id,esc(v.id),'file','link')}</div>`).join('')}`:''}</div>`}
function audit(){
 const rows=[...result.changes,...result.quantities]
 return title('Review log',job.released?'Released for reviewed export':job.pending.length+' pending · '+job.blockers.length+' blocking flags',btn('decide:*','Release report','check','outline',job.released||job.blockers.length||job.pending.length?'disabled':'')+exportBtn())+
 `<div class="columns"><div class="box pad"><h2>Review queue</h2>${rows.map(v=>`<div class="row"><div><b>${esc(v.id)}</b><small>${esc(v.status||v.reason)}</small></div>${btn('decide:'+v.id,job.decisions[v.id]?.decision||'Review','review','link')}</div>`).join('')}${job.blockers.map(s=>'<p class="bad">'+esc(s)+'</p>').join('')}</div>
 <div class="box pad"><h2>Activity</h2>${job.audit.slice().reverse().map(e=>`<article><b>${esc(e.reviewer)} · ${e.decision}</b><small>${new Date(e.created*1000).toLocaleString()} · ${esc(e.target)}</small><p>${esc(e.note)}</p>${e.correction?'<b>Correction · '+esc(e.correction)+'</b>':''}</article>`).join('')||'<p>Decisions will appear here.</p>'}</div></div>`
}
function benchmark(){
 if(!metrics?.strata)return empty('Run the offline benchmark to load measurements.')
 return title('Benchmark','Held-out synthetic drawings · '+metrics.count+' comparisons · Offline engine '+metrics.version)+
 `<div class="box pad overflow"><table><thead><tr><th>Stratum</th><th>Pairs</th><th>Detection F1</th><th>Change F1</th><th>TP / FP / FN</th><th>p95</th></tr></thead><tbody>${Object.entries(metrics.strata).map(([k,v])=>`<tr><td>${k}</td><td>${v.count}</td><td>${fmt(v.detection.f1)}</td><td>${fmt(v.change.f1)}</td><td>${[v.change.tp,v.change.fp,v.change.fn].join(' / ')}</td><td>${fmt(v.p95,'ms')}</td></tr>`).join('')}</tbody></table><h3>Nuisance-only pairs</h3><p>Naive pixel flags · ${metrics.baseline.naive} / ${metrics.baseline.n} &nbsp; Registered flags · ${metrics.baseline.registered} / ${metrics.baseline.n}</p><h3>Limitations</h3><p>Generated plans use a narrow symbol convention. Scans abstain. These results do not predict performance on contractor drawings.</p></div>`
}
function show(t,html,wide=false){
 modal.className=wide?'big':''
 modal.innerHTML=`<div class="modalhead"><h2>${esc(t)}</h2>${icon('close','close','Close')}</div>`+html
 if(!modal.open)modal.showModal()
}
function sourcePage(id){
 const p=result.pages.find(p=>id===p.id||id.startsWith(p.id+':'))
 if(!p)return
 const e=p.entities?.find(e=>e.id===id)||p.chunks.find(e=>e.id===id)
 const b=e?.box
 show('Source · '+id,`<p>${esc(p.sheet)} · page ${p.n} · ${esc(p.method)} · ${esc(p.calibration?.status||p.ocr||'')}</p>
 <svg class="source" viewBox="0 0 ${p.w} ${p.h}"><image width="${p.w}" height="${p.h}" href="${jobpath()}/preview/${p.role}/${p.n}"/>${b?`<rect x="${b[0]-3}" y="${b[1]-3}" width="${b[2]-b[0]+6}" height="${b[3]-b[1]+6}" fill="#008a7822" stroke="#008a78" stroke-width="3"/>`:''}</svg>
 <small>SHA256 · ${p.hash}</small><p>${esc(e?.method||e?.text)} ${b?' · ['+b.map(x=>fmt(x)).join(', ')+'] pt':''}</p>
 ${p.calibration?.anchors.map(a=>'<p>'+fmt(a.m,'m')+' · '+a.ratio.toPrecision(5)+' m/pt</p>').join('')||''}`,true)
}
function decide(id){
 const v=find(id),last=job.decisions[id],release=id==='*'
 show(release?'Release reviewed report':'Review · '+id,`
 ${release?'<p>This records completion of the local review. It does not constitute engineering approval.</p>':`<p>${esc(v.reason||v.definition)} · ${esc(v.action||v.status)}</p>
 ${v.status?'<p>A '+fmt(v.A)+' · B '+fmt(v.B)+' '+esc(v.unit)+' · BOQ '+fmt(v.boq)+'</p>':''}
 <details><summary>Evidence (${v.evidence.length})</summary>${v.evidence.map(k=>k.startsWith('boq:')?'<p>'+esc(JSON.stringify(result.boq.find(z=>z.id===k)))+'</p>':btn('page:'+k,esc(k),'file','link')).join('')}</details>
 ${last?'<p>Previous decision · '+last.decision+' · '+esc(last.correction||last.note)+'</p>':''}`}
 <form id="review" data-target="${esc(id)}"><label>Reviewer<input name="reviewer" required maxlength="80" value="${esc(localStorage.getItem('reviewer')||'Abderrahman')}"></label>
 ${release?'':`<label>Decision<select name="decision">${opts([['accept','Accept finding'],['correct','Correct finding'],['reject','Reject finding'],['reopen','Reopen']],'accept')}</select></label><label hidden id="corr">Human correction<input name="correction" maxlength="200"></label>`}
 <label>Rationale<textarea name="note" required maxlength="600" rows="3"></textarea></label>${btn('',release?'Confirm release':'Save decision','check','primary wide')}</form>`)
}
function focusChange(id){
 selected=id
 const c=find(id)
 const p=result.pages.find(z=>z.id===pair.A)
 const b=(c.A||c.B).box
 const paper=$('.paper');const scale=Math.min(paper.clientWidth/p.w,paper.clientHeight/p.h)
 zoom=mode==='split'?1.7:1.3
 dx=(.5-(b[0]+b[2])/2/p.w)*p.w*scale*zoom
 dy=(.5-(b[1]+b[3])/2/p.h)*p.h*scale*zoom
 paint();$('.details')?.scrollIntoView({block:'nearest'})
}
function reset(){zoom=1;dx=dy=0}
function settings(){
 const h=health.provider
 show('Provider settings',`<h3>${esc(h.model)}</h3><p>Server key · ${h.configured?'configured':'not configured'}</p><p>External AI · ${h.enabled?'enabled':'disabled'} · ${esc(h.state)}</p><p>Call cap · ${h.cap} per job · ${h.daily} daily</p><p>Native OCR · ${health.ocr?'available':'not installed'}</p>
 <p>Configure the server environment privately, then restart. Each analysis requires separate consent. Geometry and quantities always use local rules.</p>`)
}
async function action(a){
 const [k,...rest]=a.split(':'),v=rest.join(':')
 if(k==='close')modal.close()
 if(k==='nav'){view=v;paint();window.scrollTo(0,0)}
 if(k==='demo')await startDemo()
 if(k==='create')show('New project','<form id="create"><label>Project name<input name="name" required maxlength="90"></label>'+btn('','Create project','plus','primary')+'</form>')
 if(k==='load')await openProject(project.id,v)
 if(k==='settings'){health=await api('/api/health');settings()}
 if(k==='trace')show('Run details','<p>'+esc(result.engine)+' · v'+result.version+' · '+result.config+'</p>'+trace()+'<h3>Draft highlights</h3>'+result.summary.map(s=>'<p>'+esc(s)+'</p>').join(''))
 if(k==='issues')show('Review flags',job.blockers.map(t=>'<p>'+esc(t)+'</p>').join(''))
 if(k==='alignment'){const m=pair.alignment;show('Registration diagnostics',`<p>${m.method} · ${m.inliers} / ${m.matches} inliers</p><p>Residual error · ${fmt(m.rmse,'pt')}</p><p>Coverage · ${fmt(m.coverage*100,'%')}</p><p>B → A scale · ${fmt(m.scale)} · rotation ${fmt(m.angle,'°')}</p>`)}
 if(k==='mode'){mode=v;reset();paint()}
 if(k==='select')focusChange(v)
 if(k==='in'||k==='out'||k==='fit'){if(k==='fit'){reset();selected=''}else zoom=Math.min(4,Math.max(.55,zoom+(k==='in'?.25:-.25)));paint()}
 if(k==='page')sourcePage(v)
 if(k==='decide')decide(v)
 if(k==='example'){$('[name=q]').value=v;await question(v)}
 if(k==='cite'){if(find(v))decide(v);else sourcePage(v)}
 if(k==='export')show('Export comparison',`<p>${job.released?'Review released.':'Draft only · '+job.pending.length+' pending · '+job.blockers.length+' blockers'}</p>${(job.released?['reviewed','draft']:['draft']).map(t=>['pdf','csv'].map(ext=>`<a class="outline file" download="PlanDelta-${t}.${ext}" href="${jobpath()}/${t}.${ext}">${I('export')}${t} · ${ext.toUpperCase()}</a>`).join('')).join('')}`)
}
async function question(q){
 const optin=!!$('[name=optin]')?.checked
 qa={q,...await api(jobpath()+'/ask',{question:q,optin})};paint()
}
async function submit(form){
 const d=Object.fromEntries(new FormData(form))
 if(form.id==='ask')return question(d.q)
 if(form.id==='create'){
  const p=await api('/api/projects',d);modal.close();projects=await api('/api/projects');await openProject(p.id)
 }
 if(form.id==='review'){
  const target=form.dataset.target
  job=await api(jobpath()+'/review',{...d,target,decision:d.decision||'release',seq:job.audit.at(-1)?.seq||0})
  localStorage.setItem('reviewer',d.reviewer);modal.close();paint();notify('Review saved')
 }
 if(form.id==='upload'){
  const sources={}
  for(const role of ['A','B','spec','boq']){
   const f=d['file'+role]
   if(f.name){
    if(f.size>5242880)throw Error('Maximum file size is 5 MiB')
    const data=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=reject;reader.readAsDataURL(f)})
    sources[role]=(await api(path()+'/documents',{role,name:f.name,data})).id
   }else if(d[role])sources[role]=d[role]
  }
  const j=await api(path()+'/jobs',{sources,optin:!!d.optin});await openProject(project.id,j.id)
 }
}
async function guard(fn){
 if(loading)return
 loading=true
 try{await fn()}catch(e){
  if(modal.open){modal.querySelector('.error')?.remove();modal.insertAdjacentHTML('beforeend','<p role="alert" class="bad error">'+esc(e.message)+'</p>')}
  else notify(e.message)
 }finally{loading=false}
}
let drag
function down(e){if(e.target.closest('.drawing')&&!e.target.closest('.tools,.mark')){drag=[e.clientX-dx,e.clientY-dy];$('.drawing').setPointerCapture(e.pointerId)}}
function move(e){if(!drag||!$('.sheets'))return;dx=e.clientX-drag[0];dy=e.clientY-drag[1];$('.sheets').style.transform='translate('+dx+'px,'+dy+'px) scale('+zoom+')'}
export async function mount(el,bootstrap){
 root=el
 document.addEventListener('click',e=>{const b=e.target.closest('[data-act]');if(b?.dataset.act){e.preventDefault();guard(()=>action(b.dataset.act))}})
 document.addEventListener('pointerdown',down);document.addEventListener('pointermove',move)
 for(const type of ['pointerup','pointercancel'])document.addEventListener(type,()=>drag=null)
 document.addEventListener('submit',e=>{e.preventDefault();guard(()=>submit(e.target))})
 document.addEventListener('change',e=>{
 const b=e.target
 if(b.name==='decision'){$('#corr').hidden=b.value!=='correct';$('[name=correction]').required=!$('#corr').hidden}
 if(b.id==='filter'){filter=b.value;selected='';reset();paint()}
 if(b.id==='sheet'){idx=Number(b.value);pair=result.sheets[idx];selected='';filter='all';reset();paint()}
 if(b.id==='project')guard(()=>openProject(b.value))
 })
 root.innerHTML='<div class="empty">Opening PlanDelta…</div>'
 try{
  ;[health,projects,metrics]=bootstrap||await Promise.all(['/api/health','/api/projects','/api/metrics'].map(u=>api(u)))
  if(!projects.length)await startDemo()
  else await openProject(projects.find(p=>p.id===localStorage.getItem('project'))?.id||projects[0].id)
 }catch(e){root.innerHTML='<div class="empty">Cannot open project. '+esc(e.message)+' · Start the backend and refresh.</div>'}
}
