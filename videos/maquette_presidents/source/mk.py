css='''
@font-face{font-family:A;src:url(fonts/anton.woff2)}@font-face{font-family:B;src:url(fonts/barlow.woff2)}
*{box-sizing:border-box;margin:0}body{width:1080px;height:1920px;overflow:hidden;background:#000;font-family:A;color:#fff6e3;text-transform:uppercase}
#stage,#bg,.s,.v,#gr,#fl,#cam{position:absolute;inset:0}#stage{overflow:hidden}
#bg{inset:-80px;background:radial-gradient(circle at 50% 42%,#12b071,#07704a 42%,#011d12 100%)}
#bg.r{background:radial-gradient(circle at 50% 42%,#ef2443,#a10f26 42%,#260208 100%)}#bg.y{background:radial-gradient(circle at 50% 42%,#ffe04d,#f0b90b 48%,#7d5000 100%)}#bg.d{background:radial-gradient(circle at 50% 42%,#4a0d18,#170307 70%)}
#tex{position:absolute;inset:-80px;background-size:cover;background-position:50% 20%;filter:grayscale(1) contrast(1.7);mix-blend-mode:multiply;opacity:.38}
#ray{position:absolute;inset:-60%;opacity:.07;background:repeating-conic-gradient(#fff 0 6deg,transparent 6deg 15deg)}
.v{background:radial-gradient(circle at 50% 45%,transparent 50%,rgba(0,0,0,.6))}
#gr{inset:-200px;opacity:.13;mix-blend-mode:overlay;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='400' height='400'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.8' numOctaves='2'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='400' height='400' filter='url(%23n)'/%3E%3C/svg%3E")}
#fl{background:#fff;opacity:0}
.s{display:none}.s>*{position:absolute}.t{left:0;right:0;text-align:center;line-height:1.1;white-space:nowrap}
.l{display:inline-block;overflow:hidden;vertical-align:top;padding:0 1px}.l>i{display:inline-block;font-style:normal;white-space:pre}
.k{color:#0b0b0b}.c{display:inline-block;background:#fff6e3;color:#0b0b0b;padding:6px 28px 12px}.n{background:#0b0b0b;color:#fff6e3}.red{background:#ce1126;color:#fff6e3}
.b{font-family:B;letter-spacing:3px}
#h{position:absolute;top:150px;left:60px;right:60px;font:34px B;letter-spacing:1px;display:flex;align-items:center;gap:18px}#h .c{padding:3px 14px;border-radius:5px}#sec{margin-left:auto;letter-spacing:3px}
#p{position:absolute;top:212px;left:60px;right:60px;display:flex;gap:8px}#p i{flex:1;height:6px;background:#fff4;border-radius:3px;overflow:hidden}#p b{display:block;height:100%;background:#fff6e3}
.ph{left:0;right:0;bottom:0;height:1920px}.ph img{position:absolute;filter:drop-shadow(0 20px 50px #000a);transform-origin:50% 40%}
.card{background:#fff6e3;color:#0b0b0b;box-shadow:0 30px 70px #000a}
.row{left:110px;width:860px;height:104px;display:flex;align-items:center;font-size:54px;padding:0 30px;gap:28px}.row u{text-decoration:none;color:#a10f26;width:60px}
'''
N='img/biya2022_cut.png';Y='img/andrews_cut.png';H='img/ahidjo_cut.png'
base={N:'width:1160px;left:-40px;bottom:-30px',Y:'width:1120px;left:-20px;bottom:-60px',H:'width:1700px;left:-434px;bottom:290px;transform-origin:57% 40%;-webkit-mask-image:linear-gradient(#000 78%,transparent 99%)'}
def ph(shots): # beat,src,scale,tx,ty,mode
  return '<div class=ph>'+''.join(f'<img src={s} data-s="{b},{shots[i+1][0] if i+1<len(shots) else 999},{z},{x},{y},{m}" style="{base[s]}">' for i,(b,s,z,x,y,m) in enumerate(shots))+'</div>'
def T(y,size,txt,b,cls='',fx='roll',st=''):return f'<div class="t {cls}" data-f="{fx},{b}" style="top:{y}px;font-size:{size}px;{st}">{txt}</div>'
def L(y,size,txt,b,cls=''):return f'<div class=t data-f="wipe,{b}" style="top:{y}px;font-size:{size}px"><span class="c {cls}">{txt}</span></div>'
def S(a,b,n,body,bg='',tex='',id=''):return f'<div class=s id="{id}" data-a={a} data-b={b} data-n="{n}" data-bg="{bg}" data-x="{tex}">{body}</div>'
h=[]
h.append(S(-9,6,'Identification',ph([(-9,N,1,0,0,''),(1,Y,1.12,0,60,'red'),(2,N,1.05,0,30,''),(4,N,1.35,0,190,'bw'),(5,N,1,0,0,'')])+T(262,236,'Paul Biya',-9,'k')+L(1450,78,'Président du Cameroun',2)))
h.append(S(6,14,'Identification',ph([(6,N,1.35,0,200,'bw'),(8,N,1.02,0,20,''),(10,N,1.3,-60,150,''),(12,N,1,0,10,'')])+T(250,320,'<span data-c="0,93,2">93</span> ans',6,'','slam')+L(1440,80,"Le plus vieux chef d'État",9)+L(1565,80,'du monde',12.4,'n')))
h.append(S(14,24,"L'arrivée",ph([(14.01,H,1.22,0,70,'bw'),(16,H,1,0,0,'bw'),(18,H,1.12,30,40,'bw'),(20,H,1.0,0,10,'bw'),(22,H,1.2,0,70,'redbw')])+T(250,320,'<span data-c="2026,1982,2.4">1982</span>',14,'','slam')+L(1450,96,'Ahmadou Ahidjo',18)+L(1590,96,'démissionne',20.4,'n'),'r',H))
h.append(S(24,32,"L'arrivée",ph([(24,Y,1,0,40,'red'),(26,Y,1.22,-40,140,''),(28,Y,1,0,40,''),(30,Y,1.12,0,80,'')])+T(262,112,'Son Premier ministre',24)+T(396,138,'prend sa place',26.5,'k')+L(1470,110,'Paul Biya',29)+T(1625,38,'Photo : février 1986',29.5,'b','fade','text-shadow:0 2px 8px #000'),'',Y))
rows=lambda a,t,g:''.join(f'<div class="row card" data-f="{"left" if i%2 else "right"},{t+i*g}" style="top:{690+i*122}px"><u>{i+1}</u>{n}</div>' for i,n in enumerate(a))
h.append(S(32,40,'Le duel',T(262,90,'Depuis, en France',32)+T(375,190,'5 présidents',36,'k')+rows(['François Mitterrand','Jacques Chirac','Nicolas Sarkozy','François Hollande','Emmanuel Macron'],33,1),''))
h.append(S(40,46,'Le duel',T(262,90,'Aux États-Unis',40)+T(375,190,'7 présidents',43,'k')+rows(['Ronald Reagan','George H. W. Bush','Bill Clinton','George W. Bush','Barack Obama','Donald Trump','Joe Biden'],40.5,.5),'r'))
h.append(S(46,52,'Le duel',ph([(48,N,1,0,0,''),(49,N,1.45,0,300,'bw'),(50,N,1.05,0,20,'')])+T(262,130,'Au Cameroun ?',46,'k')+T(1390,230,'Un seul',48,'','slam','text-shadow:0 10px 40px #000c'),'y',N))
h.append(S(52,62,'La règle',T(250,320,'2008',52,'','slam')+'<div class=card data-f="tilt,54" style="left:110px;top:700px;width:860px;height:540px;padding:50px"><div class=b style="font-size:38px;color:#a10f26">Constitution · article 6</div><div style="height:5px;background:#0b0b0b;margin:20px 0 40px"></div><div style="font-size:84px;line-height:1.35">Le président est<br>rééligible <span style="position:relative">une fois<span id=st style="position:absolute;left:-10px;top:54%;height:14px;background:#ce1126;width:0"></span></span></div></div>'+L(1330,86,'Plus de limite',58,'n')+L(1465,86,'de mandats',60),'r',N))
h.append(S(62,74,'Élection',T(250,320,'2025',62,'','slam')+L(640,124,'8<span style="text-transform:none">e</span> mandat',65)+'''<div data-f="up,66" style="left:90px;right:90px;top:890px;font-size:56px">Paul Biya <span style="float:right" data-c="0,53.66,3,66">53,66 %</span><div style="height:60px;background:#0006;margin:12px 0 40px"><div data-w="53.66,66,3" style="height:100%;background:#fcd116"></div></div>Issa Tchiroma Bakary <span style="float:right" data-c="0,35.19,3,66">35,19 %</span><div style="height:60px;background:#0006;margin:12px 0 26px"><div data-w="35.19,66,3" style="height:100%;background:#fff6e3"></div></div><div class=b style="font-size:32px">Résultats officiels · Conseil constitutionnel</div></div>'''+'<div class=t data-f="stamp,70" style="top:1390px;font-size:88px"><span class="c red">Contesté par l\'opposition</span></div>','',N))
h.append(S(74,86,'La suite',T(262,90,'Fin du mandat prévue',74,'k')+T(370,320,'2032',76,'k','slam')+'''<div class=k data-f="up,75" style="left:90px;width:900px;top:900px;height:200px"><div style="position:absolute;top:30px;left:0;width:100%;height:24px;background:#0003"></div><div data-w="100,75,4" style="position:absolute;top:30px;height:24px;background:#0b0b0b"></div><div style="position:absolute;top:80px;left:0;font-size:60px">1982</div><div style="position:absolute;top:80px;right:0;font-size:60px">2032</div><div style="position:absolute;top:80px;width:100%;text-align:center;font-size:60px;color:#a10f26">50 ans</div></div>'''+'<div class=t data-f="slam,81" style="top:1130px;font-size:300px"><span class="c n" style="padding:0 50px 20px">99 ans</span></div>','y',N))
h.append(S(86,94,'Verdict',ph([(86,Y,1,0,40,'bw'),(87,N,1.5,0,330,'bw'),(88,N,1,0,0,''),(89,N,1.2,0,110,''),(91,N,1.03,0,10,'red')])+T(262,236,'Paul Biya',86,'k')+L(1400,120,'Sagesse ?',89)+L(1560,104,'Trop longtemps ?',91,'n')))
h.append(S(94,999,'Verdict',T(620,215,'Ton verdict',94,'','slam')+L(890,116,'en commentaire',96)+T(1130,46,'Dossier n°2 : à toi de choisir',98,'b','fade'),'r',N))
js='''
const B=60/145,O=.25,S=[...document.querySelectorAll('.s')],P=document.getElementById('p'),$=i=>document.getElementById(i);S.forEach(()=>P.innerHTML+='<i><b></b></i>');
document.querySelectorAll('[data-f^=roll]').forEach(e=>{e.innerHTML=[...e.textContent].map(c=>`<span class=l><i>${c}</i></span>`).join('')});
const cl=x=>Math.max(0,Math.min(1,x)),eo=x=>1-(1-cl(x))**4,rn=n=>{const x=Math.sin(n*127.1)*43758.5;return x-Math.floor(x)};
const MODE={'':'',bw:'grayscale(1) contrast(1.25)',redbw:'grayscale(1) contrast(1.4) sepia(1) saturate(6) hue-rotate(-50deg)',red:'grayscale(1) contrast(1.35) brightness(1.05)'};
const cuts=S.map(s=>+s.dataset.a).slice(1);
window.seek=T=>{const b=(T-O)/B,ph=b<0?1:b%1,pulse=b<0?0:Math.exp(-ph*5),bar=b>=0&&Math.floor(b)%4==0?1:.45;
 let since=99;cuts.concat([0]).forEach(c=>{if(b>=c)since=Math.min(since,(b-c)*B)});let to=99;cuts.forEach(c=>{if(b<c)to=Math.min(to,(c-b)*B)});
 let slam=99;S.forEach(s=>s.querySelectorAll('[data-f^=slam],[data-f^=stamp]').forEach(e=>{const d=+e.dataset.f.split(',')[1];if(b>=d)slam=Math.min(slam,(b-d)*B)}));
 const hit=Math.exp(-since*14),sh=Math.exp(-slam*12)*26+hit*14,f=Math.floor(T*30);
 const inn=1-eo(since/.28),out=to<.1?(1-to/.1)**2:0;let idx=S.findIndex(s=>b<+s.dataset.b);const dir=[[0,1],[1,0],[-1,0]][idx%3];
 $('cam').style.transform=`translate(${(rn(f)-.5)*sh+dir[0]*(inn*420-out*300)}px,${(rn(f+99)-.5)*sh+dir[1]*(inn*420-out*300)}px) scale(${1+inn*.22+out*.12+pulse*.014*bar})`;
 const bl=inn*16+out*12;const ca=Math.round(hit*26+Math.exp(-slam*12)*18+pulse*bar*3);$('ra').setAttribute('dx',ca);$('ba').setAttribute('dx',-ca);
 $('stage').style.filter=(ca>1?'url(#rgb) ':'')+(bl>.6?`blur(${bl}px)`:'')||'none';
 $('fl').style.opacity=since<.12?.75*(1-since/.12):0;
 S.forEach((s,i)=>{const a=+s.dataset.a,z=Math.min(+s.dataset.b,104),on=i==idx,lo=Math.max(a,0);s.style.display=on?'block':'none';P.children[i].firstChild.style.width=100*cl((b-lo)/(z-lo))+'%';if(!on)return;
  $('bg').className=s.dataset.bg;$('tex').style.backgroundImage=s.dataset.x?`url(${s.dataset.x})`:'none';$('sec').textContent=s.dataset.n;
  $('tex').style.transform=`scale(${1.1+(b-lo)*.012+pulse*.02})`;
  s.querySelectorAll('[data-s]').forEach(e=>{const[p,q,zo,x,y,m]=e.dataset.s.split(','),u=(b-p)*B,v=b>=+p&&b<+q;e.style.display=v?'block':'none';if(!v)return;
   const sn=p<0?0:1-eo(u/.16),g=sn>.04?` blur(${sn*9}px)`:'';if(m.startsWith('red')&&b<+q)$('bg').className=s.dataset.bg=='r'?'d':'r';
   e.style.filter=MODE[m]+' drop-shadow(0 20px 50px #000a)'+g;e.style.transform=`translate(${x}px,${y}px) scale(${zo*(1+sn*.16+Math.max(0,p<0?b*.006:u*.03)+pulse*.022*bar)}) rotate(${sn*(i%2?2:-2)}deg)`});
  s.querySelectorAll('[data-f]').forEach(e=>{const[k,d]=e.dataset.f.split(','),u=(b-d)*B,o=eo(u/.35);let m='';e.style.opacity=u>=0?1:0;
   if(k=='roll'){[...e.querySelectorAll('.l>i')].forEach((c,j)=>{const q=eo((u-j*.022)/.3);c.style.transform=`translateY(${(1-q)*115}%)`});m=`scale(${1+pulse*.02*bar})`}
   if(k=='fade')e.style.opacity=cl(u/.2);
   if(k=='wipe'){const q=eo(u/.22);e.style.clipPath=`inset(0 ${(1-q)*100}% 0 0)`;m=`translateX(${(1-q)*-60}px) scale(${1+pulse*.018*bar})`}
   if(k=='slam')m=`scale(${1+(1-eo(u/.22))*1.9+pulse*.025*bar})`;if(k=='stamp')m=`scale(${1+(1-eo(u/.18))*2.2+pulse*.02}) rotate(-4deg)`;
   if(k=='left')m=`translateX(${(o-1)*1100}px) skewX(${(1-o)*-18}deg)`;if(k=='right')m=`translateX(${(1-o)*1100}px) skewX(${(1-o)*18}deg)`;
   if(k=='up')m=`translateY(${(1-o)*500}px)`;if(k=='tilt')m=`perspective(1600px) translateY(${(1-o)*1000}px) rotateX(${(1-o)*50}deg) rotate(${-3+u*.7}deg) scale(${1+pulse*.02*bar})`;
   e.style.transform=m});
  s.querySelectorAll('[data-c]').forEach(e=>{const[x,y,d,o=a]=e.dataset.c.split(',').map(Number),v=x+(y-x)*eo((b-o)/d);e.textContent=y%1?v.toFixed(2).replace('.',',')+' %':Math.round(v)});
  s.querySelectorAll('[data-w]').forEach(e=>{const[w,o,d]=e.dataset.w.split(',').map(Number);e.style.width=w*eo((b-o)/d)+'%'});
  if(s.contains($('st')))$('st').style.width=106*eo((b-56)/1)+'%';
 });$('ray').style.transform=`rotate(${b*3+(b>0?eo(ph)*2:0)}deg)`;$('gr').style.transform=`translate(${rn(f)*180}px,${rn(f+7)*180}px)`};
'''
open('v2.html','w').write(f'''<!doctype html><meta charset=utf-8><style>{css}</style>
<svg width=0 height=0 style="position:absolute"><filter id=rgb x=0 y=0 width="100%" height="100%" color-interpolation-filters="sRGB"><feColorMatrix in=SourceGraphic values="1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0" result=r /><feOffset id=ra in=r dx=0 result=r2 /><feColorMatrix in=SourceGraphic values="0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 1 0" result=g /><feColorMatrix in=SourceGraphic values="0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 1 0" result=b /><feOffset id=ba in=b dx=0 result=b2 /><feBlend in=r2 in2=g mode=screen result=rg /><feBlend in=rg in2=b2 mode=screen /></filter></svg>
<div id=stage><div id=bg></div><div id=tex></div><div id=ray></div><div id=cam>{''.join(h)}</div><div class=v></div></div><div id=gr></div><div id=h><span class=c>Dossier n°1</span><span>Paul Biya</span><span id=sec></span></div><div id=p></div><div id=fl></div><script>{js}</script>''')
