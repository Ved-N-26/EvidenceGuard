import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {join} from 'node:path'
import {readFile,writeFile,mkdir} from 'node:fs/promises'
import {createHash} from 'node:crypto'
const [, ,port,out,mode]=process.argv
const url='http://127.0.0.1:'+port
const cases=JSON.parse(await readFile(join(out,'cases.json')))
const browser=await chromium.launch({channel:process.env.EG_BROWSER||'chrome',headless:true})
const page=await browser.newPage({viewport:{width:1440,height:1000}})
const errors=[]
page.on('pageerror',e=>errors.push(e.message))
page.on('response',r=>{if(r.status()>=400 && r.url().includes('/api/'))errors.push(r.url()+' '+r.status())})
page.setDefaultTimeout(60000)
const button=name=>page.getByRole('button',{name,exact:true})
const ready=()=>button('Run compression').waitFor()
const select=page.getByLabel('Select uploaded image')
const get=async path=>{
 const response=await page.request.get(url+'/api/v1/'+path)
 assert.equal(response.status(),200)
 return response
}
async function download(name,folder){
 const waiting=page.waitForEvent('download')
 await page.getByRole('link',{name,exact:true}).click()
 const file=await waiting
 assert.equal(file.suggestedFilename(),name)
 await file.saveAs(join(folder,name))
}
async function workspace(){
 for(const c of cases){
  await select.selectOption(c.ids[0])
  if(!await page.getByLabel('Verification annotation').isVisible())
   await page.getByText('Advanced settings',{exact:true}).click()
  await page.getByLabel('Verification annotation').selectOption(c.ids[1])
  for(const method of ['jpeg','uniform','static','adaptive']){
   const folder=join(out,c.key,method)
   await mkdir(folder,{recursive:true})
   await page.locator('form.controls select').first().selectOption(method)
   await button('Run compression').click()
   await ready()
   await button('Feature metrics').click()
   await page.getByLabel('Comparison reference').selectOption('annotation_vs_reconstruction')
   if(method==='adaptive'){
    await button('Refinement history').click()
    await page.getByLabel('Compression savings').waitFor()
    for(const [tab,asset] of [['Segmentation','mask.png'],['Importance','importance.png']]){
     const img=page.waitForResponse(r=>r.url().endsWith('/'+asset)&&r.ok())
     await button(tab).click()
     await img
     await page.waitForFunction(()=>{const c=document.querySelector('.stage canvas');return c&&c.width===document.querySelector('img[alt=Original]').naturalWidth})
    }
    await button('Compare').click()
   }
   await button('Exports').click()
   for(const name of ['result.'+(method==='jpeg'?'jpg':'egtc'),'report.json','reconstruction.png','verification.json','mask.png','importance.png','importance.npy','features.json']){
    await download(name,folder)
   }
   const check=JSON.parse(await readFile(join(folder,'verification.json')))
   assert.ok(check.comparisons.annotation_vs_reconstruction)
   assert.ok(check.annotation.endsWith(c.ids[1]))
   assert.ok(check.source.endsWith(c.ids[0]))
   const encoded=await page.getByRole('link',{name:'report.json',exact:true}).getAttribute('href')
   const run=await (await get('runs/'+encoded.split('/')[4])).json()
   assert.equal(run.kind,method)
   assert.equal(run.request.settings.detector,'directional')
   assert.equal(run.request.controls?.quality??run.request.quality,45)
   await writeFile(join(folder,'run.json'),JSON.stringify(run))
   console.log('Workspace',c.key,method,run.summary.encoded_bytes)
  }
 }
 await page.reload()
 await ready()
 await page.getByLabel('Compression savings').waitFor()
 assert.equal(await select.inputValue(),cases.at(-1).ids[0])
}
async function batch(){
 const folder=join(out,'batch')
 await mkdir(folder,{recursive:true})
 await button('Benchmarks').click()
 for(const c of cases){
  await page.getByRole('checkbox',{name:c.key+'.jpg'}).check()
  await page.getByLabel('Mask for '+c.key+'.jpg',{exact:true}).selectOption(c.ids[1])
 }
 await page.getByLabel('Quality grid').fill('5,45,55,75,85,100')
 await page.getByLabel('Byte caps').fill('32768,65536,131072,262144,524288')
 await button('Benchmark four methods').click()
 console.log('Submitted annotated batch')
 await page.getByText('Matched comparisons').waitFor({timeout:2400000})
 for(const tab of ['Byte budget','Preservation threshold']){
  await button(tab).click()
  for(let i=0;i<cases.length;i++){
   await page.getByLabel('Benchmark image').selectOption({index:i})
   assert.equal(await page.locator('tbody tr').count(),tab==='Byte budget'?20:8)
  }
 }
 for(const name of ['results.json','candidates.csv','selections.csv','budget.svg','threshold.svg'])
  await download(name,folder)
 const data=JSON.parse(await readFile(join(folder,'results.json')))
 const link=await page.getByRole('link',{name:'results.json',exact:true}).getAttribute('href')
 const base='runs/'+link.split('/')[4]+'/artifacts/'
 for(const r of data.candidates){
  const body=await (await get(base+r.path)).body()
  assert.equal(createHash('sha256').update(body).digest('hex'),r.sha256)
  assert.equal(body.length,r.total_bytes)
  await mkdir(join(folder,r.image),{recursive:true})
  await writeFile(join(folder,r.path),body)
  const detail=r.path.replace(/\.[^.]+$/,'.json')
  await writeFile(join(folder,detail),await (await get(base+detail)).body())
 }
 console.log('Batch downloads',data.candidates.length,data.selections.length)
}
try{
 await page.goto(url + "#lab")
 await ready()
 await page.getByLabel('Compression savings').waitFor()
 await page.locator('input[type=file]').setInputFiles(cases.flatMap(c=>c.paths))
 await page.waitForFunction(n=>document.querySelectorAll('[aria-label="Select uploaded image"] option').length===n,1+2*cases.length)
 await ready()
 const uploads=await (await get('images?limit=100')).json()
 for(const c of cases){
  c.ids=c.hashes.map(h=>uploads.find(u=>u.sha256===h).id)
  for(const [i,id] of c.ids.entries())assert.deepEqual(await (await get('images/'+id+'/file')).body(),await readFile(c.paths[i]))
 }
 console.log('Validated uploaded originals and masks',cases.length)
 if(mode!=='batch')await workspace()
 if(mode!=='workspace')await batch()
 assert.deepEqual(errors,[])
 console.log('Browser validation passed',mode)
}catch(e){
 console.error(errors,(await page.locator('body').innerText()).slice(0,1300))
 throw e
}finally{await browser.close()}
