import {useState} from 'react'
import {Download,Play} from 'lucide-react'
import {artifact,methods,numbers,type Source,type Results,type Run,type Job,type Point,type Method} from './api'
import {DetectorSelect} from './Controls'
import {defaults,detectorSettings} from './model'
import {Plot} from './Plot'

export function BenchResults({run,results}:{run:Run,results:Results}){
 const [image,pick]=useState(results.inputs[0].image)
 const [mode,change]=useState('budget')
 const byCap=mode==='budget'
 const rows=results.selections.filter(p=>p.image===image&&(byCap?p.cap!==null:p.profile!==null))
 const score=(p:Point)=>p.total_bytes===null?null:Math.min(p.mask_iou!,p.component_f1!,p.skeleton_dice!)
 return <section className="panel p-5 mt-5">
 <div className="rowhead"><h2>Matched comparisons</h2>
 <select aria-label="Benchmark image" value={image} onChange={e=>pick(e.target.value)}>{results.inputs.map(i=><option key={i.image}>{i.image}</option>)}</select>
 <div className="segments">{['budget','threshold'].map(k=><button key={k} className={mode===k?'active':''} onClick={()=>change(k)}>{k==='budget'?'Byte budget':'Preservation threshold'}</button>)}</div></div>
 <p className="muted">{byCap?'Score is the minimum of mask IoU, skeleton Dice and component F1. Higher is better.':'Smallest qualifying files in the tested grid. Lower is better.'} Inferred masks only. {(run.request?.settings as {detector?:string})?.detector==='directional'?'Directional ridges · efficient adaptive':'Classic detector'}</p>
 <Plot x={byCap?'Cap (bytes)':'Profile'} y={byCap?'Score':'Encoded bytes'} ceiling={byCap?1.05:undefined}
  data={(Object.keys(methods) as Method[]).map(key=>{
   const points=rows.filter(r=>r.method===key)
   return {type:'bar',name:methods[key],marker:{color:{adaptive:'#ff5216',jpeg:'#393a37',uniform:'#a39780',static:'#278474'}[key]},
    x:points.map(r=>byCap?r.cap+' B':r.profile),y:points.map(r=>byCap?score(r):r.total_bytes)}
  })}/>
 <div className="scroll"><table><thead><tr>{['Method',byCap?'Cap (B)':'Profile','Candidate','Bytes','IoU','Dice','F1','Standard'].map(k=><th key={k}>{k}</th>)}</tr></thead><tbody>
 {rows.map((p,i)=><tr key={i}><td>{methods[p.method]}</td><td>{p.cap??p.profile}</td><td>{p.candidate??'No fit'}</td><td>{p.total_bytes??'—'}</td>
 {[p.mask_iou,p.skeleton_dice,p.component_f1].map((v,k)=><td key={k}>{v?.toFixed(4)??'—'}</td>)}<td>{p.pass_standard===null?'—':p.pass_standard?'Pass':'Unmet'}</td></tr>)}</tbody></table></div>
 <div className="flex gap-2 flex-wrap mt-4">{run.artifacts.filter(a=>!a.name.includes('/')).map(a=><a className="secondary" key={a.name} download href={artifact(run.id,a.name)}><Download size={14}/>{a.name}</a>)}</div>
 </section>
}
export function Benchmark({sources,current,start,busy}:{sources:Source[],current?:Source,start:(j:Job)=>void,busy:string}){
 const [config,configure]=useState(defaults)
 const [chosen,select]=useState<string[]>(current?[current.id]:[])
 const [labels,setLabels]=useState<Record<string,string>>({})
 const [caps,setCaps]=useState('6000, 9000, 16000, 32000'),[qs,setQs]=useState('5, 20, 35, 45, 55, 65, 75, 85, 95, 100')
 const [side,size]=useState(64),[error,fail]=useState('')
 return <form className="panel batch p-6" onSubmit={e=>{
   e.preventDefault()
   try{
    const annotation_ids=chosen.map(k=>labels[k])
    if(annotation_ids.some(Boolean)&&!annotation_ids.every(Boolean))throw Error('Assign a mask to every image or none.')
    if(!chosen.length||chosen.length>32)throw Error('Choose 1–32 images.')
    fail('')
    start({kind:'benchmark',settings:detectorSettings(config),image_ids:chosen,annotation_ids:annotation_ids.every(Boolean)?annotation_ids:undefined,
      qualities:numbers(qs,100),caps:numbers(caps,Number.MAX_SAFE_INTEGER),tile_size:side})
   }catch(err){fail(String(err))}
 }}>
 <div className="grid gap-6 md:grid-cols-2"><div><h2>Input images</h2><p className="muted my-2">Select up to 32. Optional labels must be aligned binary masks.</p>
 <div className="max-h-64 overflow-auto">{sources.map(s=><div className="choice" key={s.id}>
  <label className="flex items-center gap-2 min-w-0"><input type="checkbox" checked={chosen.includes(s.id)} onChange={e=>select(e.target.checked?[...chosen,s.id]:chosen.filter(k=>k!==s.id))}/><span className="truncate">{s.name}</span></label>
  {chosen.includes(s.id)&&<select aria-label={'Mask for '+s.name} value={labels[s.id]||''} onChange={e=>setLabels({...labels,[s.id]:e.target.value})}><option value="">No annotation</option>{sources.map(v=><option key={v.id} value={v.id}>{v.name}</option>)}</select>}</div>)}</div></div>
 <div className="space-y-4"><h2>Benchmark settings</h2><DetectorSelect c={config} change={configure}/>
 <p className="muted">{config.detector==='directional'?'Directional defaults · efficient adaptive compression':'Classic defaults · original adaptive compression'}</p>
 <label className="field">Quality grid<input value={qs} onChange={e=>setQs(e.target.value)}/></label>
 <label className="field">Byte caps<input value={caps} onChange={e=>setCaps(e.target.value)}/></label>
 <label className="num">Tile size (px)<input type="number" required min={1} max={65500} value={side} onChange={e=>size(+e.target.value)}/></label>
 <button className="primary w-full" disabled={!!busy}><Play size={16}/>{busy||'Benchmark four methods'}</button>
 {error&&<p role="alert">{error}</p>}</div></div></form>
}
