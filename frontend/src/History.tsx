import {useEffect,useState} from 'react'
import {artifact,base,get,methods,type Run,type Method} from './api'
import {RefreshCw} from 'lucide-react'

export function History({open,busy}:{open:(r:Run)=>void,busy:string}){
 const [page,setPage]=useState(0),[version,refresh]=useState(0),[rows,setRows]=useState<Run[]>([]),[detail,setDetail]=useState<Run>(),[error,fail]=useState('')
 useEffect(()=>{
  const ac=new AbortController()
  get<Run[]>(base+'/runs?limit=20&offset='+page*20,{signal:ac.signal}).then(setRows).catch(e=>{if(!ac.signal.aborted)fail(e.message)})
  return ()=>ac.abort()
 },[page,version])
 async function read(id:string){
  try{setDetail(await get<Run>(base+'/runs/'+id))}catch(e){fail(String(e))}
 }
 return <div className="panel catalog p-5">
 <div className="rowhead"><h2>Local catalog</h2><button className="secondary ml-auto" onClick={()=>{refresh(version+1);if(detail)void read(detail.id)}}><RefreshCw size={15}/>Refresh</button></div>
 {error&&<p role="alert">{error}</p>}
 {detail&&<div className="historybox"><div className="rowhead"><b>{detail.kind} · {detail.id.slice(0,8)}</b>
 {detail.status==='completed'&&<button className="secondary" disabled={!!busy} onClick={()=>open(detail)}>Open run</button>}
 <button className="ml-auto" onClick={()=>setDetail(undefined)}>Close</button></div>
 <pre>{JSON.stringify({request:detail.request,summary:detail.summary,error:detail.error},null,2)}</pre>
 <div className="flex gap-2 flex-wrap max-h-44 overflow-auto">{detail.artifacts.map(a=><a className="secondary" href={artifact(detail.id,a.name)} key={a.name} download>{a.name}</a>)}</div></div>}
 <div className="scroll"><table><thead><tr><th>Run ID</th><th>Operation</th><th>Created (UTC)</th><th>Status</th><th></th></tr></thead><tbody>
 {rows.map(r=><tr key={r.id}><td>{r.id.slice(0,8)}</td><td>{methods[r.kind as Method]||r.kind}</td><td>{r.created}</td><td><span className={'badge '+(r.status==='completed'?'ok':'warn')}>{r.status}</span></td><td><button className="link" onClick={()=>read(r.id)}>Details</button></td></tr>)}</tbody></table></div>
 {!rows.length&&<p className="my-4">No runs on this page.</p>}
 <div className="rowhead mt-4"><button className="secondary" disabled={!page} onClick={()=>setPage(page-1)}>Previous</button>Page {page+1}<button className="secondary" disabled={rows.length<20} onClick={()=>setPage(page+1)}>Next</button></div>
 </div>
}
