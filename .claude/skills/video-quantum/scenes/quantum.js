// Quantum props. Load after props.js. Numbers always come from kit.D or a data file.
const f2=v=>(v<0?'−':'')+Math.abs(v).toFixed(2), pct=v=>(v*100).toFixed(v*100%1>.04&&v*100%1<.96?1:0)+'%';
// signed bars: vals around a zero line at y; half = pixels for the value 1
function bars(vals,x,y,w,half,o={}){const n=vals.length,s=w/n,bw=Math.min(o.bw||110,s*.66);g.strokeStyle='#4b5a74';g.lineWidth=3;g.beginPath();g.moveTo(x-10,y);g.lineTo(x+w+10,y);g.stroke();
  vals.forEach((v,i)=>{const cx=x+s*(i+.5),h=v*half,c=(o.col&&o.col(i,v))||C.acc;if(Math.abs(h)>1)rr(cx-bw/2,h>0?y-h:y,bw,Math.abs(h),6,c);
    txt((o.fmt||f2)(v),cx,o.under&&v>0&&v<o.under?y+38:h>=0?y-h-14:y-h+34,{a:'center',s:o.vs||28,w:700,c:o.vc||C.text});
    if(o.labels)txt(o.labels[i],cx,o.ly||y+44,{a:'center',s:o.ls||30,w:600,m:1,c:(o.lc&&o.lc(i))||C.muted})})}
function card(x,y,w,h,c=C.line,fill=C.panel){rr(x,y,w,h,20,fill,c,3)}
function cross(x,y,r,c=C.bad,p=1){g.strokeStyle=c;g.lineWidth=r*.22;g.lineCap='round';g.beginPath();g.moveTo(x-r*p,y-r*p);g.lineTo(x+r*p,y+r*p);g.moveTo(x+r*p,y-r*p);g.lineTo(x-r*p,y+r*p);g.stroke()}
// a chip with pins; fn draws on its face, centred on (0,0), about 200 x 200
function chip(x,y,s,c=C.acc,fn){At(x,y,s,()=>{g.fillStyle='#9fb0c8';for(let i=-3;i<=3;i++){for(const d of[-1,1]){g.fillRect(i*30-6,d*118-14,12,28);g.fillRect(d*118-14,i*30-6,28,12)}}rr(-112,-112,224,224,18,C.panel2,c,6);if(fn)fn()})}
// a qubit: a ball holding an arrow. angle 0 = up = zero, PI = down = one
function qubit(x,y,s,ang=0,c=C.vio,a=1){A(a,()=>At(x,y,s,()=>{g.beginPath();g.arc(0,0,70,0,7);g.fillStyle=hexa(c,.18);g.fill();g.strokeStyle=c;g.lineWidth=5;g.stroke();const X=Math.sin(ang)*56,Y=-Math.cos(ang)*56;arrow(-X*.4,-Y*.4,X,Y,1,c,'',7)}))}
// the fridge: gold plates that get smaller, with a qubit chip at the bottom. About 260 x 520.
function fridge(x,y,s,t=0,glow=0){At(x,y,s,()=>{rr(-150,-270,300,540,26,'#10192a','#8a99b0',4);const W=[230,200,168,136];g.strokeStyle='#d9a441';g.lineWidth=5;for(let i=0;i<4;i++){const yy=-220+i*105;if(i<3)for(const d of[-1,-.33,.33,1]){g.beginPath();g.moveTo(d*W[i+1]*.4,yy);g.lineTo(d*W[i+1]*.4,yy+105);g.stroke()}rr(-W[i]/2,yy-9,W[i],18,6,'#ffd27a')}
  g.beginPath();g.moveTo(0,95);g.lineTo(0,150);g.stroke();if(glow){g.beginPath();g.arc(0,185,62+6*Math.sin(t*4),0,7);g.fillStyle=hexa(C.vio,.28*glow);g.fill()}rr(-40,148,80,74,8,'#1d2a48',C.vio,5);for(let i=0;i<4;i++){g.beginPath();g.arc(-16+(i%2)*32,170+(i>>1)*30,8,0,7);g.fillStyle=hexa(C.vio,.6+.4*Math.sin(t*3+i));g.fill()}})}
