const{chromium}=require('playwright');const[,,mode,w,n]=process.argv;(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+__dirname+'/v2.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);
const shot=async(t,f)=>{await p.evaluate(t=>seek(t),t);await p.screenshot({path:f,type:'jpeg',quality:92})};
if(mode=='still'){let i=0;for(const t of[0,.72,1.3,2,2.6,3,4.5,5.8,6.3,7.5,9,9.6,10.5,12.8,15,17.2,19,20.2,20.6,22,24.5,26,28.5,29.8,32,35,37,37.6,39,42])await shot(t,`st/${String(i++).padStart(2,0)}.jpg`)}
else for(let i=+w;i<1302;i+=+n)await shot(i/30,`fr2/${String(i).padStart(5,0)}.jpg`);await b.close()})()
