import {test} from 'node:test'
import assert from 'node:assert/strict'
import {createElement} from 'react'
import {renderToStaticMarkup} from 'react-dom/server'
import {createServer} from 'vite'

test('render lab panels against representative API shapes',async t=>{
 const vite=await createServer({configFile:false,server:{middlewareMode:true,hmr:false,watch:null},
   optimizeDeps:{noDiscovery:true},esbuild:{jsx:'automatic'},appType:'custom'})
 t.after(()=>vite.close())
 const {Results}=await vite.ssrLoadModule('/src/Results.tsx')
 const {BenchResults}=await vite.ssrLoadModule('/src/Benchmark.tsx')
 const {Viewer}=await vite.ssrLoadModule('/src/Viewer.tsx')
 const source={id:'i',name:'A.png',width:16,height:16,size:120}
 const run={id:'r',kind:'adaptive',summary:{constraints_met:false,encoded_bytes:143,stop_reason:'iteration_limit'},artifacts:[]}
 await t.test('unmet completion is never labeled as a pass',()=>{
   const html=renderToStaticMarkup(createElement(Results,{value:{run},source}))
   assert.match(html,/Unmet/);assert.doesNotMatch(html,/Constraints met/)
   assert.match(html,/0.84×/)
 })
 await t.test('infeasible budgets stay visible',()=>{
   const point={image:'A',method:'jpeg',cap:1,total_bytes:null,mask_iou:null,skeleton_dice:null,component_f1:null,pass_standard:null}
   const html=renderToStaticMarkup(createElement(BenchResults,{run,results:{inputs:[{image:'A'}],selections:[point]}}))
   assert.match(html,/No fit/)
 })
 await t.test('both viewer layers reference the correct artifacts',()=>{
   const html=renderToStaticMarkup(createElement(Viewer,{source,sources:[source],result:'r'}))
   assert.match(html,/images\/i\/file/)
   assert.match(html,/runs\/r\/artifacts\/reconstruction.png/)
 })
})
