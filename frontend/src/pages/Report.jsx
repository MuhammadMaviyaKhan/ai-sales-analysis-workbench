import React from 'react'
import {DollarSign,Package,TrendingUp,Trophy} from 'lucide-react'
import Charts from '../components/Charts'
import {money,percent} from '../services/api'
export default function Report({data,result}){
 const r=result || data.preview,m=r.metrics
 const rows=r.table_data
 return <>
 {result && <article id="finding" aria-live="polite"><b>{r.selected_action.replaceAll('_',' ')} · {r.api_usage.model} model / {r.api_usage.search} search</b>
 <p>{r.question}</p><h2>{r.finding}</h2><small>{r.summary}</small></article>}
 {r.warnings.map(w=><p role="alert" key={w}>{w}</p>)}
 {rows.length>0 && <>
 <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
 {[[DollarSign,'Shipped sales',money(m.total)],[Package,'Shipped orders',m.orders],[TrendingUp,'Latest change',percent(m.percent)],[Trophy,'Top product line',m.best]].map(([Icon,title,val])=>
 <article key={title}><small><Icon size={16}/>{title}</small><strong>{val}</strong></article>)}</div>
 <Charts {...r.chart_data}/>
 <article className="overflow-auto" id="results"><h3>Sales results</h3><small>{r.summary}</small>
 <table><thead><tr>{Object.keys(rows[0]).map(k=><th key={k}>{k}</th>)}</tr></thead>
 <tbody>{rows.map((row,i)=><tr key={i}>{Object.entries(row).map(([k,v])=><td key={k}>{['month','product'].includes(k)?v:k==='percent'?percent(v):money(v)}</td>)}</tr>)}</tbody></table></article></>}
 {!result&&!rows.length&&<p>{r.finding}</p>}
 <div className="grid lg:grid-cols-2 gap-4" id="sources"><article><h3>Sources & calculation rules</h3><p>{r.calculation_rule}</p>
 {r.rag_sources.map(s=><details key={s.title}><summary>{s.title} · {s.file}</summary>{s.excerpt}</details>)}</article>
 <article><h3>Market context</h3>{!r.market_context.length&&<p>Enable web search and ask for a U.S. retail report to see Census sources here.</p>}
 {r.market_context.map(s=><section key={s.url}><a href={s.url} target="_blank" rel="noreferrer">{s.title} ↗</a><small>{s.website} {s.date?.slice(0,10)}</small><p>{s.excerpt}</p></section>)}</article></div>
 </>
}
