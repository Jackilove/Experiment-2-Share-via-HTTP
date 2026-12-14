const {chromium}=require('playwright'),fs=require('fs'),assert=require('assert'),cp=require('child_process')
const server=cp.spawn('python',['-u','-c',"import app,threading;s=app.start('127.0.0.1');print('http://'+s.host+'/'+s.key);threading.Event().wait()"])
server.stderr.pipe(process.stderr)
server.stdout.once('data',async data=>{
let b
try{
b=await chromium.launch({channel:'msedge'})
const ctx=await b.newContext({viewport:{width:1280,height:800},permissions:['clipboard-read','clipboard-write']})
const p=await ctx.newPage(),q=await b.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true})
for(let page of [p,q]){page.setDefaultTimeout(5500);page.on('pageerror',console.error);page.on('dialog',d=>d.accept())}
await p.goto(data.toString().trim())
fs.mkdirSync('frames',{recursive:true})
let i=0
async function shot(t){
 await p.evaluate(t=>{let el=document.getElementById('caption')||document.body.appendChild(document.createElement('div'));el.id='caption';el.style='position:fixed;bottom:0;left:0;width:100%;background:#192744;color:white;font:21px Microsoft YaHei;text-align:center;padding:18px 0';el.textContent=t},t)
 await p.screenshot({path:'frames/d'+i+'.png'})
 await q.screenshot({path:'frames/m'+i+++'.png'})
}
await p.waitForSelector('#badge:text("待连接")')
await shot('01   渡口   /   Share via HTTP     ·     启动电脑端，准备连接手机')
await p.click('#open')
await p.waitForSelector('#qr svg:not(.lucide)')
await shot('02   同一 Wi-Fi 下，用 iPhone 相机扫描二维码')
await p.selectOption('#ip','127.0.0.1')
await p.click('#copy')
await p.waitForSelector('#notice:text("已复制")')
let url=await p.evaluate(()=>navigator.clipboard.readText())
assert.equal(url,await p.textContent('#link'))
await q.goto(url);await q.waitForSelector('#badge:text("已连接")')
await shot('03   本次用回环地址和 390 × 844 手机视口模拟连接')
const a={name:'旅行清单.txt',mimeType:'text/plain',buffer:Buffer.from('相机、充电器、水杯')},m={name:'Kkk.vcf',mimeType:'text/vcard',buffer:Buffer.from('BEGIN:VCARD\r\nVERSION:3.0\r\nFN:Kkk\r\nEND:VCARD\r\n')},v={name:'照片.png',mimeType:'image/png',buffer:fs.readFileSync('frames/m2.png')}
async function pick(page,items,id='#pick'){
 const event=page.waitForEvent('filechooser')
 await page.click(id)
 await (await event).setFiles(items)
 await page.waitForSelector('#notice:text("已发送")')
}
async function verify(page,f){
 const el=page.locator('.file').filter({hasText:f.name}).locator('a')
 let event=page.waitForEvent('download')
 await el.click()
 let d=await event
 assert.equal(d.suggestedFilename(),f.name)
 assert.deepEqual(fs.readFileSync(await d.path()),f.buffer)
 console.log('PASS',f.name,f.buffer.length)
 return el.getAttribute('href')
}
await pick(p,[a,m])
await shot('04   电脑多选文本和联系人名片，发布到本次连接')
await q.getByText(a.name).waitFor()
await shot('05   手机自动显示文件列表，无需手动刷新')
let old=await verify(q,a);await verify(q,m)
await shot('06   手机下载两份文件，逐字节比对通过')
await pick(q,[v])
await shot('07   手机选择 PNG 图片，回传电脑')
await p.getByText(v.name).waitFor()
await shot('08   电脑收件箱自动更新，手机端无法浏览收件箱')
assert.equal(await q.locator('.file').count(),2)
await verify(p,v)
await shot('09   电脑下载图片，文件名与内容核对通过')
await p.click('#clear');await p.getByText(v.name).waitFor({state:'hidden'})
await shot('10   保存后清空收件箱，释放临时空间')
await pick(p,[m],'#vc')
await q.getByText(a.name).waitFor({state:'hidden'})
assert.equal((await q.request.get(new URL(old,url).href)).status(),404)
await shot('11   单独分享名片，上一批文件的下载地址已失效')
assert(await q.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
await p.click('#stop');await q.waitForSelector('#badge:text("中断")')
assert.equal((await q.request.get(url)).status(),404)
await shot('12   结束连接后二维码失效，原手机地址返回 404')
}catch(e){console.error(e);process.exitCode=1}finally{if(b)await b.close();server.kill()}
})
