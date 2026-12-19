import React from 'react'
import {ResponsiveContainer,LineChart,Line,CartesianGrid,Tooltip,XAxis,YAxis,BarChart,Bar} from 'recharts'
import {money} from '../services/api'
const axis={axisLine:false,tickLine:false,fontSize:11,stroke:'#627184'}
const label=m=>new Date(m+'-01T00:00').toLocaleDateString('en-US',{month:'short',year:'numeric'})
export default function Charts({monthly,products}){
 const prev=monthly.at(-2)?.month,last=monthly.at(-1)?.month
 return <div className="grid xl:grid-cols-2 gap-4" id="charts">
 <article><h3>Monthly shipped sales</h3><small>Revenue in USD</small>
 <ResponsiveContainer width="100%" height={225}><LineChart data={monthly} margin={{top:25,right:35,bottom:6}}>
 <CartesianGrid vertical={false} strokeDasharray="4 4"/><XAxis {...axis} dataKey="month" tickFormatter={label} padding={{left:24,right:8}} dy={10}/>
 <YAxis {...axis} tickFormatter={money} width={76} domain={['auto','auto']}/><Tooltip formatter={money}/>
 <Line dataKey="sales" name="Shipped" stroke="#008760" strokeWidth={3} dot={{r:5,fill:'white',strokeWidth:3}}/></LineChart></ResponsiveContainer></article>
 <article><h3>Product line comparison</h3><small>{prev && <><i/> {label(prev)}　</>}<i className="green"/> {label(last)}</small>
 <div className="max-h-[225px] overflow-auto"><ResponsiveContainer width="100%" height={Math.max(218,products.length*52)}>
 <BarChart layout="vertical" data={products} barSize={11} margin={{top:10,right:30}}>
 <CartesianGrid horizontal={false} strokeDasharray="4 4"/><XAxis {...axis} type="number" tickFormatter={money}/>
 <YAxis {...axis} type="category" dataKey="product" width={105} interval={0}/><Tooltip formatter={money}/>
 {prev&&<Bar name={label(prev)} dataKey="previous" fill="#b6c8df" radius={[0,4,4,0]}/>}
 <Bar name={label(last)} dataKey="current" fill="#008760" radius={[0,4,4,0]}/></BarChart></ResponsiveContainer></div></article></div>
}
