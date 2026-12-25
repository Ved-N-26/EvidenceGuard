import {useEffect,useRef,useState} from 'react'
import {Layers,RotateCcw,Rotate3D} from 'lucide-react'

type Point=[number,number]
type Scene={yaw:number,pitch:number,spread:number}
const home={yaw:.636,pitch:.428,spread:1}
const layers=['Surface','Crack mask','ROI tiles']
const clamp=(v:number,min:number,max:number)=>Math.max(min,Math.min(max,v))
const corners:Point[]=[[-210,-210],[210,-210],[210,210],[-210,210]]
const load=(file:string)=>new Promise<HTMLImageElement>((resolve,reject)=>{
 const im=new Image()
 im.onload=()=>resolve(im)
 im.onerror=()=>reject(new Error('Texture unavailable'))
 im.src='/specimen/'+file
})
// Orthographic camera. Horizontal faces have a two-vector affine texture basis.
function render(c:CanvasRenderingContext2D,s:Scene,images:HTMLImageElement[],labels:boolean){
 const [stone,grain,trace]=images
 const a=Math.cos(s.yaw),b=Math.sin(s.yaw),h=s.pitch,k=Math.sqrt(1-h*h)
 const z=[43+s.spread*149,3,-15-s.spread*151]
 const project=(x:number,y:number,e:number):Point=>[369+a*x-b*y,354+h*(b*x+a*y)-e*k]
 const point=(p:Point,e:number)=>project(...p,e)
 function path(points:Point[],color:string,width=1,fill?:string|CanvasGradient){
  c.beginPath()
  points.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y))
  if(fill){c.closePath();c.fillStyle=fill;c.fill()}
  if(width){c.strokeStyle=color;c.lineWidth=width;c.stroke()}
 }
 function surface(start:Point,end:Point,other:Point,draw:()=>void){
  c.save()
  c.transform((end[0]-start[0])/420,(end[1]-start[1])/420,(other[0]-start[0])/420,(other[1]-start[1])/420,...start)
  draw();c.restore()
 }
 function edges(pts:Point[],top:number,bottom:number,draw:(p:Point,q:Point,right:boolean)=>void){
  for(let i=0;i<4;i++){
   const p=pts[i],q=pts[(i+1)%4]
   if(point(q,top)[0]<point(p,bottom)[0]) draw(p,q,i%2===1)
  }
 }
 const plane=(e:number)=>corners.map(p=>point(p,e))
 c.clearRect(0,0,820,720)
 c.lineJoin='round'
 // Contact shadow and vertical construction guides
 c.save()
 c.translate(6,14)
 c.shadowBlur=30*c.getTransform().a;c.shadowOffsetY=9
 c.shadowColor='#372c20aa'
 path(plane(z[2]-39),'',0,'#4434240d')
 c.restore()
 c.save();c.setLineDash([3,5]);c.globalAlpha=s.spread
 for(const p of corners) path([point(p,z[0]+37),point(p,z[2]-61)],'#685b4b77',1)
 c.restore()
 // Individually raised tiles, sorted from back to front
 const depth=(p:Point)=>b*p[0]+a*p[1]
 const cells=Array.from({length:100},(_,i):Point=>[i%10*42-210,Math.floor(i/10)*42-210]).sort((p,q)=>depth(p)-depth(q))
 for(const [x,y] of cells){
  const i=(x+210)/42,j=(y+210)/42
  const hot=[3,3,4,4,5,5,5,6,6,7][i]===j||['1,4','2,5','4,6','5,4','6,3','8,7'].includes(i+','+j)
  const top=z[2]+(hot?9*s.spread:0)
  const r=40.5
  const pts:Point[]=[[x,y],[x+r,y],[x+r,y+r],[x,y+r]]
  edges(pts,top,z[2]-37,(p,q,right)=>{
   path([point(p,top),point(q,top),point(q,z[2]-37),point(p,z[2]-37)],'#131516',.65,hot?right?'#ac3109':'#e4490b':right?'#17191b':'#303135')
  })
  const value=38+Math.round((Math.sin(i*37+j*47)+1)*10)
  path(pts.map(p=>point(p,top)),hot?'#ffc093':'#7e8282',.75,hot?'#ff5914':'rgb('+value+','+(value+2)+','+(value+4)+')')
 }
 // Glass mask sheet with luminous fracture and calibrated grid
 const m=z[1],sheet=plane(m)
 edges(corners,m,m-8,(p,q,right)=>{
  path([point(p,m),point(q,m),point(q,m-8),point(p,m-8)],'#ff9869',1,right?'#97411dd9':'#d65924d9')
  path([point(p,m-3),point(q,m-3)],'#ffd2a7',1.5)
 })
 surface(sheet[0],sheet[1],sheet[3],()=>{
  const wash=c.createLinearGradient(0,0,420,420)
  wash.addColorStop(0,'#eeeeedbf');wash.addColorStop(.32,'#919087bf')
  wash.addColorStop(.72,'#ece4d9c9');wash.addColorStop(1,'#b8b9b6cc')
  c.fillStyle=wash;c.fillRect(0,0,420,420)
  for(let i=0;i<420;i+=14){
   const major=i%42===0
   path([[i,0],[i,420]],major?'#ffffffbc':'#ffffff4d',major?1.3:.65)
   path([[0,i],[420,i]],major?'#ffffffbc':'#ffffff4d',major?1.3:.65)
  }
  c.drawImage(trace,0,0,420,420)
 })
 path([...sheet,sheet[0]],'#fff7e9',1.5)
 // Rough vertical faces and the aligned source material
 const t=z[0],slab=plane(t)
 edges(corners,t,t-35,(p,q,right)=>{
  surface(point(p,t),point(q,t),point(p,t-35),()=>{
   c.drawImage(grain,0,right?110:0,1200,110,0,0,420,420)
   c.fillStyle=right?'#18151199':'#251f1861';c.fillRect(0,0,420,420)
   const fracture=[.32,.78,.68,.32][corners.indexOf(p)]*420
   path([[fracture,0],[fracture+4,82],[fracture-2,170],[fracture,258],[fracture-6,420]],'#191612ed',4)
  })
 })
 surface(slab[0],slab[1],slab[3],()=>{
  c.drawImage(stone,0,0,420,420)
  const light=c.createLinearGradient(0,0,420,420)
  light.addColorStop(0,'#fff7ed3b');light.addColorStop(.7,'#fffcf300');light.addColorStop(1,'#3428181a')
  c.fillStyle=light;c.fillRect(0,0,420,420)
 })
 path([...slab,slab[0]],'#fff9e983',.9)
 if(labels){
  c.save();c.globalAlpha=s.spread
  for(let i=0;i<3;i++){
   const [x,y]=plane(z[i]).sort((p,q)=>q[0]-p[0])[0]
   const ey=[99,307,516][i]
   const start:Point=[x-37,y+16]
   path([start,[682,ey],[701,ey]],'#625b52',1)
   c.fillStyle='#fa5219';c.beginPath();c.arc(...start,5.2,0,Math.PI*2);c.fill()
   c.lineWidth=1.6;c.strokeStyle='white';c.stroke()
  }
  c.restore()
 }
}

export function Specimen(){
 const canvas=useRef<HTMLCanvasElement>(null)
 const [flat,collapse]=useState(false),[error,fail]=useState(false)
 const target=useRef({...home}),wake=useRef(()=>{})
 const drag=useRef<Point|null>(null)
 function reset(){target.current={...home};collapse(false);wake.current()}
 useEffect(()=>{
  const el=canvas.current!,ctx=el.getContext('2d')!
  let active=true,frame=0,assets:HTMLImageElement[]=[]
  const reduce=matchMedia('(prefers-reduced-motion: reduce)')
  const state={...home,spread:reduce.matches?1:.12,yaw:reduce.matches?home.yaw:.34}
  const draw=()=>{
   frame=0
   if(!active||!assets.length)return
   let moving=false
   for(const key of ['spread','yaw','pitch'] as const){
    const delta=target.current[key]-state[key]
    if(reduce.matches||Math.abs(delta)<.001)state[key]=target.current[key]
    else{state[key]+=delta*(drag.current ? .32 : .105);moving=true}
   }
   render(ctx,state,assets,window.innerWidth>620)
   if(moving)frame=requestAnimationFrame(draw)
  }
  const schedule=()=>{if(!frame&&active)frame=requestAnimationFrame(draw)}
  wake.current=schedule
  function resize(){
   const ratio=Math.min(2,el.clientWidth*devicePixelRatio/820)
   el.width=Math.round(820*ratio);el.height=Math.round(720*ratio)
   ctx.setTransform(ratio,0,0,ratio,0,0);schedule()
  }
  const observer=new ResizeObserver(resize)
  observer.observe(el)
  Promise.all(['concrete.jpg','aggregate.jpg','trace.png'].map(load)).then(a=>{assets=a;schedule()}).catch(()=>fail(true))
  return ()=>{active=false;cancelAnimationFrame(frame);observer.disconnect()}
 },[])
 return <div className="eg-model" id="specimen">
  <div className="eg-scene">
   {error?<img src="/fracture.png" alt="Synthetic fracture"/>:<canvas ref={canvas} width={820} height={720}
    role="group" tabIndex={0} aria-label="3D fracture illustration. Drag or use arrow keys to rotate. Home resets the view."
    onPointerDown={e=>{e.currentTarget.setPointerCapture(e.pointerId);drag.current=[e.clientX,e.clientY]}}
    onPointerMove={e=>{
     if(!drag.current)return
     const [x,y]=drag.current
     target.current.yaw+=(e.clientX-x)*.008
     target.current.pitch=clamp(target.current.pitch+(e.clientY-y)*.002,.25,.56)
     drag.current=[e.clientX,e.clientY];wake.current()
    }}
    onLostPointerCapture={()=>{drag.current=null}}
    onKeyDown={e=>{
     if(e.key==='Home')reset()
     else if(e.key==='ArrowLeft'||e.key==='ArrowRight')target.current.yaw+=e.key==='ArrowLeft'?-.2:.2
     else if(e.key==='ArrowUp'||e.key==='ArrowDown')target.current.pitch=clamp(target.current.pitch+(e.key==='ArrowUp'?.04:-.04),.25,.56)
     else return
     e.preventDefault();wake.current()
    }}/>}
   {!flat&&!error&&layers.map((name,i)=><div key={name} className="eg-label" style={{top:[13.75,42.64,71.67][i]+'%'}}><small>0{i+1}</small>{name}</div>)}
  </div>
  <div className="eg-tools">
   <span><Rotate3D size={17}/>Drag to rotate</span>
   <button onClick={()=>{target.current.spread=flat?1:0;collapse(!flat);wake.current()}}><Layers size={16}/>{flat?'Separate':'Stack'} layers</button>
   <button aria-label="Reset model" title="Reset model" onClick={reset}><RotateCcw size={15}/></button>
  </div>
 </div>
}
