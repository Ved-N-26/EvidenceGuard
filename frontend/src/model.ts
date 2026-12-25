import type {Job,Method,Run} from './api.ts'
export const detectors={
 directional:{low:1.15,high:3,min_span:48},
 classic:{radius:5,low:32,high:40,min_area:5}
}
export type Detector=keyof typeof detectors
export const defaults={
 method:'adaptive' as Method, quality:45,roi_quality:65,tile_size:64,margin:8,
 step:10,ceiling:95,max_iterations:6,fallback:true,png:false,
 min_mask_iou:.98,min_skeleton_dice:.98,max_length_error:1,max_junction_error:0,max_endpoint_error:0,max_topology_error:0,
 detector:'directional' as Detector,...detectors.classic,...detectors.directional
}
export type Config=typeof defaults
export function detectorSettings(c:Config){
 const {low,high}=c
 if(!Number.isFinite(low)||!Number.isFinite(high)||low<=0||low>high)
  throw Error('Use positive thresholds with the weak threshold at most the strong threshold.')
 return c.detector==='directional'?{detector:c.detector,low,high,min_span:c.min_span}:
  {low,high,radius:c.radius,min_area:c.min_area}
}
export function jobs(c:Config,image_id:string,annotation_id?:string){
 const {method:kind,quality,roi_quality,tile_size,margin,max_iterations,step,ceiling,fallback,
  min_mask_iou,min_skeleton_dice,max_length_error,max_junction_error,max_endpoint_error,max_topology_error}=c
 if(kind==='adaptive'&&(quality>roi_quality||roi_quality>ceiling)) throw Error('Use background quality ≤ ROI quality ≤ ceiling.')
 const settings=detectorSettings(c)
 const controls={quality,roi_quality,tile_size,margin,max_iterations,step,ceiling,fallback}
 const limits={min_mask_iou,min_skeleton_dice,max_length_error,max_junction_error,max_endpoint_error,max_topology_error}
 const encode:Job=kind==='adaptive'?{kind,image_id,settings,controls,limits}:
 kind==='static'?{kind,image_id,settings,tile_size,quality,margin,roi_quality:c.png?null:roi_quality}:
 kind==='uniform'?{kind,image_id,settings,tile_size,quality:c.png?null:quality}:{kind,image_id,settings,quality}
 return {encode,analysis:{kind:'analysis',image_id,settings,margin} as Job,
 verify:(reconstruction_id:string):Job=>({kind:'verify',image_id,reconstruction_id,tile_size,settings,annotation_id})}
}
export function restore(r:Run,verification?:Run):Config{
 const j:Job={...r.request,settings:verification?.request.settings??r.request.settings}
 const detector:Detector=(j.settings as {detector?:string})?.detector==='directional'?'directional':'classic'
 const merged={...j,...(j.settings as object),...(j.controls as object),...(j.limits as object)}
 const config={...defaults,...detectors[detector],detector,method:r.kind as Method,png:j.quality===null||j.roi_quality===null}
 for(const k of Object.keys(defaults))if(merged[k]!=null)Object.assign(config,{[k]:merged[k]})
 return config
}
export function clamp(value:number,min:number,max:number){return Math.min(max,Math.max(min,value))}
export function colorize(pixels:Uint8ClampedArray,heat:boolean){
 for(let i=0;i<pixels.length;i+=4){
  const intensity=pixels[i]/255
  pixels[i]=heat?255:0
  pixels[i+1]=heat?Math.round(210*(1-intensity)):246
  pixels[i+2]=heat?20:190
  pixels[i+3]=intensity===0?0:heat?Math.round(90+145*intensity):235
 }
}
