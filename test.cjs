const {chromium}=require('playwright'),fs=require('fs'),assert=require('assert'),cp=require('child_process')
const server=cp.spawn('python',['-u','-c',"import app,threading;s=app.start('127.0.0.1');print('http://'+s.host+s.key);threading.Event().wait()"])
server.stderr.pipe(process.stderr)
server.stdout.once('data',async data=>{
let b
try{
b=await chromium.launch({channel:'msedge'})
const ctx=await b.newContext({viewport:{width:1280,height:720},permissions:['clipboard-read','clipboard-write']})
const p=await ctx.newPage(),q=await b.newPage({viewport:{width:1280,height:720}})
p.setDefaultTimeout(4000)
await p.goto(data.toString().trim())
fs.mkdirSync('frames',{recursive:true})
let i=0
async function shot(page,caption){
 await page.evaluate(t=>{let el=document.getElementById('caption')||document.body.appendChild(document.createElement('aside'));el.id='caption';el.style='position:fixed;bottom:0;left:0;width:100%;background:#123748;color:white;font:24px Microsoft YaHei;text-align:center;padding:21px 0;z-index:9999';el.textContent=t},caption)
 await page.screenshot({path:'frames/'+i+++'.png'})
}
const a={name:'shipin.mp4',mimeType:'video/mp4',buffer:Buffer.from([0,255,1,2])},m={name:'yinyue.mp3',mimeType:'audio/mpeg',buffer:Buffer.from('audio fixture')},v={name:'Kkk.vcf',mimeType:'text/vcard',buffer:Buffer.from('BEGIN:VCARD\\r\\nVERSION:3.0\\r\\nFN:Kkk\\r\\nEND:VCARD\\r\\n')}
async function pick(items,id='files'){
 const event=p.waitForEvent('filechooser')
 await p.click(id==='files'?'#pick_items':'button:text("导入联系人")')
 await (await event).setFiles(items)
 await p.waitForFunction(n=>document.querySelectorAll('#list div').length===n&&document.querySelector('#list').textContent.includes(''+(n===2?'yinyue':'')),items.length)
 return p.textContent('#link_msg')
}
await shot(p,'01   发送端   ｜   启动本地服务，用浏览器打开控制页')
let first=await pick([a])
await shot(p,'02   单文件   ｜   选取 shipin.mp4 测试样本，生成临时链接')
await p.click('#change_ip')
await shot(p,'03   Change IP   ｜   本次使用回环地址，跨设备可选本机局域网 IP')
await p.click('button:text("应用")')
let url=await pick([a,m])
assert.equal((await q.goto(first)).status(),404)
await shot(p,'04   批量分享   ｜   同时选取两个测试文件，上一条链接已失效')
await p.click('#button_share_url')
await shot(p,'05   Share URL   ｜   查看本批次的接收地址')
await p.click('#copy')
await p.waitForSelector('#notice:text("已复制")')
assert.equal(await p.evaluate(()=>navigator.clipboard.readText()),url)
await shot(p,'06   Copy   ｜   已核对剪贴板中的链接和页面地址一致')
await q.goto(url)
await shot(q,'07   接收端   ｜   独立浏览器会话打开链接，查看文件名与大小')
async function verify(items){
 for(const f of items){
 let event=q.waitForEvent('download')
 await q.getByText(f.name).click()
 let d=await event
 assert.equal(d.suggestedFilename(),f.name)
 assert.deepEqual(fs.readFileSync(await d.path()),f.buffer)
 console.log('PASS',f.name,f.buffer.length)
 }}
await verify([a,m])
await q.locator('a').evaluateAll(nodes=>nodes.forEach(n=>n.style.border='2px solid #008870'))
await shot(q,'08   下载验证   ｜   两个文件均已下载，逐字节比对通过')
url=await pick([v],'contact')
await shot(p,'09   联系人   ｜   导入虚拟联系人 Kkk 的 vCard 文件')
await q.goto(url)
await verify([v])
await shot(q,'10   接收名片   ｜   下载 Kkk.vcf，文件名与内容均一致')
await p.click('#stop')
await p.waitForSelector('#active',{state:'hidden'})
await shot(p,'11   停止分享   ｜   清空当前列表，撤销本批次的访问链接')
assert.equal((await q.goto(url)).status(),404)
assert.equal((await q.request.get(url+'/0')).status(),404)
await shot(q,'12   再次访问   ｜   列表和下载地址都返回 404，验证完成')
console.log('PASS clipboard, replacement and revocation')
}catch(e){console.error(e);process.exitCode=1}finally{if(b)await b.close();server.kill()}
})
