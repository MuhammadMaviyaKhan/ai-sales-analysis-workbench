import {useEffect,useState,useRef} from 'react'
import {api} from '../services/api'
export function useSales(){
 const [data,setData]=useState(null),[result,setResult]=useState(null)
 const [busy,setBusy]=useState(''),[error,setError]=useState('')
 const lock=useRef(false)
 async function run(label,fn){
   if(lock.current)return
   lock.current=true
   setBusy(label);setError('')
   try{await fn()}catch(e){setError(e.message)}finally{lock.current=false;setBusy('')}
 }
 function load(file){
   return run('Loading data',async()=>{
     setResult(null);setData(null)
     const form=new FormData()
     if(file)form.append('file',file)
     const value=file?await api('/upload',form):await api('/sample-data')
     setData({...value,name:file?.name || 'sales.csv · Sample'})
   })
 }
 useEffect(()=>{load()},[])
 function analyze(question,search){
   return run('Analyzing',async()=>{
     setResult(null)
     setResult({...await api('/analyze',{question,search,rows:data.rows}),question})
   })
 }
 return {data,result,busy,error,load,analyze}
}
