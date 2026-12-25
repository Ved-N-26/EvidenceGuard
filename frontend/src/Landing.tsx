import {ArrowUpRight,ArrowDown,ScanLine,Blocks,ScanSearch,HardDrive,FileChartColumn,Cpu,ArrowUp} from 'lucide-react'
import {Specimen} from './Specimen'
import '@fontsource-variable/inter/index.css'
import './landing.css'

const steps=[
 {Icon:ScanLine,name:'Trace the crack',detail:'A directional detector identifies thin, dark structures and maps the pixels around them.'},
 {Icon:Blocks,name:'Encode by region',detail:'Tiles near the crack get higher quality. Background tiles can use fewer bytes.'},
 {Icon:ScanSearch,name:'Check the reconstruction',detail:'The detector runs again. If a crack breaks or disappears, the encoder retries affected tiles and reports any remaining errors.'}
]
export function Brand(){
 return <a className="eg-logo" href="#home"><svg width="37" height="40" viewBox="0 0 40 40" aria-hidden="true">
    <path d="M1 21 20 31 39 21V27L20 37 1 27ZM1 13 20 23 39 13V18L20 28 1 18Z"/>
    <path fill="#ff5217" d="M1 10 20 0 39 10 20 20Z"/><path fill="white" d="m10 5 10 4-2 2 12 5-9-6 2-2Z"/>
   </svg>EvidenceGuard</a>
}

export function Landing(){
 return <div className="eg-landing" id="home">
  <div className="eg-rule"><div className="eg-wrap eg-top">
   <Brand/>
   <div className="eg-links" role="navigation"><a href="#home">Overview</a><a href="#process">How it works</a><a href="#validation">Validation</a></div>
   <a className="eg-open" href="#lab">Open lab <ArrowUpRight size={18}/></a>
  </div></div>
  <main className="eg-wrap">
   <div className="eg-hero">
    <div className="eg-copy">
     <div className="eg-kicker">Structure-aware compression</div>
     <h1>Compress.<br/>Preserve.<br/><em>Verify.</em></h1>
     <p>Adaptive image compression that detects fine cracks and checks that they survive reconstruction.</p>
     <div className="eg-actions"><a className="eg-launch" href="#lab">Launch lab <ArrowUpRight size={21}/></a>
     <a href="#process"><ArrowDown size={22}/>How it works</a></div>
    </div>
    <Specimen/>
   </div>
   <div className="eg-strip">
    <div><HardDrive/>Local processing</div><div><Cpu/>CPU only</div><div><ScanSearch/>Topology checks</div><div><FileChartColumn/>CSV &amp; JSON exports</div>
   </div>
   <section id="process">
    <div className="eg-kicker">How it works</div>
    <h2>Follow the fracture.</h2>
    <div className="eg-steps">{steps.map(({Icon,name,detail},i)=><article key={name}>
     <Icon size={36} strokeWidth={1.5}/><h3>0{i+1} / {name}</h3><p>{detail}</p>
    </article>)}</div>
    <a className="eg-return" href="#specimen">Explore the synthetic 3D illustration <ArrowUp size={16}/></a>
   </section>
   <section id="validation">
    <div className="eg-kicker">Validation</div>
    <h2>What changed in testing?</h2>
    <p>Mean encoded size fell compared with the previous adaptive encoder. Both versions met the standard detector preservation thresholds on all 24 samples per dataset.</p>
    <div className="eg-data">
     {[['CrackForest','54,143','39,247','27.51','0'],['DeepCrack','259,157','212,119','18.15','6']].map(([set,prev,current,percent,smaller])=>
      <article key={set}><h3>{set}</h3><strong>{percent}%</strong> fewer bytes
       <div><span style={{width:100-Number(percent)+'%'}}/></div>
       <p>{prev} → {current} mean bytes<br/>{smaller} of 24 outputs smaller than the original JPEG</p>
      </article>)}
    </div>
    <p>These checks measure consistency with automatically detected cracks. The detector can miss cracks marked by human annotators. Upload a ground-truth mask in the lab to measure that difference.</p>
    <a className="eg-launch" href="#lab">Try your own image <ArrowUpRight size={20}/></a>
   </section>
  </main>
 </div>
}

