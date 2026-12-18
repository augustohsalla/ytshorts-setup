const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url')
const [out,motor]=process.argv.slice(2)
const puppeteer=require(path.join(motor,'node_modules','puppeteer-core'))
async function test(){
 const job=JSON.parse(fs.readFileSync(path.join(out,'job.json')))
 const browser=await puppeteer.launch({executablePath:job.chrome,headless:true,args:['--allow-file-access-from-files','--disable-background-networking']})
 try{
  const page=await browser.newPage()
  page.on('pageerror',console.error)
  await page.setViewport({width:1080,height:1920})
  await page.goto(pathToFileURL(job.cenas[0].html).href)
  await page.waitForFunction(()=>window.__ready||window.fault,{timeout:12000})
  const report=await page.evaluate(()=>{
   if(window.fault)throw Error(fault)
   let seen=new Set(), collisions=[], blackFooter=0
   // Draw every frame by layer at 1/8 scale and compare the painted extents.
   const width=135,height=240
   c.save();c.scale(.125,.125)
   let previous,boxes,frame
   window.inspectLayer=name=>{
    if(previous){
     const data=c.getImageData(0,0,width,height).data
     let x=width,y=height,r=-1,b=-1
     for(let i=3;i<data.length;i+=4)if(data[i]>96){
      let px=(i>>2)%width,py=Math.floor((i>>2)/width)
      x=Math.min(x,px);r=Math.max(r,px);y=Math.min(y,py);b=Math.max(b,py)
     }
     if(r>=0){
      if(x<3||r>131||y<5||b>203)throw Error('Unsafe '+[frame,previous,x,y,r,b])
      for(const [other,X,Y,R,B] of boxes)
       if(x<R&&X<r&&y<B&&Y<b)collisions.push([frame,previous,other])
      boxes.push([previous,x,y,r,b])
     }
    }
    c.save();c.resetTransform();c.clearRect(0,0,width,height);c.restore();previous=name
   }
   for(let f=0;f<D.frames;f++){
    frame=f;boxes=[];previous=null
    let t=f/D.fps, {l,hero,tag,art,u}=state(t)
    if(f===0&&(!art||tag?.value!==dir.gancho))throw Error('Empty opening')
    if(hero?.kind==='proof'&&art)throw Error('Illustration over proof')
    try{draw(t)}catch(error){throw Error('Frame '+f+' / '+l.style+': '+error.stack)}
    if(!boxes.some(b=>b[0]==='captions'))throw Error('Caption absent at '+t)
    seen.add([l.t,hero?.value,art?.value,tag?.value].join('/'))
   }
   delete window.inspectLayer
   if(dir.trilho_nivel||dir.estacao){
    for(let f=0;f<D.frames;f++){
     draw(f/D.fps)
     const px=c.getImageData(0,175,width,height-175).data
     let black=0
     for(let i=0;i<px.length;i+=4)if(Math.max(px[i],px[i+1],px[i+2])<14)black++
     blackFooter=Math.max(blackFooter,4*black/px.length)
     if(blackFooter>.05)throw Error('Black footer at frame '+f)
    }
   }
   c.restore()
   if(collisions.length)throw Error(JSON.stringify([collisions.length,collisions.slice(0,3),collisions.at(-1)]))
   draw(0);let first=c.getImageData(350,760,470,425).data
   draw(1/D.fps);let next=c.getImageData(350,760,470,425).data
   let changed=first.reduce((n,x,i)=>n+(Math.abs(x-next[i])>40),0)
   if(changed<800)throw Error('No motion')
   return {states:seen.size,collisions,changed,blackFooter:dir.trilho_nivel||dir.estacao?blackFooter:undefined,check:'painted layer bounds at 1/8 scale',whoosh_s:0}
  })
  fs.writeFileSync(path.join(out,'qa.json'),JSON.stringify(report,null,2))
  // Sample each treatment without encoding a video or invoking a vision model.
  const sheet=await page.evaluate(()=>{
   const samples=D.lines.map(l=>{
    const cue=l.events.find(e=>['numero','destaque','comparacao','proof','map','strata'].includes(e.kind))
    return Math.min(l.t+l.duration-.04,cue?cue.t+.42:l.t+l.duration*.48)
   })
   samples.unshift(0)
   samples.push(...D.lines.flatMap(l=>l.events.filter(e=>['carimbo','lista'].includes(e.kind)).map(e=>e.t+.18)))
   const times=samples.sort((a,b)=>a-b).filter((t,i,a)=>!i||t-a[i-1]>.22)
   if(times.length>20)times.splice(0,times.length,...Array.from({length:20},(_,i)=>times[Math.round(i*(times.length-1)/19)]))
   const canvas=document.createElement('canvas'),g=canvas.getContext('2d')
   canvas.width=864;canvas.height=384*Math.ceil(times.length/4)
   times.forEach((t,i)=>{
    draw(t)
    let x=i%4*216,y=Math.floor(i/4)*384
    g.drawImage(c.canvas,x,y,216,384)
    g.fillStyle='#101011';g.fillRect(x,y+356,216,28)
    g.fillStyle='#ffdc16';g.font='bold 14px sans-serif'
    g.fillText(t.toFixed(2)+' s   '+state(t).l.style,x+10,y+375)
   })
   return canvas.toDataURL('image/jpeg',.94).split(',')[1]
  })
  fs.writeFileSync(path.join(out,'estilos.jpg'),Buffer.from(sheet,'base64'))
  const contact=await page.evaluate(()=>{
    const cv=document.createElement('canvas'),g=cv.getContext('2d')
    cv.width=1080;cv.height=1920
    const end=(D.frames-1)/D.fps,cta=D.lines.find(l=>l.cta)
    const last=D.lines.at(-1),close=D.lines.at(-2)
    const markers=D.lines.flatMap(l=>l.events.filter(e=>e.kind==='proof'||e.kind==='destaque'||
      (e.kind==='art'&&l.events.some(ev=>ev.kind==='proof')))
      .map(e=>Math.min(l.t+l.duration-.03,e.t+.4))).slice(0,5)
    const tail=cta===last?[close.t+close.duration*.75,cta.t+.3,cta.t+cta.duration*.61,end]:[end]
    const stop=cta===last?close.t:end
    const times=[0,...markers,...tail]
    while(times.length<16){
      const points=[...times.filter(t=>t<stop),stop].sort((a,b)=>a-b)
      let left=0,right=0
      for(let i=1;i<points.length;i++)if(points[i]-points[i-1]>right-left){
        left=points[i-1];right=points[i]
      }
      times.push((left+right)/2)
    }
    times.sort((a,b)=>a-b).forEach((time,i)=>{
      const t=Math.min(end,Math.round(time*D.fps)/D.fps)
      draw(t)
      const x=i%4*270,y=Math.floor(i/4)*480
      g.drawImage(c.canvas,x,y,270,480)
      g.fillStyle='#101011dd';g.fillRect(x+8,y+445,88,26)
      g.fillStyle='white';g.font='bold 16px sans-serif';g.fillText(t.toFixed(2)+' s',x+15,y+464)
    })
    return cv.toDataURL('image/jpeg',.95).split(',')[1]
  })
  fs.writeFileSync(path.join(out,'previa-16.jpg'),Buffer.from(contact,'base64'))
  for(let [name,t] of [['inicio',0],['prova',await page.evaluate(()=>D.lines.flatMap(l=>l.events).find(e=>e.kind==='proof')?.t)]]){
   if(t===undefined)continue
   await page.evaluate(t=>draw(t),t)
   await page.screenshot({path:path.join(out,name+'.jpg'),quality:88})
  }
 }finally{await browser.close()}
}
test().catch(e=>{console.error(e);process.exitCode=1})
