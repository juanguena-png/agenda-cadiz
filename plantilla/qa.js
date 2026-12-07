// QA anti-recortes (lo ejecuta render.py tras dibujar cada diapositiva/story de eventos). Devuelve la lista de problemas: texto truncado o cortado, fuera de su caja,
// fuera de la zona segura, tapado por un adorno, cinta o guirnalda pisando foto/texto. Lista vacía = todo cabe.
() => {
 const res=[]; for(const ev of document.querySelectorAll('.ev.nav')){const g=[...ev.querySelectorAll('.guir')].find(x=>getComputedStyle(x).display!=='none'); const c=ev.querySelector('.cinta'), f=ev.querySelector('.foto'); if(!g)continue; const cr=c&&c.getBoundingClientRect(), fr=f&&f.getBoundingClientRect(); const hit=(a,b)=>!(a.right<=b.left+1||a.left>=b.right-1||a.bottom<=b.top+1||a.top>=b.bottom-1); for(const b of g.querySelectorAll('circle')){const br=b.getBoundingClientRect(); if(cr&&hit(br,cr)){res.push(['guirnalda-pisa-cinta']);break} if(fr&&hit(br,fr)){res.push(['guirnalda-pisa-foto']);break}}} for(const c of document.querySelectorAll('.cinta')){const ev=c.closest('.ev'); if(!ev)continue; const a=c.getBoundingClientRect(), b=ev.getBoundingClientRect(), cs=getComputedStyle(ev); const il=b.left+parseFloat(cs.borderLeftWidth), it=b.top+parseFloat(cs.borderTopWidth); if(a.left<il-0.5||a.top<it-0.5||a.right>b.right+0.5)res.push(['cinta-cortada',c.textContent.trim(),Math.round(il-a.left)]);} const W=innerWidth,H=innerHeight; const lienzo=document.querySelector('.lienzo');
 const skip=e=>e.closest('.deco,.guir,.guirnalda,.nevada,.nieve,.cinta,.esq,.logo,.pie,.cab,svg,.marcaS')||e.classList.contains('foto');
 const els=[...lienzo.querySelectorAll('*')].filter(e=>!skip(e)&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()));
 for(const e of els){
  const r=e.getBoundingClientRect(); const txt=e.textContent.trim().slice(0,40);
  if(r.width===0||r.height===0){res.push(['oculto',txt]);continue}
  // truncado con «…» o recortado por su propia caja
  const cs=getComputedStyle(e);
  if((cs.overflow!=='visible'||cs.webkitLineClamp!=='none')&&(e.scrollHeight>e.clientHeight+0.5*(parseFloat(cs.lineHeight)||parseFloat(cs.fontSize)*1.2)))res.push(['truncado',txt,e.scrollHeight,e.clientHeight]);
  // recortado por un ancestro con overflow oculto
  let p=e.parentElement; while(p&&p!==document.body){const c=getComputedStyle(p); if(c.overflow!=='visible'){const q=p.getBoundingClientRect(); if(r.bottom>q.bottom+3||r.top<q.top-3||r.right>q.right+3||r.left<q.left-3){res.push(['fuera-de-caja',txt,Math.round(r.bottom-q.bottom)]);break}} p=p.parentElement}
  {const rg=document.createRange(); const nodos=[...e.childNodes].filter(n=>n.nodeType===3&&n.textContent.trim()); let hit=null;
   for(const n of nodos){rg.selectNodeContents(n); for(const lr of rg.getClientRects()){ for(const a of document.querySelectorAll('.guir,.cinta,.esq')){ if(getComputedStyle(a).display==='none')continue; const ar=a.getBoundingClientRect(); if(!(lr.right<ar.left+2||lr.left>ar.right-2||lr.bottom<ar.top+2||lr.top>ar.bottom-2)){hit=a.getAttribute('class');break} } if(hit)break} if(hit)break}
   if(hit)res.push(['tapado-por-adorno',txt,hit]);}
  if(r.bottom>H+1||r.right>W+1||r.left<-1||r.top<-1)res.push(['fuera-de-lienzo',txt]);
  const z=document.querySelector('.story .zona'); if(z){const q=z.getBoundingClientRect(); if(r.bottom>q.bottom+1||r.top<q.top-1)res.push(['fuera-zona-segura',txt])}
 }

 // contraste: el texto debe leerse sobre su fondo (relación ≥ 3). Se salta si el fondo es una foto.
 const _num=s=>(s.match(/rgba?\([^)]*\)/g)||[]).map(x=>x.match(/[\d.]+/g).map(Number));
 const _lum=([r,g,b])=>{const f=v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)};return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b)};
 const _bg=e=>{for(let n=e;n&&n!==document.documentElement;n=n.parentElement){const s=getComputedStyle(n); if(/url\(/.test(s.backgroundImage))return null; if(/gradient/.test(s.backgroundImage)){const bi=s.backgroundImage, i0=bi.indexOf('gradient('); let d=0,j=i0+8; for(;j<bi.length;j++){if(bi[j]==='(')d++; else if(bi[j]===')'){d--; if(d===0)break}} const cs=_num(bi.slice(i0,j+1)).filter(c=>c.length<4||c[3]>0.5); if(cs.length)return cs} const c=_num(s.backgroundColor)[0]; if(c&&(c.length<4||c[3]>0.6))return [c]} return null};
 for(const e of els){const bg=_bg(e); if(!bg)continue; const tc=_num(getComputedStyle(e).color)[0]; if(!tc)continue; const lt=_lum(tc); let peor=99; for(const b of bg){const lb=_lum(b); const r=(Math.max(lt,lb)+0.05)/(Math.min(lt,lb)+0.05); if(r<peor)peor=r} if(peor<3)res.push(['bajo-contraste',e.textContent.trim().slice(0,40),+peor.toFixed(1)])}
 return res }
