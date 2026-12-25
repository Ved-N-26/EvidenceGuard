import {useEffect,useRef} from 'react'
export function Plot({data,x,y,unit='',ceiling}:{data:object[],x:string,y:string,unit?:string,ceiling?:number}){
 const ref=useRef<HTMLDivElement>(null)
 useEffect(()=>{
  const element=ref.current!
  let live=true
  let purge=()=>{}
  import('plotly.js-basic-dist-min').then(({default:p})=>{
   if(!live)return
   purge=()=>p.purge(element)
   return p.react(element,data,{
    margin:{t:16,r:22,b:92,l:68},height:300,autosize:true,
    font:{family:'Inter Variable, sans-serif',color:'#575850'},hovermode:'closest',
    legend:{orientation:'h',y:-.33,x:0},xaxis:{title:{text:x},gridcolor:'#efefea',automargin:true},
    yaxis:{title:{text:y},ticksuffix:unit,range:ceiling?[0,ceiling]:undefined,gridcolor:'#e6e6df',automargin:true},
   },{responsive:true,displaylogo:false,displayModeBar:'hover',scrollZoom:false})
  }).catch(()=>{if(live)element.textContent='Chart unavailable. See the measurements in the table.'})
  return ()=>{live=false;purge()}
 },[data,x,y,unit,ceiling])
 return <div ref={ref} className="w-full min-w-0" aria-label={y+' by '+x}/>
}
