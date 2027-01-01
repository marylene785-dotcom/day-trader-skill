const{chromium}=require('playwright');const[,,mode,w,n]=process.argv;(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+__dirname+'/v.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);
const shot=async(t,f)=>{await p.evaluate(t=>seek(t),t);await p.screenshot({path:f,type:'jpeg',quality:92})};
if(mode=='still'){let i=0;for(const t of[0,2.4,6.4,10.4,14,17,19.1,21.5,26.1,31.5,35.7,39.2,42])await shot(t,`st/${String(i++).padStart(2,0)}.jpg`)}
else for(let i=+w;i<1290;i+=+n)await shot(i/30,`fr/${String(i).padStart(5,0)}.jpg`);await b.close()})()
