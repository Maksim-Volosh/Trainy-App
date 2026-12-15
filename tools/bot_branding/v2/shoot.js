const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1024,height:1024}});
const names=fs.readdirSync('.').filter(f=>f.endsWith('.svg')).sort();
for(const n of names){await p.goto('file://'+process.cwd()+'/'+n);await p.screenshot({path:n.replace('.svg','.png')});}
const html='<body style="margin:0;background:#222;display:grid;grid-template-columns:repeat(3,340px);gap:12px;padding:12px">'+names.map(n=>`<img src="${n.replace('.svg','.png')}" style="width:340px;border-radius:50%">`).join('')+'</body>';
fs.writeFileSync('sheet.html',html);const q=await b.newPage({viewport:{width:1076,height:728}});await q.goto('file://'+process.cwd()+'/sheet.html');await q.screenshot({path:'sheet.png'});
await b.close();})();
