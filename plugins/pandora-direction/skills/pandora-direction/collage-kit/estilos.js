// Native motion helpers are injected only for packs selected for this Short.
// All measurements are in the same vertical canvas as the channel HUD.
const motionCache=new Map()
function once(key,make){
 if(!motionCache.has(key))motionCache.set(key,make())
 return motionCache.get(key)
}
async function loadStyles(){
 if(D.sources.dados){
  const font=new FontFace('Dados','url("'+D.sources.dados.path+'")',{weight:'700'})
  document.fonts.add(await font.load())
 }
 if(D.sources.orbital){
  document.documentElement.style.setProperty('--texto','#fff7e0')
  let sky=document.createElement('div')
  sky.hidden=true;sky.id='espaco';document.body.appendChild(sky)
  motionCache.set('sky',O.ceu(11))
 }
}
function motionBackground(style,t){
 if(style==='orbital'){
  rect(0,0,1080,1920,'#08122be3')
  motionCache.get('sky').forEach((im,i)=>c.drawImage(im,-125+sin(t*.21)*36*(i+1),-220+i*30))
 }else if(style==='mapa'||style==='dados'){
  rect(0,0,1080,1920,'#04182587')
  for(let i=0;i<1920;i+=60){
   rect(i,0,1,1920,'#d1ebe824');rect(0,i,1080,1,'#d1ebe824')
  }
 }else if(style==='arquivo'){
  rect(0,0,1080,1920,'#27180475')
  for(let i=-60;i<1920;i+=76)rect(14,i+floor(t*12)%76,19,36,'#e5d9bb48',4)
 }
}
function archivePhoto(name,u){
 const backing=once('paper',()=>{
  const a=document.createElement('canvas');a.width=808;a.height=608
  const g=a.getContext('2d');g.translate(404,304)
  arquivo.papelBase(g,808,608,PX.aleatorio(26))
  return a
 })
 at(500,897,-.034+.008*sin(2*u),1,()=>{
  rect(-390,-282,810,610,'#120c09ad')
  c.drawImage(backing,-404,-304)
  pic(name,-381,-282,762,514,1.015+.016*u)
  for(let i=0;i<21;i++)rect(-371+i*36,255,20,19,'#57412c',3)
  tape(-210,-299,-.1);tape(220,-294,.14)
 })
}
function revealPath(path,length,p,color,width){
 c.save();c.setLineDash([length+2,length+2]);c.lineDashOffset=(length+2)*(1-clamp(p))
 line(path,'#120f0ec9',width+6);line(path,color,width);c.restore()
}
function ink(u){
 const strokes=once('vox',()=>{
  const svg=document.createElementNS(NS,'svg')
  VOX.circulo(svg,475,902,211,128)
  VOX.seta(svg,[805,637],[640,797])
  return Array.from(svg.children,p=>[p.getAttribute('d'),p.getTotalLength()])
 })
 strokes.forEach(([path,len],i)=>revealPath(path,len,ease((u-.14*i)/.8),i?W:Y,12))
}
function wind(u){
 for(let i=0;i<52;i++){
  const a=(i*73+u*(355+39*(i%5)))%704
  const y=980+sin(i*51)*127-92*sin(a*.0044)+24*sin(u*4+i)
  dot(148+a,y,3+i%4,i%2?'#9c631e':'#ffdb86')
 }
 at(215,952+14*sin(u*3),-.04,1,()=>{
  for(let i=0;i<3;i++){
   let y=95*i-95+sin(u*4+i)*14
   let path='M0 '+y+' H140 '+traco.laco(221,y,44,[1,0],1)+' H535'
   revealPath(path,900,ease((u-i*.08)/.92),i===1?Y:W,9)
   if(u>.5)dot(310+((u*234+i*47)%220),y,8,Y)
  }
 })
}
function orbital(t){
 const orbit={cx:496,cy:908,rx:411,ry:194,inc:-13}
 for(let i=0;i<2;i++){
  const p=O.ponto(orbit,t*1.9+i*PI)
  c.beginPath();c.ellipse(orbit.cx,orbit.cy,orbit.rx,orbit.ry,orbit.inc*PI/180,i*PI,(i+1)*PI)
  c.strokeStyle='#f8e6b798';c.lineWidth=3;c.stroke()
  dot(p.x,p.y,16+4*p.frente,i?W:Y)
 }
}
function instruments(u){
 const r=1+.08*(1-ease(u/.52))
 mapa.mira(500,904,418*r,316*r,{w:6,len:66,cor:Y})
 for(const x of [119,881])mapa.cruz(x,904,21)
}
function panel(style,name,u,t){
 if(style==='arquivo')archivePhoto(name,u)
 else if(style==='mapa'||style==='dados'){
  rect(105,612,790,584,B,10)
  pic(name,115,622,770,564,1.02+.038*ease(u/2))
  if(style==='mapa')instruments(u)
  else for(let i=0;i<11;i++)rect(132+i*72,1150,4,i%5?18:30,Y)
 }else if(style==='orbital'){
  c.save();c.beginPath();c.arc(496,908,277,0,2*PI);c.clip()
  pic(name,219,631,554,554,1.08+.05*sin(t));c.restore()
  orbital(t)
 }else return false
 return true
}
function archiveHeading(tag,t){
 if(tag.kind!=='destaque')return false
 const v=tag.value.toUpperCase(),date=v.match(/\b\d{4}(?:[–-]\d{4})?\b/)
 if(!date)return false
 const u=max(0,t-tag.t)
 at(503,354,-.022,1,()=>{
  arquivo.placa(-401,-146,802,298,1.25)
  text(v.replace(date[0],'').replace(':','').trim(),0,-81,62,W,730)
  text(date[0],0,50,135,Y,730)
  arquivo.linha([-337,133],[337,133],ease((u+.05)/.45),Y,6)
  arquivo.ponto([-337,133],8,Y)
 })
 return true
}
function dataHeading(tag,t){
 const v=tag.value.toUpperCase(),u=max(0,t-tag.t)
 if(tag.kind==='comparacao'){
  const pairs=v.split('•').map(s=>s.split(':').map(x=>x.trim()))
  if(pairs.length!==2||pairs.some(pair=>pair.length!==2))return false
  const parsed=pairs.map(([,x])=>x.match(/^[+~]?(\d+(?:\.\d{3})*(?:,\d+)?)\s*(.*)$/))
  if(parsed.some(p=>!p)||parsed[0][2]!==parsed[1][2])return false
  const values=parsed.map(p=>Number(p[1].replaceAll('.','').replace(',','.')))
  if(!max(...values))return false
  pairs.forEach(([name,value],i)=>{
   const y=260+145*i
   text(name,100,y,54,W,390,'A','left')
   text(value,905,y,52,Y,390,'Dados','right')
   rect(100,y+41,805,16,'#fff4',5)
   rect(100,y+41,805*values[i]/max(...values)*ease(u/.42),16,i?W:Y,5)
  })
  return true
 }
 if(!['numero','destaque'].includes(tag.kind))return false
 const number=v.match(/(?:[~+]?\d[\d.,%–-]*)/)
 if(!number)return false
 const prefix=v.slice(0,number.index).trim()
 const label=v.slice(number.index+number[0].length).trim().replace(/L\/S\b/g,'L/s')
 rect(99,199,806,316,'#08151def',14)
 text((prefix?prefix+' ':'')+number[0],503,label?313:352,140,Y,750,'Dados')
 if(label)text(label,502,444,68,W,735,'A')
 rect(99,502,806*ease((u+.04)/.4),12,Y)
 return true
}
