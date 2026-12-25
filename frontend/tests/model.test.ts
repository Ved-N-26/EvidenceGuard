import {test} from 'node:test'
import assert from 'node:assert/strict'
import {jobs,defaults,restore,colorize,clamp} from '../src/model.ts'
test('four methods map to separate contracts',()=>{
 for(const method of ['static','jpeg','uniform','adaptive'] as const){
  const config={...defaults,method,quality:30}
  const j=jobs(config,'demo','label')
  assert.equal(j.encode.kind,method)
  assert.equal(j.verify('run').annotation_id,'label')
  assert.equal(restore({kind:method,request:j.encode} as never).quality,30)
 }
 assert.equal(jobs({...defaults,method:'static',png:true},'x').encode.roi_quality,null)
 assert.throws(()=>jobs({...defaults,quality:90},'x'))
})
test('overlay keeps background transparent and clamps viewport',()=>{
 const px=new Uint8ClampedArray([0,0,0,255,255,255,255,255])
 colorize(px,true)
 assert.equal(px[3],0);assert.equal(px[7],235)
 assert.equal(clamp(-2,0,100),0)
})

test('one directional config follows analysis, encoding, verification and restore',()=>{
 const config={...defaults,min_span:27,low:1.3}
 const plan=jobs(config,'img')
 for(const request of [plan.encode,plan.analysis,plan.verify('run')])
  assert.deepEqual(request.settings,{detector:'directional',low:1.3,high:3,min_span:27})
 const old=restore({kind:'adaptive',request:{kind:'adaptive',settings:{radius:8,low:32,high:40,min_area:5}}} as never)
 assert.equal(old.detector,'classic')
 assert.deepEqual(jobs(old,'img').encode.settings,{radius:8,low:32,high:40,min_area:5})
 assert.equal(restore({kind:'jpeg',request:{kind:'jpeg'}} as never).detector,'classic')
 assert.throws(()=>jobs({...defaults,low:4},'img'))
})
