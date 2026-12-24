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
const ease=p=>p*p*(3-2*p), DEG=Math.PI/180;
// the side notes of a scene: D.notes = [{at,text,c}], c names a colour of C
function notes(t,x=1290,y=330,dy=82,s=36){(kit.D.notes||[]).forEach((n,i)=>A(P(t,kit.num(n.at,0),kit.num(n.at,0)+.5),()=>{rr(x-28,y+i*dy-33,8,42,4,C[n.c]||C.muted);txt(n.text,x,y+i*dy,{s,w:600,c:C[n.c]||C.text})}))}
// a phase dial: a circle, and an arrow of the given length at the given angle (degrees, anticlockwise)
function dial(x,y,R,len,deg,c=C.acc,o={}){g.beginPath();g.arc(x,y,R,0,7);if(!o.bare){g.fillStyle='#0f1726';g.fill()}g.strokeStyle='#33425f';g.lineWidth=3;g.stroke();if(!o.bare){g.beginPath();g.moveTo(x-R,y);g.lineTo(x+R,y);g.moveTo(x,y-R);g.lineTo(x,y+R);g.strokeStyle='#22304a';g.stroke()}
  if(len>.02)arrow(x,y,x+Math.cos(deg*DEG)*R*len,y-Math.sin(deg*DEG)*R*len,1,c,'',o.lw||9)}
// an arc between two angles, measured like dial()
function arc(x,y,r,a,b,c,lw=6){g.beginPath();g.arc(x,y,r,-a*DEG,-b*DEG,b>a);g.strokeStyle=c;g.lineWidth=lw;g.stroke()}
function dash(x1,y1,x2,y2,c,lw=4){g.save();g.setLineDash([14,12]);g.beginPath();g.moveTo(x1,y1);g.lineTo(x2,y2);g.strokeStyle=c;g.lineWidth=lw;g.stroke();g.restore()}
// turn a 3D vector about an axis by some degrees
function turn(v,ax,deg){const n=Math.hypot(...ax),[a,b,c]=ax.map(q=>q/n),[x,y,z]=v,s=Math.sin(deg*DEG),k=Math.cos(deg*DEG),d=(a*x+b*y+c*z)*(1-k);return[x*k+(b*z-c*y)*s+a*d,y*k+(c*x-a*z)*s+b*d,z*k+(a*y-b*x)*s+c*d]}
// the Bloch sphere: returns the function that places a 3D point on the canvas
function globe(cx,cy,R,o={}){const az=(o.az||32)*DEG,el=(o.el||18)*DEG,p=v=>[cx+R*(-Math.sin(az)*v[0]+Math.cos(az)*v[1]),cy-R*(-Math.cos(az)*Math.sin(el)*v[0]-Math.sin(az)*Math.sin(el)*v[1]+Math.cos(el)*v[2]),Math.cos(az)*Math.cos(el)*v[0]+Math.sin(az)*Math.cos(el)*v[1]+Math.sin(el)*v[2]];
  const G=g.createRadialGradient(cx-R*.35,cy-R*.4,R*.1,cx,cy,R);G.addColorStop(0,'#1d2c49');G.addColorStop(1,'#0f1726');g.beginPath();g.arc(cx,cy,R,0,7);g.fillStyle=G;g.fill();g.strokeStyle='#3b4d70';g.lineWidth=4;g.stroke();
  const e=o.equator||0;path(p,Array.from({length:73},(_,i)=>[Math.cos(i*5*DEG),Math.sin(i*5*DEG),0]),e?C.warn:'#4b5a74',3+3*e);
  for(const v of[[1,0,0],[0,1,0],[0,0,1]]){const a=p(v.map(q=>-q)),b=p(v);g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.strokeStyle='#2b3956';g.lineWidth=2.5;g.stroke()}
  const s=o.s||34;if(o.poles!==0){txt('0',cx,cy-R-s*.72,{a:'center',b:'middle',s,w:800,c:C.acc});txt('1',cx,cy+R+s*.8,{a:'center',b:'middle',s,w:800,c:C.vio})}return p}
// a line through 3D points; the parts behind the sphere are faint
function path(p,pts,c,lw=5){for(let i=1;i<pts.length;i++){const a=p(pts[i-1]),b=p(pts[i]);g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.lineCap='round';g.strokeStyle=a[2]+b[2]<-.02?hexa(c.slice(0,7),.3):c;g.lineWidth=lw;g.stroke()}}
function ball(p,v,c=C.ok,r=13){const a=p([0,0,0]),b=p(v);g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.strokeStyle=c;g.lineWidth=r*.65;g.lineCap='round';g.stroke();g.beginPath();g.arc(b[0],b[1],r,0,7);g.fillStyle=c;g.fill();g.strokeStyle='#fff';g.lineWidth=2.5;g.stroke()}
// a chart: pts = [[x,y]...] in data units, inside the box; returns the function that places a point
function chart(x,y,w,h,[x0,x1],[y0,y1],o={}){const q=(a,b)=>[x+(a-x0)/(x1-x0)*w,y+h-(b-y0)/(y1-y0)*h];g.strokeStyle='#22304a';g.lineWidth=2;for(const v of o.yt||[]){const[,b]=q(x0,v);g.beginPath();g.moveTo(x,b);g.lineTo(x+w,b);g.stroke();txt((o.yf||pct)(v),x-16,b,{a:'right',b:'middle',s:27,c:C.muted})}
  g.strokeStyle='#4b5a74';g.lineWidth=3;g.beginPath();g.moveTo(x,y+h);g.lineTo(x+w,y+h);g.stroke();for(const v of o.xt||[])txt((o.xf||String)(v),q(v,y0)[0],y+h+38,{a:'center',s:27,c:C.muted});if(o.xl)txt(o.xl,x+w/2,y+h+80,{a:'center',s:28,w:600,c:C.muted});if(o.yl)txt(o.yl,x,y-24,{s:28,w:600,c:C.muted});return q}
function line(q,pts,c,lw=6,n=pts.length){g.beginPath();pts.slice(0,Math.max(2,n)).forEach(([a,b],i)=>{const[x,y]=q(a,b);i?g.lineTo(x,y):g.moveTo(x,y)});g.strokeStyle=c;g.lineWidth=lw;g.lineJoin='round';g.stroke()}
function dot(x,y,c,r=11){g.beginPath();g.arc(x,y,r,0,7);g.fillStyle=c;g.fill();g.strokeStyle='#fff';g.lineWidth=2.5;g.stroke()}
// a 2 x 2 table; vals = [[a,b],[c,d]] of strings; hot(r,c) gives a cell's colour or nothing
function mat(x,y,s,vals,hot=()=>0){for(let r=0;r<2;r++)for(let c=0;c<2;c++){const k=hot(r,c);rr(x+c*(s+8),y+r*(s+8),s,s,12,k?hexa(k,.2):C.panel,k||C.line,k?5:3);txt(vals[r][c],x+c*(s+8)+s/2,y+r*(s+8)+s/2+2,{a:'center',b:'middle',s:s*.3,w:700})}}
