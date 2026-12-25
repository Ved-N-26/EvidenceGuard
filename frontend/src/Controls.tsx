import {SlidersHorizontal,RotateCcw,Play,LoaderCircle,ChevronDown} from 'lucide-react'
import {defaults,detectors,type Config,type Detector} from './model'
import {methods,type Method,type Source} from './api'

export function DetectorSelect({c,change}:{c:Config,change:(c:Config)=>void}){
 return <label className="field">Crack detector<select value={c.detector} onChange={e=>{
  const detector=e.target.value as Detector
  change({...c,detector,...detectors[detector]})
 }}>
  <option value="directional">Directional ridges</option>
  <option value="classic">Classic black top-hat</option>
 </select></label>
}
type Props={c:Config,change:(v:Config)=>void,busy:string,run:()=>void,analyze:()=>void,
 images:Source[],annotation:string,setAnnotation:(id:string)=>void}
export function Controls({c,change,busy,run,analyze,images,annotation,setAnnotation}:Props){
 const adaptive=c.method==='adaptive',roi=adaptive||c.method==='static'
 const set=(k:keyof Config,v:number|boolean)=>change({...c,[k]:v})
 function slider(k:keyof Config,title:string,min=1,max=100){
  const v=Number(c[k])
  return <label className="slider"><span>{title}</span><output>{v}</output>
   <input type="range" min={min} max={max} value={v} aria-label={title} style={{background:'linear-gradient(to right,var(--accent) '+(v-min)*100/(max-min)+'%,var(--rule) 0)'}} onChange={e=>set(k,+e.target.value)}/></label>
 }
 function number(k:keyof Config,name:string,min=0,max=65500,step=1){
  return <label className="num">{name}<input type="number" required min={min} max={max} step={step} value={Number.isNaN(c[k])?'':Number(c[k])} onChange={e=>set(k,e.target.valueAsNumber)}/></label>
 }
 return <form className="panel controls" onSubmit={e=>{e.preventDefault();run()}}>
  <div className="flex items-center gap-2 panelhead"><SlidersHorizontal size={18}/><h2>Compression settings</h2>
   <button type="button" title="Reset settings" className="icon ml-auto" disabled={!!busy} onClick={()=>{change(defaults);setAnnotation('')}}><RotateCcw/></button>
  </div>
  <fieldset disabled={!!busy} className="space-y-5">
   <label className="field">Method<select value={c.method} onChange={e=>change({...c,method:e.target.value as Method,png:false})}>
     {Object.entries(methods).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
   <DetectorSelect c={c} change={change}/>
   {adaptive&&c.detector==='directional'&&<p className="method-note">Verifies JPEG replacements after refinement.</p>}
   {c.method!=='jpeg'&&<div><div className="mb-2">Tile size <span className="muted">(px)</span></div>
    <div className="tiles">{[32,64,128,256].map(n=><button type="button" key={n} aria-pressed={c.tile_size===n} onClick={()=>set('tile_size',n)}>{n}</button>)}</div></div>}
   {!(c.method==='uniform'&&c.png)&&slider('quality',roi?'Background quality':'JPEG quality')}
   {roi&&!c.png&&slider('roi_quality','ROI quality')}
   {adaptive&&slider('max_iterations','Max iterations',0,20)}
   {c.method!=='jpeg'&&<label className="flex justify-between items-center">{adaptive?'Lossless fallback':roi?'Lossless ROI':'Lossless tiles'}
     <input type="checkbox" role="switch" checked={adaptive?c.fallback:c.png} onChange={e=>set(adaptive?'fallback':'png',e.target.checked)}/></label>}
   <details><summary>Advanced settings <ChevronDown size={16}/></summary>
    <div className="space-y-3 pt-3">
     {adaptive&&<>{number('step','Quality increment',1,100)}{number('ceiling','Quality ceiling',1,100)}
      {number('min_mask_iou','Minimum mask IoU',0,1,.01)}{number('min_skeleton_dice','Minimum skeleton Dice',0,1,.01)}
      {number('max_length_error','Length error (px)',0,65500,.1)}{number('max_junction_error','Junction error')}
      {number('max_endpoint_error','Endpoint error')}{number('max_topology_error','Topology error')}</>}
     {number('margin','ROI margin (px)')}
     {c.detector==='directional'?<>
      {number('low','Weak response',.01,65500,.01)}{number('high','Strong response',.01,65500,.01)}
      {number('min_span','Minimum span (px)',1)}</>:<>
      {number('radius','Detector radius',1)}{number('low','Weak threshold',1,255)}
      {number('high','Strong threshold',1,255)}{number('min_area','Minimum area',1)}</>}
     <label className="field">Verification annotation<select value={annotation} onChange={e=>setAnnotation(e.target.value)}>
      <option value="">None · inferred masks</option>{images.map(i=><option key={i.id} value={i.id}>{i.name}</option>)}</select></label>
     <button className="secondary w-full" type="button" onClick={analyze}>Analyze original only</button>
    </div>
   </details>
  </fieldset>
  <button className="primary w-full" disabled={!!busy}>{busy?<LoaderCircle className="animate-spin" size={17}/>:<Play size={16} fill="currentColor"/>}{busy||'Run compression'}</button>
 </form>
}
