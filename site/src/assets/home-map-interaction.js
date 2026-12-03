const MAP_RATIO=2048/1281;
const MAX_SCALE=5;
const clamp=(x,lo,hi)=>Math.max(lo,Math.min(x,hi));

export function bindHomeMap(root){
  if(!root)return ()=>{};
  const lifetime=new AbortController(),{signal}=lifetime;
  const view=root.querySelector('[data-map-view]');
  const image=view.querySelector('img');
  const scaleText=root.querySelector('[data-map-scale]');
  const out=root.querySelector('[data-map="out"]');
  const zoomIn=root.querySelector('[data-map="in"]');
  let scale=1,x=0,y=0;
  const pointers=new Map();

  function box(){
    const {width,height}=view.getBoundingClientRect();
    const imageWidth=Math.min(width,height*MAP_RATIO);
    return {width,height,imageWidth,imageHeight:imageWidth/MAP_RATIO};
  }
  function draw(){
    const b=box();
    const maxX=Math.max(0,(b.imageWidth*scale-b.width)/2);
    const maxY=Math.max(0,(b.imageHeight*scale-b.height)/2);
    x=clamp(x,-maxX,maxX);y=clamp(y,-maxY,maxY);
    image.style.transform=`translate(${x}px,${y}px) scale(${scale})`;
    scaleText.textContent=Math.round(scale*100)+'%';
    view.dataset.zoomed=String(scale>1);
    out.disabled=scale<=1;
    zoomIn.disabled=scale>=MAX_SCALE;
  }
  function zoom(next,anchorX=0,anchorY=0){
    const previous=scale;
    scale=clamp(next,1,MAX_SCALE);
    x=anchorX-(anchorX-x)*scale/previous;
    y=anchorY-(anchorY-y)*scale/previous;
    draw();
  }
  function reset(){x=0;y=0;scale=1;draw();}
  const local=(clientX,clientY)=>{
    const b=view.getBoundingClientRect();
    return [clientX-b.left-b.width/2,clientY-b.top-b.height/2];
  };
  const midpoint=(a,b)=>[(a.x+b.x)/2,(a.y+b.y)/2];
  const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);

  root.addEventListener('click',event=>{
    const target=event.target.closest('[data-map]');
    if(!target)return;
    if(target.dataset.map==='reset')reset();
    if(target.dataset.map==='in')zoom(scale*1.35);
    if(target.dataset.map==='out')zoom(scale/1.35);
  },{signal});
  view.addEventListener('wheel',event=>{
    // Keep normal page scroll until the map has been deliberately focused.
    if(document.activeElement!==view && !event.ctrlKey)return;
    event.preventDefault();
    const [ax,ay]=local(event.clientX,event.clientY);
    const delta=event.deltaY*(event.deltaMode===1?16:event.deltaMode===2?250:1);
    zoom(scale*Math.exp(-clamp(delta,-350,350)*.002),ax,ay);
  },{passive:false,signal});
  view.addEventListener('keydown',event=>{
    const {key}=event;
    if(key==='+'||key==='=')zoom(scale*1.35);
    else if(key==='-')zoom(scale/1.35);
    else if(key==='0'||key==='Home')reset();
    else if(scale>1&&['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(key)){
      if(key==='ArrowLeft')x+=45;if(key==='ArrowRight')x-=45;
      if(key==='ArrowUp')y+=45;if(key==='ArrowDown')y-=45;
      draw();
    }else return;
    event.preventDefault();
  },{signal});
  view.addEventListener('pointerdown',event=>{
    if(event.button!==0||pointers.size>=2)return;
    if(event.pointerType==='touch'&&scale===1)return;
    view.focus({preventScroll:true});
    pointers.set(event.pointerId,{x:event.clientX,y:event.clientY});
    view.setPointerCapture(event.pointerId);
    if(scale>1)view.dataset.dragging='true';
  },{signal});
  view.addEventListener('pointermove',event=>{
    if(!pointers.has(event.pointerId))return;
    const old=pointers.get(event.pointerId);
    const next={x:event.clientX,y:event.clientY};
    const other=[...pointers].find(([id])=>id!==event.pointerId)?.[1];
    pointers.set(event.pointerId,next);
    if(other){
      const [oldX,oldY]=midpoint(old,other);
      const [newX,newY]=midpoint(next,other);
      const previousDistance=distance(old,other);
      if(previousDistance>5&&distance(next,other)>5){
        zoom(scale*distance(next,other)/previousDistance,...local(oldX,oldY));
        x+=newX-oldX;y+=newY-oldY;draw();
      }
    }else if(scale>1){x+=next.x-old.x;y+=next.y-old.y;draw();}
  },{signal});
  const stop=event=>{
    pointers.delete(event.pointerId);
    if(!pointers.size)delete view.dataset.dragging;
  };
  for(const type of ['pointerup','pointercancel','lostpointercapture'])view.addEventListener(type,stop,{signal});
  const resize=new ResizeObserver(draw);
  resize.observe(view);draw();
  return ()=>{resize.disconnect();lifetime.abort();};
}
