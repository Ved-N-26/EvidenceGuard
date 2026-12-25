import test from 'node:test'
import assert from 'node:assert/strict'
import {artifact,bytes,numbers,submit,waitRun,get} from '../src/api.ts'
test('URLs, byte units and grid parsing',()=>{
 assert.equal(artifact('123','x/a b.csv'),'/api/v1/runs/123/artifacts/x/a%20b.csv')
 assert.equal(bytes(2048),'2.0 KiB')
 assert.deepEqual(numbers('5, 45,45',100),[5,45])
 for(const bad of ['','0','2.1','101','1,'])assert.throws(()=>numbers(bad,100))
})
test('polling retains unmet results and propagates failures',async t=>{
 const replies=[{id:'a'},{status:'running'},{status:'completed',summary:{constraints_met:false}},{status:'failed',error:'invalid mask'}]
 t.mock.method(globalThis,'fetch',async()=>Response.json(replies.shift()))
 assert.equal((await submit({kind:'adaptive'})).summary.constraints_met,false)
 await assert.rejects(waitRun('a'),/invalid mask/)
})
test('read validation errors',async t=>{
 t.mock.method(globalThis,'fetch',async()=>Response.json({detail:[{msg:'invalid input'}]},{status:422}))
 await assert.rejects(get('/'),/invalid input/)
})
