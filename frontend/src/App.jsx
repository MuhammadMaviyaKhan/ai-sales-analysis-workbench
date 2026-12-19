import React,{useState} from 'react'
import {LayoutDashboard,ChartNoAxesCombined,Table2,BookOpen,Upload,Globe,ArrowRight,FileSpreadsheet,Sparkles,Database} from 'lucide-react'
import Report from './pages/Report'
import {useSales} from './hooks/useSales'
const questions=[
 'Which product line lost the most shipped sales from September to October 2025?',
 'Show monthly shipped-sales trends.',
 'Compare September and October sales by product line.',
 'Which product line performed best?',
 'Calculate total shipped sales.',
 'Compare our sales and find the official U.S. retail sales report for October 2025.',
 'What was our profit?']
export default function App(){
 const {data,result,busy,error,load,analyze}=useSales()
 const [question,ask]=useState(questions[0]),[search,toggle]=useState(false),[drag,hover]=useState(false)
 return <div id="overview">
 <aside><h2><ChartNoAxesCombined size={30}/>Sales Workbench</h2>
 <nav>{[[LayoutDashboard,'Overview','overview'],[Database,'Dataset','dataset'],[Sparkles,'Ask AI','ask'],...(data&& (result||data.preview).table_data.length?[[Table2,'Sales results','results']]:[]),...(data?[[BookOpen,'Sources','sources']]:[])].map(([Icon,label,id])=>
 <a href={'#'+id} key={id}><Icon size={18}/>{label}</a>)}</nav><footer>Hobby Shop<br/>United States · USD</footer></aside>
 <main className="flex flex-col gap-5">
 <header><b>WORKSPACE　 /　 SALES</b><h1>Sales overview</h1><p>Explore shipped orders and compare product lines.</p></header>
 <div className="grid lg:grid-cols-[minmax(235px,1fr)_2fr] gap-4">
 <article id="dataset"><h3>Sales dataset</h3>
 <label className={drag?'drop active':'drop'} onDragOver={e=>{e.preventDefault();hover(true)}} onDragLeave={()=>hover(false)}
 onDrop={e=>{e.preventDefault();hover(false);if(e.dataTransfer.files.length)load(e.dataTransfer.files[0])}}>
 <Upload size={20}/>Drop CSV or browse<input type="file" disabled={!!busy} className="sr-only" accept=".csv" onChange={e=>{if(e.target.files.length)load(e.target.files[0]);e.target.value=''}}/></label>
 <small><FileSpreadsheet size={16}/>{data?data.name+' · '+data.rows.length+' rows':'CSV up to 1 MB'}</small>
 <button disabled={!!busy} onClick={()=>load()}>Load sample dataset</button></article>
 <article id="ask"><form onSubmit={e=>{e.preventDefault();analyze(question.trim(),search)}}>
 <div className="flex flex-wrap justify-between gap-2"><h3><Sparkles size={18}/>Ask about your sales</h3>
 <select aria-label="Example questions" value="" onChange={e=>ask(e.target.value)}><option value="" disabled>Example questions</option>{questions.map(q=><option key={q}>{q}</option>)}</select></div>
 <textarea aria-label="Sales question" maxLength={800} value={question} onChange={e=>ask(e.target.value)}/>
 <div className="flex items-center flex-wrap justify-between gap-3">
 <label><input type="checkbox" role="switch" checked={search} onChange={e=>toggle(e.target.checked)}/><Globe size={16}/> Search the Web</label>
 <button className="run" disabled={!data||!!busy||!question.trim()}>{busy||'Run Analysis'}<ArrowRight size={17}/></button></div>
 </form></article></div>
 {error&&<p role="alert">{error}</p>}
 {data&&<><b>{result?'ANALYSIS RESULTS':'DATA PREVIEW · SHIPPED ONLY'}</b><Report data={data} result={result}/></>}
 </main></div>
}
