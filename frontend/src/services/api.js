const base=import.meta.env.VITE_API_BASE || '/api'
export async function api(path, body) {
  const form=body instanceof FormData
  const res=await fetch(base+path,body ? {method:'POST',headers:form?{}:{'Content-Type':'application/json'},body:form?body:JSON.stringify(body)}:{})
  const data=await res.json().catch(()=>null)
  if(!res.ok || !data) throw Error(data?.error || (typeof data?.detail==='string'?data.detail:'Check the FastAPI server and request.'))
  return data
}
export const money=n=>n==null?'—':n.toLocaleString('en-US',{style:'currency',currency:'USD',minimumFractionDigits:0,maximumFractionDigits:2})
export const percent=n=>n==null?'—':n+'%'
