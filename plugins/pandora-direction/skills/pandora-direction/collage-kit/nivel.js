window.levelVox=ink
const drawLevel=(()=>{
// Cross-section and level share a baseline, so the towers rotate at their footings.
const drawVox=window.levelVox
const ink='#122c3b',sky='#a1dce2',mint='#c3f76a',clay='#70818b'
const pace=dir.obra?1.15:1, startLine=n=>D.lines[n-1].t*pace
function plumb(x,top,end,p,color=R){
 let y=top+(end-top)*p
 line('M'+x+' '+top+'V'+y,'#fff9df',13)
 line('M'+x+' '+top+'V'+y,color,7)
 at(x,y,0,1,()=>shape('M-16 0H16L0 35Z',color,W,4))
}
function block(x,y,r,s,color,floors=7){
 at(x,y,r,s,()=>{
  const h=floors*57+36
  rect(-142,-h-7,284,h+15,ink)
  rect(-135,-h,270,h,color)
  rect(85,-h,50,h,'#06263826')
  rect(-148,-h-13,296,22,ink)
  rect(-144,-h-10,288,12,W)
  for(let j=0;j<floors;j++){
   const b=-h+24+57*j
   for(let k=0;k<4;k++){
    rect(-113+k*60,b,40,35,ink)
    rect(-109+k*60,b+4,31,23,(k+j)%4?'#41748a':'#fff0a9')
   }
   rect(-139,b+37,278,6,ink)
  }
  rect(-148,-5,296,15,ink)
 })
}
function levelBar(t){
 const a=startLine(2),b=startLine(8),z=startLine(11)+2.9
 const x=473+320*clamp((t-a)/(b-a))*(1-ease((t-z+1.6)/1.6))
 rect(61,1546,819,82,ink,24);rect(72,1554,797,65,t<z?'#e4e75f':mint,19)
 for(let i=-9;i<=9;i++)rect(472+i*40,1554,3,i%3?10:18,ink)
 for(const i of [-1,1])rect(470+i*65,1555,6,63,ink)
 rect(x-48,1561,96,50,ink,25);rect(x-43,1566,86,40,'#faffdf',21)
 rect(x-30,1570,53,10,'#fff',5)
}
function price(u,paid){
 at(505,647,.14*sin(u*4)*Math.exp(-u*.36)-.05,1,()=>{
  line('M0 -135 Q-57 -32 0 116',W,12)
  at(0,105,0,paid?snap(u+.06):1,()=>{
   shape('M-365 97 L-165 0 H165 L365 97 V445 H-365Z',paid?mint:Y,ink,12)
   dot(0,48,26,ink);dot(0,48,14,W)
   text(paid?'ESTIMATIVA':'DESENTORTAR',0,148,62,ink,616)
   c.setLineDash([15,12]);line('M-317 207H317',ink,4);c.setLineDash([])
   text(paid?'R$ 7–22 mi':'R$ ???',0,318,130,paid||sin(10*u)>0?ink:'#af2923',636)
  })
 })
}
function soil(t,n){
 const twins=n>=6, show=n>=5, sink=ease((t-startLine(7)-.12)/2.15)
 const settle=20*ease((t-16.39)/2)
 const y=show?994+settle:742-96*ease((t-11.1)/1.25)
 const sand=show?87:139,base=show?1310:1376-124*ease((t-11.1)/1.2)
 rect(40,545,1000,850,sky)
 for(let i=0;i<11;i++)rect(40+94*i,y-80-i%4*35,72,230,'#73b4c1')
 rect(40,y,1000,sand,'#f4c878')
 rect(40,y+sand,1000,base-y-sand,clay)
 rect(40,base,1000,165,ink)
 for(let j=0;j<385;j++)dot(40+j*157%998,y+6+j*31%(sand-9),2+j%3,'#bb843f91')
 for(let j=0;j<10;j++){
  const row=y+sand+16+j*43
  if(row<base)line('M42 '+row+' q115 -20 245 0 t245 0 t245 0 t245 0','#516977',7)
 }
 if(!show){
  const bottom=min(base,y+60+720*ease((t-7.25)/4.6))
  line('M161 '+y+' V'+bottom,W,7)
  for(let j=0;j<=10;j++){
   const pos=j<2?y+j*sand/2:y+sand+(j-2)*(base-y-sand)/8
   if(pos<=bottom+1&&j>=2&&j%2===0)text(j*5+"",95,pos,34,W,60,"S")
   if(pos<=bottom+1)line('M'+(j%2?138:111)+' '+pos+' H164',W,6)
  }
  card('AREIA  ~10 m',566,y+67,69,-.01,W,t-7.2)
  card('ARGILA MOLE',566,(y+sand+base)/2,72,.012,B,t-9.32)
  card('CHÃO FIRME  ~50 m',548,1310,63,0,Y,t-11.09)
  text('0 m',160,y-44,46,ink,162)
  return
 }
 if(twins){
  if(sink)shape('M185 '+y+' Q518 '+(y+150*sink)+' 851 '+y+'Z',sky,sky,2)
  const f=ease((t-21.38)/1.35)
  for(let side of [-1,1]){
   let x=518+side*178
   c.fillStyle='#ed4e36a8';c.beginPath();c.ellipse(x,y,249*f,267*f,0,0,PI);c.fill()
   block(x,y+sink*48,-side*sink*.070,.96,side<0?'#ffdb8b':W)
   if(f>0)at(x,y-210,0,f,()=>line('M0 -110 V74 M-49 21 L0 74 L49 21',R,25))
  }
  if(f>0)circle(516,y+99,98,95,f,Y)
  text(sink?'ILUSTRAÇÃO • INCLINAÇÃO EXAGERADA':'PRESSÃO NO SOLO',537,1350,35,W,884,'S')
 }else{
  block(540,y,0,.95,W)
  rect(377,y,326,55*ease((t-13.4)/.7),ink)
  if(t<16.39)arrow(747,1089,2.46,1,Y)
  else line('M791 808 v190 l-37 -43 M791 998 l37 -43',R,17)
  card('ARGILA MOLE',539,1190,63,0,B,1)
 }
}
function levelHeading(n,t,u){
 let label=['','PRÉDIO TORTO','QUANTO CUSTA?','FRENTE PRO MAR','EMBAIXO DA ORLA','FUNDAÇÃO RASA','DOIS VIZINHOS','O MEIO AFUNDA MAIS','NÚNCIO MALZONI','NÃO É SÓ UM','E PRA DESENTORTAR?','JÁ FIZERAM','JÁ SABIA DISSO?','REPARA NO VIZINHO'][n]
 if(n===1&&t<2.21){
  if(!layouts.has(label))layouts.set(label,C.ransom(label,{x:505,y:270,w:835,h:145},{max:132,maxLinhas:1,semente:11}))
  for(const q of layouts.get(label).chips)C.chip(c,q,t,{s:1,lift:0})
  card('PRO LADO DO VIZINHO',507,435,86,-.013,Y,t+.28,908)
  return
 }
 if(n===1||n===11&&u>(dir.obra?2.55:2.01))return headline({kind:'carimbo',value:n===1?'NÃO É FOFOCA':'NO PRUMO',t:n===1?2.21:42.26},t)
 if(n===4&&t>11.1)label='ATÉ O CHÃO FIRME'
 if(n===5&&t>16.39)label='A ARGILA CEDE'
 if(n===6&&t>21.35)label='PESO + PESO'
 if(n===8){
  at(506,348,-.022,1,()=>{arquivo.placa(-405,-138,810,276,1.25)
   text(label,0,-65,68,W,728);text('2,2°',0,53,119,Y,665)})
  return
 }
 if(n===9&&u>1.2)return dataHeading({kind:'numero',value:Math.round(319*ease((u-1.2)/.68))+' PRÉDIOS',t:32.15},t)
 if(n===10&&t>=38.08)return dataHeading({kind:'comparacao',value:'A PARTIR DE: 7 MI • ATÉ: 22 MI',t:38.08},t)
 if(n===12)label=u<1.39?dir.pergunta:u<2.8?'COMENTA AQUI':'DEIXA O LIKE'
 if(dir.obra&&[2,3,5,6,12,13].includes(n))return headline({kind:'rotulo',value:label,t:t-u},t)
 card(label,509,351,98,-.028,Y,u+.12,897)
}
function drawLevel(clock){
 const t=clock*pace,{l,i}=state(clock),n=i+1,u=max(t-l.t*pace,0)
 let img=n===1&&t<2.21?'torres':n===2?'ph_santos_gonzaga':n===3?'ph_santos_ponta':n===9?'ph_santos_praia':n===11?(u<1.86?'ph_workers_found':'ph_hyd_jack'):null
 if(dir.obra){
  if(n===5&&u<2.06)img='obra74'
  if(n===8)img='obra89'
  if(n===11)img=u<1.45?'obra85':u<2.55?'obra86':'obra90'
  if(n===13)img='obra14'
 }
 if(img){
  const bg=once('bg-'+img,()=>{
   let a=document.createElement('canvas');a.width=90;a.height=160
   const ctx=a.getContext('2d');ctx.filter='blur(4px)';ctx.drawImage(I[img],-60,-18,210,203);return a
  })
  c.drawImage(bg,0,0,1080,1920);rect(0,0,1080,1920,'#0b223699')
 }else{
  rect(0,0,1080,1920,ink);c.globalAlpha=.19;pic('kraft',0,0,1080,1920);c.globalAlpha=1
  for(let j=0;j<42;j++)line('M0 '+(j*48)+' h1080 M'+(j*48)+' 0 v1920','#a5dae217',2)
 }
 layer('collage')
 rect(30,535,1020,866,W,4)
 c.save();c.beginPath();c.rect(40,545,1000,846);c.clip()
 rect(40,545,1000,846,sky)
 if(img==='torres'){
  // Fit the full facade vertically and retain the actual camera perspective.
  pic('kraft',40,545,1000,846,1.36,.5,.48)
  rect(40,545,1000,846,'#0921349e')
  const zoom=1+.056*t
  at(520,950,0,zoom,()=>c.drawImage(I.torres,-261,-432,536,953))
  for(let x of [352,757])plumb(x,627,1260,.43+.57*ease(t/.6))
  card('SANTOS • SP',244,626,51,-.041,Y,t+.33,357)
  rect(40,1325,1000,68,ink)
  text('Foto: Eric and Christian • CC BY 2.0',505,1355,37,W,864,'S')
 }else if(img){
  pic(img,40,545,1000,846,1.04+.03*u,n===9?.17:.43+.05*u,n===9?.72:.5)
 }else{
  for(let j=0;j<26;j++)line('M40 '+(545+j*40)+' h1000 M'+(40+j*40)+' 545 v846','#14557526',2)
 }
 if(n===1&&!img){
  block(343,1350,.07,.99,W);block(720,1350,-.07,.99,Y)
  object('speech_balloon',t,u)
  line('M427 743 L741 1061 M739 751 L412 1065',R,27)
 }
 if(n===2)price(u,false)
 if(n===3)at(507+38*sin(t*3),925,.57+.07*cos(t*4),1,()=>{
  line('M0 0 V270 H99 M0 200 H64',ink,74)
  line('M0 0 V270 H99 M0 200 H64',Y,54)
  dot(0,-53,112,ink);dot(0,-53,101,Y);dot(0,-53,46,ink)
 })
 if(img?.startsWith('obra')){
  rect(40,545,1000,846,'#091b27c9')
  if(n===8||img==='obra90'){
   at(524,947,-.018,1,()=>{
    rect(-278,-389,556,788,W)
    c.drawImage(I[img],-248,-373,496,744)
    tape(0,-375,.04)
   })
   plumb(760,605,1247,ease((u+.1)/.47),n===8?R:mint)
  }else{
   at(-56,-59,0,1.16,()=>archivePhoto(img,u))
   if(n===5)drawVox(u)
  }
  rect(40,1320,1000,74,ink)
  text(({obra74:'SAPATAS ESCAVADAS',obra89:'BLOCO A • ANTES',obra85:'MACACOS HIDRÁULICOS',obra86:'EQUIPE EM AÇÃO',obra90:'DEPOIS',obra14:'NÚNCIO MALZONI'})[img]+'  /  GEOTECNIA, 2006',525,1354,35,W,925,'S')
 }else if(n>=4&&n<=7)soil(t,n)
 if(n===8&&!dir.obra){
  const a=.0384*ease(u/1.85)
  block(526,1286,a,1.04,W,10)
  plumb(363,579,1260,1)
  at(526,1263,0,1,()=>{
   c.beginPath();c.arc(0,0,327,PI,2*PI);c.strokeStyle=ink;c.lineWidth=10;c.stroke()
   for(let j=-9;j<=9;j++)at(0,0,j*PI/18,1,()=>line('M0 -327V-294',ink,6))
   line('M0 0V-556',W,7);at(0,0,a,1,()=>line('M0 0V-556',R,10))
  })
  card('2,2°',786,842,79,.035,Y,u-.29,280)
  rect(40,1300,1000,100,ink);text('ILUSTRAÇÃO',512,1342,41,W,603,'S')
 }
 if(n===9){
  for(let j=0;j<12;j++)at(103+j*76,1030+j*15,0,ease((u-j*.19)/.29),()=>{
   shape('M0 0Q-66 -76 0 -85 Q66 -76 0 0',R,W,5);dot(0,-53,11,W)
  })
  card('ORLA DE SANTOS',502,715,66,-.02,W,u+.04)
 }
 if(n===10)price(t<38.08?u:t-38.08,t>=38.08)
 if(n===11&&!dir.obra&&u>1.86)plumb(769,611,1292,ease((u-1.86)/.36),'#058648')
 if(n===12){
  const j=u<1.39?0:u<2.8?1:2
  at(535,998,0,1,()=>{
   rect(-420,-314,840,630,ink,15)
   if(!j){block(-182,249,.056,.96,Y);block(182,249,-.056,.96,W)}
   else {for(let k=0;k<5;k++)block(-320+k*155,293,0,.51,k%2?W:Y,5+k%3)}
  })
  if(j)object(j===2?'thumbs_up':'speech_balloon',t,u)
  else card('?',529,888,164,.06,W,u+.25,220)
 }
 if(n===13&&!dir.obra){
  at(540,1058,0,1+.064*u,()=>{
   block(-417,658,.035,2.53,W,11);block(417,658,-.035,2.53,Y,11)
   arrow(41,-110,.9,1.46,R)
  })
 }
 c.restore()
 layer('heading');levelHeading(n,t,u)
 layer('brand');brand()
 layer('captions');caption({...l,cta:false},clock)
 layer('rail');if(n>1)levelBar(t)
 layer('end')
}

return drawLevel
})()
