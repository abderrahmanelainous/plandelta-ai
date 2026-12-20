import {useEffect,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {QueryClient,QueryClientProvider,useQuery} from '@tanstack/react-query'
import {mount} from './workspace.js'
import './utilities.css'

type Project = {id:string,name:string}
type Health = {version:string,provider:{enabled:boolean,configured:boolean,state:string}}
type Metrics = {count?:number,strata?:Record<string,unknown>}
type Bootstrap = [Health,Project[],Metrics]
async function load():Promise<Bootstrap>{
 const values=await Promise.all(['health','projects','metrics'].map(async name=>{
  const r=await fetch('/api/'+name)
  if(!r.ok)throw new Error('Could not load '+name)
  return r.json()
 }))
 return values as Bootstrap
}
function Workspace(){
 const view=useRef<HTMLDivElement>(null)
 const {data,isError,refetch}=useQuery({queryKey:['workspace'],queryFn:load,staleTime:Infinity,retry:1})
 useEffect(()=>{if(view.current&&data)void mount(view.current,data)},[data])
 if(isError)return <section role="alert" className="mx-auto mt-16 max-w-md rounded-xl bg-white p-8 shadow-sm">
  <h1>Unable to open PlanDelta</h1><p>Check the local server, then retry.</p><button onClick={()=>void refetch()}>Retry</button>
 </section>
 if(!data)return <div role="status" className="p-12 text-center text-slate-700">Loading project evidence…</div>
 return <div ref={view}/>
}
const client=new QueryClient()
createRoot(document.getElementById('app')!).render(<QueryClientProvider client={client}><Workspace/></QueryClientProvider>)
