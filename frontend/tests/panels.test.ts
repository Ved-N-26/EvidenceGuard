import test from 'node:test'
import assert from 'node:assert/strict'
import {jobs,defaults,restore} from '../src/model.ts'
import {numbers} from '../src/api.ts'
test('benchmark caps and annotation provenance',()=>{
 assert.deepEqual(numbers('6000,9000,16000',Number.MAX_SAFE_INTEGER),[6000,9000,16000])
 const j=jobs(defaults,'source','mask')
 assert.ok(!('annotation_id' in j.encode))
 assert.equal(j.verify('done').annotation_id,'mask')
})
test('historical adaptive settings round trip',()=>{
 const job=jobs({...defaults,radius:9,step:25,min_skeleton_dice:.75},'id').encode
 const restored=restore({request:job,kind:'adaptive'} as never)
 assert.deepEqual(jobs(restored,'id').encode,job)
})
