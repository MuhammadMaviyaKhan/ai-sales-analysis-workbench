const {chromium}=require('@playwright/test')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({channel:'msedge'})
 try{
 const page=await browser.newPage()
 page.setDefaultTimeout(60000)
 await page.goto('http://localhost:5173')
 await page.getByText('$5,530',{exact:true}).first().waitFor()
 await page.locator('.recharts-line-curve').first().waitFor()
 await page.locator('input[type=file]').setInputFiles({name:'change.csv',mimeType:'text/csv',
 buffer:Buffer.from(require('fs').readFileSync('../sample_data/sales.csv','utf8').replace(',700,',',900,'))})
 await page.getByText('$5,730',{exact:true}).first().waitFor()
 await page.getByText('Load sample dataset').click()
 await page.getByText('$5,530',{exact:true}).first().waitFor()
 await page.setViewportSize({width:390,height:844})
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 if(process.env.CHECK_FLOW_CONNECTION==='1'){
 const response=page.waitForResponse(r=>r.url().endsWith('/api/analyze'),{timeout:110000})
 await page.getByText('Run Analysis').click()
 const data=await (await response).json()
 assert.match(data.error || data.detail || '',/Set GEMINI_API_KEY/)
 assert.deepEqual(data.api_usage,{model:0,search:0})
 await page.getByRole('alert').getByText(/Set GEMINI_API_KEY/).or(page.getByText(/Set GEMINI_API_KEY/)).first().waitFor()
 console.log('Langflow HTTP connection verified without provider credentials')
 }
 if(process.env.LIVE_TESTS==='1'){
 await page.getByText('Run Analysis').click()
 await page.locator('#finding').waitFor({timeout:110000})
 assert.match(await page.locator('#finding').innerText(),/\$300/)
 }
 if(process.env.LIVE_MARKET==='1'){
   await page.getByLabel('Sales question').fill('Compare our September and October 2025 sales by product line and find the official U.S. Census retail sales report for October 2025.')
   await page.getByRole('switch').check()
   const response=page.waitForResponse(r=>r.url().endsWith('/api/analyze'),{timeout:110000})
   await page.getByText('Run Analysis').click()
   const data=await (await response).json()
   assert.deepEqual(data.api_usage,{model:1,search:1})
   assert.equal(data.metrics.total,5530)
   assert(data.market_context.length>0,JSON.stringify(data.warnings))
   for(const source of data.market_context){
     const url=new URL(source.url)
     assert.equal(url.protocol,'https:')
     assert(/(^|\.)census\.gov$/.test(url.hostname))
     assert(source.excerpt.trim())
     const link=page.locator('#sources a').filter({hasText:source.title}).first()
     await link.waitFor()
     assert.equal(await link.getAttribute('href'),source.url)
     console.log(source.title,url.hostname,url.pathname)
   }
 }
 console.log('Browser checks passed')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
