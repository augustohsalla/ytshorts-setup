// Vertical river story. Times in direction.planos are in output seconds.
const water='#52d5ff'
function drop(x,y,s,color){
 at(x,y,0,s,()=>shape('M0 -40 Q-45 14 -18 30 Q0 44 18 30 Q45 14 0 -40',color,B,4))
}
function rail(t){
 rect(58,1549,832,78,'#092234ed',25)
 line('M153 1590 H809','#6792a6',7)
 const [begin,g,r,f,end]=dir.marcos||[3.9,8,12,23,35]
 const x=153+620*clamp((t-begin)/(end-begin))
 line('M153 1590 H'+x,water,9)
 line('M78 1581 H127 Q143 1581 143 1600 M106 1580 V1566 M94 1566 H118',W,9)
 line('M817 1587 L844 1564 L871 1587 M825 1585 V1611 H863 V1585',W,7)
 for(const [time,label] of [[g,'GUANDU'],[r,'PARAÍBA'],[f,'FOZ'],[end,'ATAFONA']]){
   const px=153+620*(time-begin)/(end-begin)
   dot(px,1590,8,t>=time?Y:W)
   text(label,px,1611,26,t>=time?Y:W,97)
 }
 drop(x,1578,.61,t<g?W:t<r?water:t<f?Y:t<end?'#fe9158':Y)
}
function receipt(u,paid){
 at(507,950+(paid?220: -125)*(1-ease(u/.33)),paid?-.06:.04,1,()=>{
  c.beginPath();c.rect(-370,-310,740,620*ease(u/.42));c.clip()
  torn(-344,-277,688,554,W)
  text('CONTA DA ÁGUA',0,-173,81,B,600)
  c.setLineDash([18,14]);line('M-299 -93 H299',B,5);c.setLineDash([])
  text('SUA PARTE:',0,-19,65,B,550,'S')
  if(paid){
   at(0,115,-.07,snap(u),()=>{
    c.strokeStyle='#b62820';c.lineWidth=9;c.strokeRect(-285,-67,570,134)
    line('M-253 0 l30 30 l47 -66','#b62820',14)
    text('FAZ PARTE',47,0,79,'#b62820',416)
   })
  }else text('???',0,115,138,u<.95&&sin(u*14)>0?B:R)
 })
}
function splitRiver(u){
 rect(54,550,965,825,'#0b1f2ccf',12)
 const p=ease(u/1.3)
 line('M533 610 V808 Q533 895 673 961 L803 1115',water,103-38*p)
 line('M533 808 Q533 895 390 961 L257 1115',Y,20+105*p)
 line('M533 610 V795',water,145)
 card('PARAÍBA DO SUL',533,666,62,0,W,u+.2)
 for(const [x,label,color] of [[257,'GUANDU',Y],[803,'MAR',water]]){
  line('M'+(x-45)+' 1107 l45 53 l45 -53',color,22)
  card(label,x,1246,68,0,color,u+.15)
 }
}
function coast(u,grid){
 if(grid){
  const elapsed=max(0,u-1.7)
  at(530,886,.15,1,()=>{
   for(let row=0;row<5;row++)for(let col=0;col<7;col++){
    const s=1-clamp((elapsed-.24*(4-row)-.06*col)/.26)
    if(s)at((col-3)*100,50+row*82,0,s,()=>{
     rect(-41,-32,82,64,'#fffcde95',4)
     c.strokeStyle=W;c.lineWidth=4;c.strokeRect(-41,-32,82,64)
    })
   }
  })
 }else{
  const y=752+ease(u/1.2)*167
  c.beginPath();c.moveTo(40,545);c.lineTo(1040,545)
  for(let x=1040;x>=40;x-=5)c.lineTo(x,y+.123*(x-540)+13*sin(x*.028+u*9))
  c.closePath();c.fillStyle='#0978bd88';c.fill()
  c.setLineDash([25,21]);line('M45 695 L1034 817',Y,9);c.setLineDash([])
  card('ATAFONA • RJ',331,1195,57,-.04,W,u+.3,477)
 }
 rect(234,1310,618,60,'#071829b8',8);text('Copernicus Sentinel-2 • ilustração',543,1340,32,W,730,'S')
}
function drawRiver(t){
 const {l}=state(t), [start,img,title,kind]=dir.planos.findLast(s=>s[0]<=t)
 const u=t-start, z=1.02+.04*clamp(u/.8)
 const bg=once('blur-'+img,()=>{
  const canvas=document.createElement('canvas');canvas.width=90;canvas.height=160
  const ctx=canvas.getContext('2d');ctx.filter='blur(4px)';ctx.drawImage(I[img],-95,-15,280,190);return canvas
 })
 c.drawImage(bg,0,0,1080,1920);rect(0,0,1080,1920,'#09192886')
 c.globalAlpha=.11;pic('kraft',0,0,1080,1920);c.globalAlpha=1
 layer('collage')
 rect(30,535,1020,866,W,3)
 c.save();c.beginPath();c.rect(40,545,1000,846);c.clip()
 if(kind==='costa'||kind==='grade')pic(img,40,545,1000,846,2*z,.47,.34)
 else if(kind==='menos')at(540,968,0,1,()=>{c.scale(-1,1);c.filter='grayscale(.85)';pic(img,-500,-423,1000,846,z)})
 else pic(img,40,545,1000,846,kind==='foz'?1:1.08+.045*sin(u*1.3),.48+.11*sin(u*.73),.5)
 if(kind==='costa'||kind==='grade')coast(kind==='grade'&&dir.quarteiroes?t-dir.quarteiroes+1.7:u,kind==='grade')
 if(kind==='elos'){
  photo('ph_atafona_sentinel',700,1160,512,290,.045,1.35,.45,.36)
  arrow(410,1100,-.1,1.6)
 }
 if(kind==='cupom'||kind==='pago')receipt(u,kind==='pago')
 if(kind==='arquivo'){
  rect(42,550,997,840,'#09213581')
  rect(42,550,997,840,'#61360745')
  for(let i=0;i<14;i++)for(let x of [64,976])rect(x,570+i*60,38,30,B,4)
  card('RIO PARAÍBA DO SUL',521,1130,72,-.045,W,u+.2)
  // Schematic pump, no facility identification.
  line('M160 932 H370 V803 H810 V948',B,88)
  line('M160 932 H370 V803 H810 V948',water,62)
  dot(562,803,122,W);dot(562,803,107,B)
  at(562,803,u*3,1,()=>{for(let j=0;j<4;j++)at(0,0,j*PI/2,1,()=>line('M0 0 Q-11 -57 32 -70',Y,23))})
 }
 if(kind==='divisao')splitRiver(u)
 if(kind==='mapa'){
  rect(40,545,1000,846,'#091e2ee8')
  at(-60,-10,0,1.16,()=>municipality(l.events.find(e=>e.city),u+.5))
  const p=clamp(u/3.2)
  c.setLineDash([850*p,2000]);line('M261 1080 Q510 1050 907 832',water,13);c.setLineDash([])
  drop(261+498*p+148*p*p,1080-60*p-188*p*p,.86,Y)
  circle(907,832,75,69,(u-3.15)*3)
 }
 if(kind==='foz')circle(530,881,173,152,u*2,Y)
 if(kind==='menos'){
  card('MENOS ÁGUA ↓',458,829,88,-.046,Y,u+.12)
  card('MENOS AREIA ↓',595,1066,88,.035,W,u-.75)
 }
 if(kind==='areia'||kind==='pausa'){
  const pause=dir.pausa_musical[0],p=min(t,pause)
  if(t>=pause&&t<dir.pausa_musical[1])rect(40,545,1000,846,'#040c1699')
  c.globalAlpha=1-clamp((t-pause-.18)/.72)
  for(let k=0;k<154;k++){
   const x=(k*257+p*(285+48*sin(k)))%1070
   dot(x,939+135*sin(k*52)+84*sin(x/159+k*.07),5+k%7,k%3?Y:W)
  }
  c.globalAlpha=1
 }
 if(kind==='loop')drop(495-47*sin(u*.73),825+clamp((u-1.8)/.3)*595+12*sin(u*7),.85,water)
 if(kind==='pergunta'||kind==='comenta'||kind==='like'){
  const icon=kind==='like'?'thumbs_up':'speech_balloon'
  object(icon,t,u)
 }
 c.restore()
 layer('heading')
 let label=title
 if(kind==='mapa'&&u>2.45)label='ATAFONA'
 if(kind==='pausa'&&t>=dir.pausa_musical[1])label='O MAR GANHA'
 if(kind==='areia')label=dir.mar_leva?(t>=dir.mar_leva?'O MAR LEVA':title):t>=33.9?'E SE O RIO PARAR?':u>2?'O MAR LEVA':title
 if(kind==='grade'&&t>(dir.quarteiroes??start+1.7))label='QUARTEIRÕES SUMIRAM'
 if(!start){
  if(!layouts.has(title))layouts.set(title,C.ransom(title,{x:507,y:271,w:840,h:151},{max:133,maxLinhas:1,semente:9}))
  layouts.get(title).chips.forEach((q,j)=>C.chip(c,q,t,{s:1,lift:.08*sin(24*max(0,t-j*.06))*Math.exp(-8*max(0,t-j*.06))}))
  card(dir.faixa||'SUA TORNEIRA NO RIO AJUDA?',505,443,82,.012,Y,u+.3,920)
 }else if(kind==='numero'){
  dataHeading({kind:'numero',t:start,value:title.replace(/\d+/,n=>String(Math.round(+n*ease(u/.6))))},t)
 }else if(kind==='arquivo')archiveHeading({kind:'destaque',t:start,value:title},t)
 else if(kind==='pago')headline({kind:'carimbo',value:title,t:start},t)
 else card(label,505,344,100,-.019,Y,u+.08,904)
 layer('brand');brand()
 layer('captions');caption({...l,cta:false},t)
 layer('rail');rail(t)
 layer('end')
}
