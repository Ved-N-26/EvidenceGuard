export const base='/api/v1'
export type Source={id:string,name:string,width:number,height:number,size:number,mode:string}
export const methods={adaptive:'Adaptive refinement',jpeg:'Full-image JPEG',uniform:'Uniform tiled JPEG',static:'Static ROI'}
export type Method=keyof typeof methods
export type Kind=Method|'benchmark'|'analysis'|'verify'
export type Job={kind:Kind,image_id?:string,image_ids?:string[],[key:string]:unknown}
export type Run={id:string,kind:Kind,created:string,status:'completed'|'failed'|'queued'|'running',request:Job,
  summary:{encoded_bytes:number,constraints_met?:boolean,stop_reason?:string,iterations?:number},error?:string,artifacts:{name:string,size:number}[]}
export const original=(id:string)=>base+'/images/'+id+'/file'
export const artifact=(id:string,name:string)=>base+'/runs/'+id+'/artifacts/'+name.split('/').map(encodeURIComponent).join('/')
export async function get<T>(url:string,options?:RequestInit):Promise<T>{
  const r=await fetch(url,options)
  if(!r.ok){
    const reason=(await r.json().catch(()=>({}))).detail
    throw Error(Array.isArray(reason)?reason.map(d=>d.msg).join('; '):reason||'Request failed ('+r.status+')')
  }
  return r.json()
}
export async function upload(file:File){
  const body=new FormData()
  body.append('file',file)
  return get<Source>(base+'/images',{method:'POST',body})
}
export async function waitRun(id:string,signal?:AbortSignal):Promise<Run>{
  for(;;){
    const row=await get<Run>(base+'/runs/'+id,{signal})
    if(row.status==='failed') throw Error(row.error||'Processing failed')
    if(row.status==='completed') return row
    await new Promise(resolve=>setTimeout(resolve,500))
  }
}
export async function submit(job:Job,signal?:AbortSignal){
  const r=await get<{id:string}>(base+'/runs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(job),signal})
  return waitRun(r.id,signal)
}
export const bytes=(n:number)=>n<1024?n+' B':n<1048576?(n/1024).toFixed(1)+' KiB':(n/1048576).toFixed(2)+' MiB'
export function numbers(raw:string,maximum:number){
  const values=raw.split(',').map(n=>Number(n.trim()))
  if(values.some(n=>!Number.isSafeInteger(n)||n<1||n>maximum)) throw Error('Use comma-separated positive integers up to '+maximum)
  return [...new Set(values)]
}
export type Metrics={mask:{iou:number,missing_pixels:number,false_positive_pixels:number},skeleton:{dice:number},errors:Record<string,{reference:number,reconstructed:number,absolute:number}>}
export type Comparison={global:Metrics,matching:{f1:number,missing:number[],false_positives:number[]}}
export type Verification={comparisons:Record<string,Comparison>,psnr_db:number|'Infinity',ssim:number|null}
export type Step={iteration:number,total_bytes:number,metrics:Metrics,changes:{tile:number,quality:number|null}[],violations:Record<string,string[]>}
export type Adaptive={history:Step[],unmet:Record<string,string[]>,accounting:{png_tiles:number},
 controls:{compaction?:{input_bytes:number,input_png:number,entropy_saved:number,
 probes:{accepted:boolean,total_bytes:number,tiles:number[]}[]}}}
export type Point={image:string,method:Method,cap:number|null,profile:string|null,candidate:string|null,total_bytes:number|null,mask_iou:number|null,skeleton_dice:number|null,component_f1:number|null,pass_standard:boolean|null,slack:number|null}
export type Results={selections:Point[],inputs:{image:string,source:string}[]}
