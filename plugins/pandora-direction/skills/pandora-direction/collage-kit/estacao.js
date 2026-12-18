// Seasonal Shorts: all motion follows the same clock as the cached word cues.
const drawSeason=(()=>{
 const navy='#102e41',aqua='#52d8e8',sand='#efd596',rain=dir.estacao==='chuva'
 const months='JAN FEV MAR ABR MAI JUN JUL AGO SET OUT NOV DEZ'.split(' ')
 function sun(x,y,s){
  at(x,y,0,s,()=>{for(let i=0;i<12;i++)at(0,0,i*PI/6,1,()=>line('M0 -61V-88',Y,10));dot(0,0,47,Y)})
 }
 function rail(t){
  const progress=clamp((t-D.lines[1].t)/(D.lines[rain?8:7].t-D.lines[1].t))
  rect(63,1549,815,80,navy,18)
  if(rain){
   months.forEach((v,i)=>{
    const x=104+66*i,active=i===Math.round(progress*11)
    rect(x-31,1560,62,55,i===11?R:active?Y:i<6&&t>=D.lines[4].t?aqua:'#34566a',7)
    text(v,x,1589,29,active||i<6&&t>=D.lines[4].t?B:W,55)
    if(active)rect(x-26,1553,52,6,W)
   })
  }else{
   line('M113 1587H828',W,6)
   for(let i=0;i<7;i++){
    let x=112+i*119
    dot(x,1587,6,Y);text((12+i)+'h',x,1610,24,W,62)
   }
   if(t>D.lines[3].t+1.75)rect(460,1554,408,68,'#02061688',9)
   sun(110+355*clamp((t-2.5)/10),1578,.35)
   if(progress===1)for(let j=0;j<19;j++)dot(845-16*j,1582+7*sin(j+t*5),11,aqua)
  }
 }
 function calendar(u,open){
  at(522,959,-.07+.05*sin(3*u),snap(u+.08),()=>{
   rect(-313,-266,626,549,navy,22);rect(-330,-282,630,540,W,21)
   rect(-330,-282,630,142,R,16);text('DEZEMBRO',-15,-204,84,W,570)
   for(let j=-2;j<3;j++)rect(-32+j*110,-310,27,63,B,9)
   text(open?'?':'DEZ',-15,55,open?261:148,navy,510)
  })
 }
 function dunes(p){
  rect(40,545,1000,846,'#a7e5ed')
  sun(815,724,.85)
  shape('M30 876 Q225 647 432 962 Q539 1115 690 956 Q879 760 1050 928 V1420 H30Z',sand,W,8)
  for(let k=0;k<182;k++)dot(42+k*187%1000,1084+282*(sin(k*42)+1)/2,4,'#c99d56')
  const y=1320-430*p
  c.beginPath();c.moveTo(40,1400)
  for(let x=40;x<1044;x+=6)c.lineTo(x,y+5*sin(x/49+p*16))
  c.lineTo(1040,1400);c.fillStyle='#1279afc7';c.fill()
  line('M48 '+y+'H1033',W,6)
  for(let x=320;x<820;x+=200)at(x,y+132,0,.69,()=>line('M0 90V-71L-31 -36M0 -71L31 -36',W,13))
  card(p<.65?'ÁGUA NO SUBSOLO':'LAGOA',515,695,64,.02,W,1)
 }
 function box(u,paid){
  at(521,943,.046*sin(u*4),paid?1-.27*ease(u/1.42):snap(u+.05),()=>{
   rect(-347,-222,694,451,sand,7)
   shape('M-345 -221L0 47 345 -221Z','#f9e7b6',navy,7)
   line('M-340 218L-83 -19M340 218L85 -19',navy,5)
   card('A SOLUÇÃO',0,-124,71,-.02,Y,1)
   dot(0,60,99,R);text(paid?'−70 m':'?',0,64,paid?55:137,W,174)
  })
 }
 function shadow(u){
  const edge=645+580*ease((u+.08)/2)
  shape('M40 545H1040V'+edge+'L40 '+(edge+162)+'Z','#05152485','#07142f55',3)
  at(687,905,-.12+.06*sin(5*u),1,()=>{
   dot(0,0,205,navy);dot(0,0,186,W)
   for(let j=0;j<12;j++)at(0,0,j*PI/6,1,()=>line('M0 -165 V-145',B,10))
   line('M0 -124V0H99',R,22);dot(0,0,21,B)
   text('15h',0,90,61,navy)
  })
 }
 function footage(img,u){
  const film=I[img+'_film']
  if(film){
   const j=floor(u*15)%64
   c.drawImage(film,j%8*600,floor(j/8)*510,600,510,40,545,1000,846)
  }else pic(img,40,545,1000,846,1.01+.044*u,.49+.038*sin(u),.49)
 }
 function sheet(t,img,u,fx){
  if(I[img])footage(img,u)
  else{
   rect(40,545,1000,846,'#93dce1')
   for(let j=0;j<27;j++)line('M40 '+(545+j*40)+'h1000M'+(40+j*40)+' 545v846','#24668a38',2)
  }
  if(fx==='rain'||fx==='storm'){
   for(let i=0;i<97;i++){
    const x=40+(i*179-t*83+10000)%1000,y=545+(i*149+t*775)%852
    line('M'+x+' '+y+' l-10 37','#0c749bc9',6)
   }
   at(520,945,.13*sin(4*t),ease((u+.11)/.36)*.6+.4,()=>{
    line('M0 -196V186 q0 121 82 61',navy,25)
    shape('M-282 10Q-232 -334 0 -267Q224 -305 282 10Q210 -36 144 10Q79 -36 0 10Q-78 -36 -144 10Q-207 -36 -282 10Z',Y,navy,11)
    shape('M-144 10Q-137 -164 0 -266Q139 -166 144 10Q72 -34 0 10Q-72 -34 -144 10Z',R,navy,7)
   })
  }
  if(fx==='calendar'||fx==='turn')calendar(u,fx==='calendar')
  if(fx==='rainbars')card('POR ANO',494,1175,77,-.05,Y,u+.13)
  if(fx==='archive'||fx==='old'){rect(40,545,1000,846,'#162839ae');archivePhoto(img,u);if(fx==='old')card('1970',706,1176,77,-.04,Y,u+.22)}
  if(fx==='year'){
   for(let i=0;i<12;i++){
    const x=i<6?317:738,y=667+i%6*118
    rect(x-188,y-48,376,98,i<6?navy:W,13)
    text(months[i],x-33,y,57,i<6?W:B)
    if(i>=6)sun(x+94,y,.45)
    else for(let j=-1;j<=1;j++)line('M'+(x+88+j*23)+' '+(y-26+8*sin(t*7+j))+' l-11 43',aqua,9)
   }
  }
  if(fx==='wind')wind(u)
  if(fx==='water'||fx==='rise')dunes(clamp((t-D.lines[5].t)/D.lines[5].duration))
  if(fx==='dry')card('DEZEMBRO',536,1222,64,.014,W,u+.18)
  if(fx==='remain')dunes(.89)
  if(fx==='split'||fx==='vote'&&rain){
   pic('ph_len_lagoa',40,545,1000,418,1.03+.02*u)
   pic('ph_len_dunas2',40,970,1000,421,1.07+.02*u)
   for(const [i,name] of ['JULHO','DEZEMBRO'].entries())at(512,757+i*415,0,1+.04*sin(t*6+i*3),()=>card(name,0,0,79,-.03,i?Y:W,1))
  }
  if(fx==='shadow'||fx==='shade')shadow(u)
  if(fx==='sunset')sun(495,697+250*u,.86)
  if(fx==='box')box(u,false)
  if(fx==='height'){
   const y=1263-590*ease(u/1.06)
   line('M248 1263 V'+y,Y,13)
   for(let j=0;j<11;j++)if(1263-59*j>=y)line('M245 '+(1263-59*j)+' h47',Y,8)
   card('IMAGEM ILUSTRATIVA',512,1196,48,.044,W,u+.1)
  }
  if(fx==='shop')at(531,899,.08*sin(u*6),1,()=>{
   line('M-206 0L0 -236L206 0',B,11)
   rect(-332,-51,664,258,B,20);text('FECHOU!',0,78,129,Y,595)
  })
  if(fx==='works')card('IMAGEM ILUSTRATIVA',534,1268,42,-.02,W,.8)
  if(fx==='sun'){
   sun(658,732,1.3)
   rect(40,1070,1000,328,sand)
   rect(40,1202+112*ease(u/1.8),1000,235,aqua)
   for(let i=0;i<5;i++){
    const x=74+i*102
    rect(x,754-i*19,94,344+i*19,navy)
    for(let j=0;j<6;j++)rect(x+10,778+j*49,70,23,W)
   }
  }
  if(fx==='width'){
   rect(134,1110,746,148,navy,12);text('LARGURA MÉDIA',505,1156,56,W)
   line('M214 1220H'+(214+550*ease(u/1.26)),Y,13)
  }
  if(fx==='cost'){
   at(520,965,-.056,1,()=>{
    torn(-349,-301,698,602,W)
    text('OBRA • R$ MILHÕES',0,-200,63,B,626)
    line('M-293 -130H293',B,5)
    text('ORÇAMENTO',0,-63,58,B)
    text('66',0,32,96,B)
    if(u>1.33)card('PASSOU DE 88',0,179,86,.04,Y,u-1.33)
   })
  }
  if(fx==='stamp'&&!rain){
   dot(522,963,241,Y);for(let x of [447,597])dot(x,1012,23,B)
   line('M416 892Q528 773 635 892',B,18)
  }
  if(fx==='shrink'){
   rect(40,545,1000,846,sand)
   const y=1320-255*ease(u/2)
   for(let j=0;j<56;j++){
    let h=y+17*sin(t*4+.35*j)
    rect(40+j*18,h,20,355,'#147d99');dot(49+j*18,h,14,W)
   }
   box(u,true)
   card('BARRA SUL • UM TRECHO',529,661,57,-.017,W,u+.1)
   if(u>1.95)card('EM MENOS DE 2 ANOS',513,1267,57,.01,Y,u-1.95)
  }
  if(fx==='money')card('CUSTO DA OBRA',518,1193,64,-.01,W,1)
  if(fx==='return'){card('RECUO LOCAL • 2023',517,1235,65,.023,Y,u+.12)}
  if(fx==='vote'&&!rain){
   shape('M512 972L380 1278H644Z',navy,W,7)
   at(516,937,.12*sin(t*5),1,()=>{
    line('M-390 0H390',B,18)
    card('R$ 88 MI+',-202,-101,68,0,W,1,365)
    card('MAIS SOL?',202,-101,68,0,Y,1,365)
   })
  }
  if(fx==='comment'||fx==='like'){
   rect(40,545,1000,846,navy)
   for(let j=0;j<11;j++)line('M40 '+(1079+j*30)+' q125 -47 250 0 t250 0 t250 0 t250 0',j%2?aqua:'#277694',9)
   at(-101,-55,0,1,()=>object(fx==='comment'?'speech_balloon':'thumbs_up',t,u))
  }
 }
 return function(t){
  const {l}=state(t),[start,img,label,fx]=dir.planos.findLast(s=>s[0]<=t),u=t-start
  const name=I[img]?img:'kraft'
  const back=once('back'+name,()=>{
   const a=document.createElement('canvas');a.width=90;a.height=160
   let g=a.getContext('2d');g.filter='blur(5px)';g.drawImage(I[name],-60,-12,220,190);return a
  })
  c.drawImage(back,0,0,1080,1920);rect(0,0,1080,1920,'#071f32a8')
  layer('collage');rect(30,535,1020,866,W,4)
  c.save();c.beginPath();c.rect(40,545,1000,846);c.clip();sheet(t,img,u,fx);if(!start)card(rain?'LENÇÓIS MARANHENSES':'ANTES DO ALARGAMENTO',519,1293,49,-.021,W,u+.21,817);c.restore()
  layer('heading')
  if(!start){
   const top=rain?'DESERTO':'SEM SOL'
   if(!layouts.has(top))layouts.set(top,C.ransom(top,{x:510,y:271,w:826,h:157},{max:148,maxLinhas:1,semente:14}))
   for(let q of layouts.get(top).chips)C.chip(c,q,t,{s:1,lift:0})
   card(rain?'CHOVE MAIS QUE LONDRES?':'ÀS 15H EM BALNEÁRIO?',509,437,77,-.018,Y,t+.3,900)
  }else if(label.includes(' • ')&&label.includes(':')){
   rect(61,185,911,324,navy,16)
   dataHeading({kind:'comparacao',value:rain?label:label.replace(/ m\b/g,' metros'),t:start},t)
  }else if(fx==='height')dataHeading({kind:'numero',value:'QUASE 300 METROS',t:start},t)
  else if(fx==='stamp'||fx==='dry')headline({kind:'carimbo',value:label,t:start},t)
  else if(['calendar','box','post','vote','old','rise','turn'].includes(fx))headline({kind:'rotulo',value:label,t:start},t)
  else card(label,504,342,95,-.025,Y,u+.1,905)
  layer('brand');brand()
  layer('captions');caption({...l,cta:false},t)
  layer('rail');if(t>=D.lines[1].t)rail(t)
  layer('end')
 }
})()
