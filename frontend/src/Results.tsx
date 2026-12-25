import {useState} from 'react'
import {Download,CheckCircle2,AlertTriangle,FileDown,ChartNoAxesCombined} from 'lucide-react'
import {artifact,bytes,methods,type Method,type Verification,type Adaptive,type Run,type Source} from './api'
import {Plot} from './Plot'

export type Measurement={run:Run,verify?:Run,score?:Verification,log?:Adaptive,analysis?:Run}
export function Results({value,source}:{value:Measurement,source:Source}){
 const {run,score,verify,log}=value
 const s=run.summary
 const [ref,choose]=useState('preservation')
 const comp=score?.comparisons[ref]||score?.comparisons.preservation
 const pass=s.constraints_met
 const [view,show]=useState(log?'Refinement history':'Feature metrics')
 const filename=run.kind==='jpeg'?'result.jpg':'result.egtc'
 const steps=log?.history||[]
 const passData=log?.controls?.compaction
 const directional=(run.request?.settings as {detector?:string})?.detector==='directional'
 return <section className="results">
  <div className="rowhead">
   <h2>Run results</h2>
   {pass!==undefined&&<span className={'badge '+(pass?'ok':'warn')}>{pass?<CheckCircle2 size={14}/>:<AlertTriangle size={14}/>}{pass?'Constraints met':'Unmet · '+s.stop_reason?.replaceAll('_',' ')}</span>}
   <span className="muted text-xs">{methods[run.kind as Method]} · {directional?'Directional ridges':'Classic'} · {run.id.slice(0,8)}</span>
   <a className="secondary ml-auto" href={artifact(run.id,filename)} download><Download size={16}/>Download {filename.split('.')[1].toUpperCase()}</a>
  </div>
  <div className="panel stats">
  {[
   ['Encoded size',bytes(s.encoded_bytes)],['Source ratio',(source.size/s.encoded_bytes).toFixed(2)+'×'],
   ['PSNR',score?.psnr_db==='Infinity'?'∞ dB':score?score.psnr_db.toFixed(2)+' dB':'—'],
   ['SSIM',score?.ssim?.toFixed(4)],['Mask IoU',score?.comparisons.preservation.global.mask.iou.toFixed(4)],
   ['Skeleton Dice',score?.comparisons.preservation.global.skeleton.dice.toFixed(4)]].map(([name,v])=>
    <div key={name}><span>{name}</span><strong>{v??'—'}</strong></div>)}
  </div>
  <div className="panel p-5 mt-4">
    <div className="segments w-fit mb-4">{[...(log?['Refinement history']:[]),'Feature metrics','Exports'].map(v=>
     <button key={v} className={v===view?'active':''} onClick={()=>show(v)}>{v}</button>)}</div>
    {view==='Refinement history'&&<div>
    {passData&&<section aria-label="Compression savings" className="mb-5 rounded-lg savings p-4">
     <div className="flex flex-wrap items-center justify-between gap-2"><b>{pass?'Verified compression':'Compression check'}</b>
      <strong>{(passData.input_bytes-s.encoded_bytes).toLocaleString()} bytes saved</strong></div>
     <p className="my-2">After refinement {passData.input_bytes.toLocaleString()} B · Final {s.encoded_bytes.toLocaleString()} B · PNG tiles {passData.input_png} → {log!.accounting.png_tiles}</p>
     <p className="muted">JPEG entropy coding saved {passData.entropy_saved.toLocaleString()} B · {passData.probes.filter(p=>p.accepted).length} of {passData.probes.length} replacement groups accepted</p>
     {!!passData.probes.length&&<details className="mt-2"><summary>Replacement checks</summary>
      <div className="scroll"><table><thead><tr><th>Attempt</th><th>Tiles</th><th>Trial bytes</th><th>Decision</th></tr></thead>
       <tbody>{passData.probes.map((p,i)=><tr key={i}><td>{i+1}</td><td>{p.tiles.length}</td><td>{p.total_bytes}</td><td>{p.accepted?'Accepted':'Rejected'}</td></tr>)}</tbody></table></div>
     </details>}
    </section>}
    <div className="flex gap-2 items-center"><ChartNoAxesCombined size={18}/><b>{passData?'Before final compression':'Inferred preservation'}</b> · {s.iterations} updates</div>
    <Plot data={['Mask IoU','Skeleton Dice'].map((name,i)=>({name,x:steps.map(r=>r.iteration),y:steps.map(r=>i?r.metrics.skeleton.dice:r.metrics.mask.iou),
     type:'scatter',mode:'lines+markers',line:{color:i?'#247967':'#fa5319',width:3}}))} x="Iteration" y="Score" ceiling={1.05}/>
    <div className="scroll"><table><thead><tr>{['Iteration','Bytes','Mask IoU','Skeleton Dice','Tile updates','PNG upgrades','Failed checks'].map(v=><th key={v}>{v}</th>)}</tr></thead>
    <tbody>{steps.map(r=><tr key={r.iteration}><td>{r.iteration}</td><td>{r.total_bytes}</td><td>{r.metrics.mask.iou.toFixed(4)}</td><td>{r.metrics.skeleton.dice.toFixed(4)}</td>
    <td>{r.changes.length}</td><td>{r.changes.filter(v=>v.quality===null).length}</td><td>{[...new Set(Object.values(r.violations).flat())].join(', ')||'None'}</td></tr>)}</tbody></table></div>
    </div>}
    {view==='Feature metrics'&&(comp&&score?<><select aria-label="Comparison reference" value={ref} onChange={e=>choose(e.target.value)}>
      {Object.keys(score.comparisons).map(k=><option key={k} value={k}>{k==='preservation'?'Inferred original vs reconstruction':k.replaceAll('_',' ')}</option>)}</select>
      <p className="my-4">Component F1 {comp.matching.f1.toFixed(4)} · {comp.matching.missing.length} missing · {comp.matching.false_positives.length} extra · Mask IoU {comp.global.mask.iou.toFixed(4)}</p>
      <div className="scroll"><table><thead><tr><th>Feature</th><th>Reference</th><th>Compared</th><th>Absolute error</th></tr></thead>
      <tbody>{Object.entries(comp.global.errors).map(([k,v])=><tr key={k}><td>{k.replaceAll('_',' ')}</td>{[v.reference,v.reconstructed,v.absolute].map((n,i)=><td key={i}>{+n.toFixed(4)}</td>)}</tr>)}</tbody></table></div>
      </>:<p>Verification is unavailable. Open the report or run compression again.</p>)}
    {view==='Exports'&&<div className="flex flex-wrap gap-2">{[run,verify,value.analysis].map(job=>job?.artifacts.map(a=><a key={job.id+a.name} className="secondary" href={artifact(job.id,a.name)} download><FileDown size={15}/>{a.name}</a>))}</div>}
  </div>
 </section>
}
