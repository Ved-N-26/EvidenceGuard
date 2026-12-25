import {useEffect,useRef,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {ScanLine,ChartColumn,History as Clock,Upload,HelpCircle,X,LoaderCircle,ImagePlus,ShieldCheck,Download} from 'lucide-react'
import {base,artifact,get,submit,upload,type Adaptive,type Run,type Source,type Verification,type Results as Batch} from './api'
import {jobs,restore,defaults,type Config} from './model'
import {Viewer} from './Viewer'
import {Controls} from './Controls'
import {Results,type Measurement} from './Results'
import {Benchmark,BenchResults} from './Benchmark'
import {History} from './History'
import './style.css'
import {Brand,Landing} from './Landing'

const pages=['Workspace','Benchmarks','History']
const key='eg.last'
const sampleName='Concrete fracture · synthetic.png'
const getRun=(id:string)=>get<Run>(base+'/runs/'+id)
const read=<T,>(r:Run,name:string)=>get<T>(artifact(r.id,name))
function App(){
 const [page,navigate]=useState(0),[online,connect]=useState(false),[busy,status]=useState('Connecting…'),[error,fail]=useState('')
 const [sources,list]=useState<Source[]>([]),[source,choose]=useState<Source>(),[annotation,label]=useState('')
 const [config,configure]=useState<Config>(defaults),[analysis,inspect]=useState<Run>(),[result,measure]=useState<Measurement>()
 const [batch,setBatch]=useState<{run:Run,results:Batch}>(),[help,guide]=useState(false)
 const input=useRef<HTMLInputElement>(null)
 async function work(action:()=>Promise<void>){
  fail('')
  try{await action()}catch(e){fail(e instanceof Error?e.message:String(e))}finally{status('')}
 }
 function select(s:Source){
  choose(s);inspect(undefined);measure(undefined);label('')
  localStorage.removeItem(key)
 }
 async function display(run:Run,a?:Run,v?:Run){
  const id=(v?.request.image_id||run.request.image_id) as string
  const s=await get<Source>(base+'/images/'+id)
  const c=restore(run,v)
  const log=run.kind==='adaptive'?await read<Adaptive>(run,'report.json'):undefined
  const score=v?await read<Verification>(v,'verification.json'):undefined
  configure(c);choose(s);inspect(a);label(String(v?.request.annotation_id||''))
  measure({run,analysis:a,verify:v,score,log})
  localStorage.setItem(key,JSON.stringify([run.id,a?.id,v?.id]))
 }
 async function start(s:Source,c:Config,analysisOnly=false,mask?:string){
  const j=jobs(c,s.id,mask)
  status('Analyzing…')
  const a=await submit(j.analysis)
  inspect(a);measure(undefined);localStorage.removeItem(key)
  if(analysisOnly)return
  status('Compressing…')
  const run=await submit(j.encode)
  await display(run,a)
  status('Verifying…')
  const v=await submit(j.verify(run.id))
  await display(run,a,v)
 }
 async function importFiles(files:File[]){
  status('Uploading…')
  const items:Source[]=[]
  for(const f of files){
    const s=await upload(f)
    items.push(s);list(prev=>[s,...prev])
  }
  if(items.length&&page===0)select(items[0])
  return items[0]
 }
 async function example(){
  const response=await fetch('/fracture.png')
  if(!response.ok)throw Error('Sample unavailable')
  const s=await importFiles([new File([await response.blob()],sampleName,{type:'image/png'})])
  await start(s,defaults)
 }
 async function boot(){
  status('Connecting…')
  await get(base+'/health')
  connect(true)
  const all:Source[]=[]
  for(;;){
   const chunk=await get<Source[]>(base+'/images?limit=100&offset='+all.length)
   all.push(...chunk)
   if(chunk.length<100)break
  }
  list(all)
  if(!all.length){await example();return}
  choose(all[0])
  const saved=localStorage.getItem(key)
  if(saved){
    try{const [r,a,v]=JSON.parse(saved);await display(await getRun(r),a?await getRun(a):undefined,v?await getRun(v):undefined)}
    catch{localStorage.removeItem(key)}
  }
 }
 useEffect(()=>{
  void work(boot)
  const timer=setInterval(()=>get(base+'/health').then(()=>connect(true),()=>connect(false)),15000)
  return ()=>clearInterval(timer)
 },[])
 async function loadBatch(r:Run){
  setBatch({run:r,results:await read<Batch>(r,'results.json')})
 }
 function reopen(r:Run){
  void work(async()=>{
   status('Opening…')
   if(r.kind==='benchmark'){await loadBatch(r);navigate(1);return}
   if(r.kind==='analysis'){
    select(await get<Source>(base+'/images/'+r.request.image_id))
    inspect(r);configure({...restore(r),method:'adaptive'})
   }else{
    const encoded=r.kind==='verify'?await getRun(String(r.request.reconstruction_id)):r
    await display(encoded,undefined,r.kind==='verify'?r:undefined)
    const id=String(r.request.image_id)
    const j=jobs(restore(encoded,r),id)
    const a=await submit(j.analysis)
    const v=r.kind==='verify'?r:await submit(j.verify(r.id))
    await display(encoded,a,v)
   }
   navigate(0)
  })
 }
 const pick=()=>input.current?.click()
 return <>
 <header><div className="shell top">
  <Brand/>
  <nav aria-label="Laboratory">{[ScanLine,ChartColumn,Clock].map((Icon,i)=><button key={i} aria-current={page===i?'page':undefined} onClick={()=>navigate(i)}><Icon size={17}/>{pages[i]}</button>)}</nav>
  <div className="lab-status"><span className="connected"><i className={online?'':'offline'}/>{online?'API online':'Disconnected'}</span>
   <button className="help" title="Help" aria-label="Help" onClick={()=>guide(!help)}><HelpCircle size={19}/></button></div>
 </div></header>
 <main className="shell" onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();if(!busy&&page!==2)void work(()=>importFiles([...e.dataTransfer.files]).then(()=>{}))}}>
  <div className="intro"><div><h1>{['Compression lab','Batch benchmarks','Run history'][page]}<em aria-hidden="true">.</em></h1>
   <p>{['Compare images and check which crack features survived compression.','Evaluate four methods under shared file sizes and preservation limits.','Review settings and download artifacts from local runs.'][page]}</p></div>
   <input type="file" multiple accept="image/png,image/jpeg" hidden ref={input} onChange={e=>{
    const files=[...(e.target.files||[])];e.target.value=''
    if(files.length)void work(()=>importFiles(files).then(()=>{}))
   }}/>
   {page!==2&&<button className="secondary upload" disabled={!!busy} onClick={pick}><Upload size={17}/>Upload image</button>}
  </div>
  {error&&<div role="alert" className="alert">{error} <button onClick={()=>fail('')}><X size={16}/></button></div>}
  {!online&&!busy&&<button className="secondary" onClick={()=>work(boot)}>Reconnect to local API</button>}
  {busy&&page!==0&&<p role="status" className="my-3">{busy}</p>}
  {page===0&&<>
   {source?<><div className="workgrid">
    <Viewer key={source.id} source={source} sources={sources} select={select} result={result?.run.id} analysis={analysis?.id} annotated={!!analysis?.request.annotation_id} busy={!!busy}/>
    <Controls c={config} change={configure} busy={busy} images={sources} annotation={annotation} setAnnotation={label}
     run={()=>work(()=>start(source,config,false,annotation||undefined))} analyze={()=>work(()=>start(source,config,true))}/>
   </div>
   {result?<Results key={result.run.id} source={source} value={result}/>:analysis&&<section className="panel p-5 mt-5">
    <div className="rowhead"><h2>Original fingerprint</h2><a className="secondary ml-auto" href={artifact(analysis.id,'features.json')}><Download size={16}/>Features JSON</a></div>
    <div className="flex flex-wrap gap-5">{Object.entries(analysis.summary).map(([k,v])=><div key={k}>{k.replaceAll('_',' ')} <b>{typeof v==='number'?+v.toFixed(3):String(v)}</b></div>)}</div></section>}
    </>:<div className="empty panel">{busy?<><LoaderCircle className="animate-spin"/>{busy}</>:<><ImagePlus/><button onClick={pick}>Choose a JPEG or PNG</button><button className="link" onClick={()=>work(example)}>Try synthetic example</button></>}</div>}
  </>}
  {page===1&&<><Benchmark sources={sources} current={source} busy={busy} start={j=>work(async()=>{status('Benchmarking…');await loadBatch(await submit(j))})}/>
   {batch&&<BenchResults key={batch.run.id} {...batch}/>}</>}
  {page===2&&<History open={reopen} busy={busy}/>}
  <footer><ShieldCheck size={15}/> Local processing · Inferred masks measure detector consistency. <button className="link ml-auto" onClick={()=>guide(true)}>Lab guide</button></footer>
 </main>
 {help&&<div className="backdrop" onClick={()=>guide(false)}><section role="dialog" aria-label="Lab guide" className="panel p-6 max-w-lg space-y-4" onClick={e=>e.stopPropagation()}>
  <div className="rowhead"><h2>Lab guide</h2><button className="icon ml-auto" onClick={()=>guide(false)}><X/></button></div>
  <p>Upload or drop opaque 8-bit RGB or grayscale PNG and JPEG files. Click the filename to switch sources. An empty library starts with a synthetic example.</p>
  <p>Run compression to generate a mask, importance map, reconstruction and verification report. Drag the divider to compare. Zoom in and drag to pan. Double-click to reset zoom.</p>
  <p>Directional ridges uses verified JPEG replacements after adaptive refinement. Classic restores the earlier black top-hat workflow. The iteration limit applies before the separate compression pass. A pass compares inferred masks. For independent evaluation, upload an aligned 0/255 mask and select it under Advanced settings.</p>
  <p>Results describe the last run, even when controls change. Reopening a saved compression regenerates analysis and verification. Benchmarks retain all files locally.</p>
 </section></div>}
 </>
}
function Site(){
 const [route,setRoute]=useState(location.hash)
 useEffect(()=>{
  const change=()=>setRoute(location.hash)
  window.addEventListener('hashchange',change)
  return ()=>window.removeEventListener('hashchange',change)
 },[])
 useEffect(()=>{
  if(route==='#lab'||!route||route==='#home')window.scrollTo(0,0)
  else document.getElementById(route.slice(1))?.scrollIntoView()
 },[route])
 return route==='#lab'?<App/>:<Landing/>
}
createRoot(document.getElementById('root')!).render(<Site/>)
