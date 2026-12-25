import {useEffect,useRef,useState} from 'react'
import {Columns2,ScanLine,Layers,ChevronsLeftRight,Maximize,Minimize,Minus,Plus,Image as Picture,ChevronDown,RotateCcw} from 'lucide-react'
import {artifact,original,bytes,type Source} from './api'
import {clamp,colorize} from './model'

type Props={source:Source,sources:Source[],select:(s:Source)=>void,analysis?:string,annotated?:boolean,result?:string,busy:boolean}
export function Viewer({source,sources,select,analysis,annotated,result,busy}:Props){
 const [tab,setTab]=useState(0),[position,split]=useState(50),[zoom,scale]=useState(1)
 const [offset,move]=useState([0,0]),[full,expand]=useState(false),[error,fail]=useState('')
 const canvas=useRef<HTMLCanvasElement>(null),frame=useRef<HTMLDivElement>(null)
 const drag=useRef<number[]>([])
 const pic=original(source.id)
 useEffect(()=>{if(!analysis)setTab(0)},[analysis])
 useEffect(()=>{
  const escape=(e:KeyboardEvent)=>{if(e.key==='Escape')expand(false)}
  window.addEventListener('keydown',escape)
  return ()=>window.removeEventListener('keydown',escape)
 },[])
 useEffect(()=>{
  fail('')
  if(!tab||!analysis)return
  const im=new Image()
  im.onload=()=>{
   const c=canvas.current
   if(!c)return
   c.width=im.width;c.height=im.height
   const ctx=c.getContext('2d')!
   ctx.drawImage(im,0,0)
   const data=ctx.getImageData(0,0,c.width,c.height)
   colorize(data.data,tab===2)
   ctx.putImageData(data,0,0)
  }
  im.onerror=()=>fail('Overlay unavailable')
  im.src=artifact(analysis,tab===1?'mask.png':'importance.png')
  return ()=>{im.onload=null;im.onerror=null}
 },[analysis,tab])
 function resize(z:number){scale(clamp(z,1,6)); move([0,0])}
 const transform='translate('+offset[0]+'px,'+offset[1]+'px) scale('+zoom+')'
 const divider=tab===0&&result
 const adjust=(x:number)=>{
  const rect=frame.current!.getBoundingClientRect()
  split(clamp(100*(x-rect.left)/rect.width,0,100))
 }
 return <section className={'panel viewer '+(full?'expanded':'')}>
  <div className="filebar flex items-center gap-3">
   <Picture size={18} className="picture-icon"/>
   <label className="relative flex gap-2 items-center min-w-0 font-semibold">
    <span className="truncate">{source.name}</span><ChevronDown size={15}/>
    <select aria-label="Select uploaded image" className="absolute inset-0 w-full opacity-0" value={source.id} disabled={busy}
     onChange={e=>select(sources.find(s=>s.id===e.target.value)!)}>
      {sources.map(s=><option key={s.id} value={s.id}>{s.name} · {s.id.slice(0,5)}</option>)}
    </select>
   </label>
   <span className="muted text-xs filemeta">{source.width} × {source.height} px · {bytes(source.size)}</span>
   <button className="icon ml-auto" title={full?'Exit expanded view':'Expand view'} onClick={()=>expand(!full)}>{full?<Minimize/>:<Maximize/>}</button>
  </div>
  <div ref={frame} className={'stage '+(zoom>1?'pan':'')} onDoubleClick={()=>resize(zoom===1?2:1)}
   onPointerDown={e=>{
    if(zoom===1&&divider){adjust(e.clientX);drag.current=[1]}
    else if(zoom>1)drag.current=[e.clientX-offset[0],e.clientY-offset[1]]
    e.currentTarget.setPointerCapture(e.pointerId)
   }}
   onPointerMove={e=>{
    if(!e.currentTarget.hasPointerCapture(e.pointerId))return
    if(drag.current.length===1)adjust(e.clientX)
    if(drag.current.length===2){
      const w=e.currentTarget.clientWidth*(zoom-1)/2,h=e.currentTarget.clientHeight*(zoom-1)/2
      move([clamp(e.clientX-drag.current[0],-w,w),clamp(e.clientY-drag.current[1],-h,h)])
    }
   }} onLostPointerCapture={()=>{drag.current=[]}}>
   <img src={pic} alt="Original" style={{transform}}/>
   {divider&&<div className="absolute inset-0" style={{clipPath:'inset(0 0 0 '+position+'%)'}}>
    <img src={artifact(result,'reconstruction.png')} alt="Reconstruction" style={{transform}}/>
   </div>}
   {tab>0&&analysis&&<canvas ref={canvas} style={{transform}}/>}
   <span className="tag">{['Original','Segmentation · inferred','Importance map'][tab]}</span>
   {divider&&<><span className="tag right">Reconstruction</span>
   <div className="divider" style={{left:position+'%'}} onPointerDown={e=>{e.stopPropagation();drag.current=[1];frame.current!.setPointerCapture(e.pointerId)}}>
    <button role="slider" aria-label="Comparison position" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(position)}
     onKeyDown={e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight')split(clamp(position+(e.key==='ArrowLeft'?-2:2),0,100))}}><ChevronsLeftRight size={22}/></button>
   </div></>}
   {tab>0&&<span className="tag bottom">{error||(!analysis?'Run analysis to view':tab===1?'Mint · detected foreground':'Yellow to red · increasing weight')}</span>}
  </div>
  <div className="viewerbar flex items-center justify-between gap-2 flex-wrap">
   <div className="segments">{[Columns2,ScanLine,Layers].map((Icon,i)=><button key={i} className={tab===i?'active':''}
    disabled={i>0&&!analysis} onClick={()=>setTab(i)}><Icon size={16}/>{['Compare','Segmentation','Importance'][i]}</button>)}</div>
   <div className="flex items-center gap-1"><button title="Zoom out" className="icon" disabled={zoom===1} onClick={()=>resize(zoom-.5)}><Minus/></button>
   <span className="text-xs w-11 text-center tabular-nums">{zoom*100}%</span>
   <button title="Zoom in" className="icon" disabled={zoom===6} onClick={()=>resize(zoom+.5)}><Plus/></button>
   <button className="icon" title="Reset view" onClick={()=>{resize(1);split(50)}}><RotateCcw/></button></div>
  </div>
 </section>
}
