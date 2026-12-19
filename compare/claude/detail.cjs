// Claude · Peter Robinson corner, construction-level detail pass.
// Input: street already holds oxford(1,-1) in world space, Y up, metres.
// Only plain Mesh + position/normal + material.color are used, matching extract.cjs.
// Every added mesh carries userData.claude = <part>, every retired mesh is
// hidden (visible=false) and tagged userData.claudeRetired = <part>.
module.exports=function(T,street){
const PI=Math.PI,rad=d=>d*PI/180
const C={jade:0x27594f,copper:0x49736b,brass:0xb69354,cream:0xebe0c4,glass:0x3a5054,chalk:0xe2e1da,ash:0xb6b6b0}
// Rotunda centre, building height and mansard of oxford(1,-1).
const CX=11.5,CZ=-7.5,H=13.5
const roofR=y=>3.55-(y-H)*(1.08/2.65)
const mats=new Map()
const mat=c=>{if(!mats.has(c))mats.set(c,new T.MeshStandardMaterial({color:c,roughness:1}));return mats.get(c)}
let part=''
function mesh(p,g,c,x=0,y=0,z=0){
 const m=new T.Mesh(g,mat(c));m.position.set(x,y,z);m.userData.claude=part;p.add(m);return m
}
const unit=new T.BoxGeometry()
function box(p,c,x,y,z,w,h,d){const m=mesh(p,unit,c,x,y,z);m.scale.set(w,h,d);return m}
const span=(p,c,x0,x1,y0,y1,z0,z1)=>box(p,c,(x0+x1)/2,(y0+y1)/2,(z0+z1)/2,x1-x0,y1-y0,z1-z0)
// Local frame on the rotunda: +z points radially outward at angle a (deg), +x is tangential.
function frame(a){
 const g=new T.Group();g.position.set(CX,0,CZ);g.rotation.y=Math.atan2(-Math.cos(rad(a)),Math.sin(rad(a)))
 street.add(g);return g
}
// Profile (u outward, v up) extruded along local x, centred.
const cache=new Map()
const once=(k,f)=>{if(!cache.has(k))cache.set(k,f());return cache.get(k)}
function prism(profile,len){
 return once('p'+JSON.stringify(profile)+len,()=>{
  const g=new T.ExtrudeGeometry(new T.Shape(profile.map(([u,v])=>new T.Vector2(u,v))),{depth:len,bevelEnabled:false,curveSegments:1})
  g.translate(0,0,-len/2);g.rotateY(-PI/2);return g
 })
}
// Face outline (x,y) extruded along local z, centred.
function slab(outline,depth){
 return once('s'+JSON.stringify(outline)+depth,()=>{
  const g=new T.ExtrudeGeometry(new T.Shape(outline.map(([x,y])=>new T.Vector2(x,y))),{depth,bevelEnabled:false,curveSegments:1})
  g.translate(0,0,-depth/2);return g
 })
}
// Arc moulding around the rotunda from angle a0 to a1, profile in (radius,y).
function ring(c,profile,a0,a1,seg){
 const g=once('r'+JSON.stringify(profile)+[a0,a1,seg],()=>new T.LatheGeometry(profile.map(([r,y])=>new T.Vector2(r,y)),seg,rad(a0-90),rad(a1-a0)))
 return mesh(street,g,c,CX,0,CZ)
}
// Full lathe about a local vertical axis (column mouldings).
function lathe(p,c,profile,x,z,seg){
 return mesh(p,once('l'+JSON.stringify(profile)+seg,()=>new T.LatheGeometry(profile.map(([r,y])=>new T.Vector2(r,y)),seg)),c,x,0,z)
}
// Rectangular bar from p0 to p1, thickness t along n, width w.
function beam(p,c,p0,p1,w,t,n){
 const z=p1.clone().sub(p0),len=z.length();z.normalize()
 const x=new T.Vector3().crossVectors(n,z).normalize(),y=new T.Vector3().crossVectors(z,x)
 const m=mesh(p,unit,c);m.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(x,y,z))
 m.position.copy(p0).add(p1).multiplyScalar(.5);m.scale.set(w,t,len);return m
}
function vine(p,c,pts,r,seg,radial=3){
 const curve=new T.CatmullRomCurve3(pts.map(q=>new T.Vector3(...q)))
 return mesh(p,new T.TubeGeometry(curve,seg,r,radial,false),c)
}
function petal(p,c,x,y,z,w,h,d,rz=0){
 const m=mesh(p,once('petal',()=>new T.SphereGeometry(1,6,4)),c,x,y,z);m.scale.set(w,h,d);m.rotation.z=rz;return m
}
const near=(a,b,e=.012)=>Math.abs(a-b)<e
const hex=o=>o.material.color.getHex()
function retire(test){
 let n=0
 for(const o of street.children)if(o.isMesh&&o.visible&&!o.userData.claude&&test(o)){o.visible=false;o.userData.claudeRetired=part;n++}
 return n
}
const mirror=pts=>pts.map(([x,y,z])=>[-x,y,z])
const bays=[15,45,75],piers=[0,30,60,90]

// ---------------------------------------------------------------- 1 side wall
// The street return (x 11.49-13.55, face z=-4.0) was one cream box with six
// glass boxes glued on its face. Rebuild it as a 0.22 m outer leaf with real
// openings, so the reveals, sills and sashes have depth to sit in.
part='side-wall'
const Z0=-4.0,ZB=-4.22,cols=[11.97,13.01],floors=[5.4,8.15,10.9],hw=.37,hh=.96
retire(o=>hex(o)===C.cream&&near(o.position.x,12.52)&&near(o.position.z,-5.75)&&near(o.scale.y,10.18))
retire(o=>hex(o)===C.glass&&near(o.position.z,-3.965,.004)&&cols.some(x=>near(o.position.x,x)))
span(street,C.cream,11.49,13.55,3.32,H,-7.5,ZB)
for(const [a,b] of [[11.49,cols[0]-hw],[cols[0]+hw,cols[1]-hw],[cols[1]+hw,13.55]])span(street,C.cream,a,b,3.32,H,ZB,Z0)
for(const X of cols){
 let y=3.32
 for(const Y of floors){span(street,C.cream,X-hw,X+hw,y,Y-hh,ZB,Z0);y=Y+hh}
 span(street,C.cream,X-hw,X+hw,y,H,ZB,Z0)
}
// String course at each floor line, carried across the return.
for(const y of [4.02,6.8,9.55])mesh(street,prism([[0,0],[.06,0],[.075,.02],[.075,.075],[0,.095]],2.05),C.cream,12.525,y,Z0)

// ---------------------------------------------------------------- 2 side windows
part='side-windows'
// Hood profile: bed moulding, corona with a hanging drip, cymatium and weathered top.
const hood=[[0,0],[.05,0],[.05,.025],[.15,.03],[.15,.012],[.172,.012],[.172,.075],[.142,.1],[0,.13]]
const sill=[[-.15,.035],[.12,.006],[.155,-.004],[.155,-.095],[.128,-.095],[.124,-.07],[-.15,-.07]]
const consoleS=[[0,-.26],[.035,-.26],[.045,-.2],[.05,-.1],[.08,0],[.115,.13],[.13,.22],[0,.22]]
for(const X of cols)floors.forEach((Y,f)=>{
 const x0=X-hw,x1=X+hw,y0=Y-hh,y1=Y+hh,g=street
 span(g,C.glass,x0,x1,y0,y1,-4.19,-4.17)
 // Box frame and two sashes on separate tracks: upper sash outside, lower inside.
 span(g,C.jade,x0,x0+.055,y0,y1,-4.17,-4.085)
 span(g,C.jade,x1-.055,x1,y0,y1,-4.17,-4.085)
 span(g,C.jade,x0+.055,x1-.055,y1-.06,y1,-4.17,-4.085)
 span(g,C.jade,x0+.055,x1-.055,Y-.005,Y+.045,-4.125,-4.08)
 span(g,C.jade,X-.016,X+.016,Y+.045,y1-.06,-4.12,-4.09)
 span(g,C.jade,x0+.055,x1-.055,Y-.055,Y-.005,-4.17,-4.125)
 span(g,C.jade,x0+.055,x1-.055,y0,y0+.095,-4.17,-4.125)
 span(g,C.jade,X-.016,X+.016,y0+.095,Y-.055,-4.165,-4.135)
 // Stone architrave with lugs at the head.
 span(g,C.cream,x0-.1,x0,y0,y1,Z0,Z0+.045)
 span(g,C.cream,x1,x1+.1,y0,y1,Z0,Z0+.045)
 span(g,C.cream,x0-.14,x1+.14,y1,y1+.1,Z0,Z0+.045)
 for(const [a,b] of [[x0-.14,x0-.1],[x1+.1,x1+.14]])span(g,C.cream,a,b,y1-.07,y1,Z0,Z0+.045)
 // Weathered sill running into the reveal, with drip nose and two corbels.
 mesh(g,prism(sill,2*hw+.3),C.cream,X,y0,Z0)
 for(const [a,b] of [[x0-.15,x0-.06],[x1+.06,x1+.15]])span(g,C.cream,a,b,y0-.19,y0-.07,Z0,Z0+.1)
 if(f<2){
  span(g,C.cream,x0-.14,x1+.14,y1+.1,y1+.24,Z0,Z0+.03)
  mesh(g,prism(hood,2*hw+.32),C.cream,X,y1+.24,Z0)
  if(!f)for(const sx of [-1,1])mesh(g,prism(consoleS,.06),C.cream,X+sx*(hw+.12),y1+.02,Z0+.045)
 }else{
  // Top floor: tapered keystone instead of a hood.
  mesh(g,slab([[-.06,-.05],[.06,-.05],[.085,.17],[-.085,.17]],.07),C.cream,X,y1,Z0+.035)
 }
})

// ---------------------------------------------------------------- 3 cornice
part='cornice'
// Continue the rotunda entablature across the return (it stopped at x=11.5).
const ent=[[C.ash,[[0,12.78],[.16,12.78],[.18,12.8],[.18,12.9],[0,12.9]]],
 [C.chalk,[[0,13.16],[.33,13.16],[.33,13.13],[.37,13.13],[.37,13.39],[0,13.39]]],
 [C.cream,[[0,13.4],[.45,13.4],[.45,13.37],[.49,13.37],[.49,13.47],[.44,13.53],[0,13.53]]],
 [C.jade,[[.43,13.53],[.43,13.62],[.46,13.62],[.49,13.585],[.49,13.53]]]]
for(const [c,pr] of ent)mesh(street,prism(pr,2.05),c,12.525,0,Z0)
// Drip lips under the corona and the top fascia of the rotunda, plus the gutter.
ring(C.chalk,[[3.87,13.16],[3.87,13.13],[3.83,13.13],[3.83,13.16]],0,90,16)
ring(C.cream,[[3.99,13.4],[3.99,13.37],[3.95,13.37],[3.95,13.4]],0,90,16)
ring(C.jade,[[3.93,13.53],[3.93,13.62],[3.96,13.62],[3.99,13.585],[3.99,13.53]],0,90,16)
// Modillions in the frieze, carrying the corona.
const modillion=[[0,12.9],[.07,12.9],[.1,12.96],[.18,13.03],[.32,13.09],[.32,13.16],[0,13.16]]
for(let a=3.75;a<90;a+=7.5)mesh(frame(a),prism(modillion,.1),C.cream,0,0,3.47)
for(const x of [11.8,12.25,12.75,13.2])mesh(street,prism(modillion,.1),C.cream,x,0,Z0-.01)

// ---------------------------------------------------------------- 4 roof
part='roof'
const slopeN=a=>{const al=Math.atan2(1.08,2.65);return new T.Vector3(-Math.cos(rad(a))*Math.cos(al),Math.sin(al),Math.sin(rad(a))*Math.cos(al))}
const onRoof=(a,y,lift=0)=>{const r=roofR(y);return new T.Vector3(CX-Math.cos(rad(a))*r,y,CZ+Math.sin(rad(a))*r).addScaledVector(slopeN(a),lift)}
// Dormer footprints (lateral half-width, y range) that seams must stop at.
const dormers=[];for(const b of bays)for(let k=0;k<2;k++)dormers.push({b,k,y0:13.66+1.16*k,y1:14.97+1.16*k})
// Standing seams down the fall line, broken around every dormer.
for(let a=1.5;a<90;a+=3){
 let run=null
 const flush=y=>{if(run!==null&&y-run>.26)beam(street,C.copper,onRoof(a,run,.012),onRoof(a,y,.012),.045,.04,slopeN(a));run=null}
 for(let y=13.6;y<=16.14;y+=.02){
  const blocked=dormers.some(d=>y>d.y0&&y<d.y1&&roofR(y)*Math.sin(rad(Math.abs(a-d.b)))<.6)
  if(blocked)flush(y);else if(run===null)run=y
 }
 flush(16.14)
}
// Curb roll at the mansard break and gilded cresting rail through the finials.
ring(C.copper,[[2.45,16.1],[2.5,16.12],[2.52,16.16],[2.49,16.2],[2.45,16.21]],0,90,24)
ring(C.brass,[[1.915,16.86],[1.95,16.86],[1.95,16.89],[1.915,16.89],[1.915,16.86]],0,90,16)
// Hip roll where the rotunda mansard meets the return roof.
const side=street.children.find(o=>o.isMesh&&!o.userData.claude&&hex(o)===C.copper&&near(o.rotation.x,1.21))
side.updateMatrix()
const sn=new T.Vector3(0,1,0).applyQuaternion(side.quaternion),ss=new T.Vector3(0,0,1).applyQuaternion(side.quaternion)
if(ss.y<0)ss.negate()
beam(street,C.copper,new T.Vector3(11.5,13.55,-3.93),new T.Vector3(11.5,16.17,-5.0),.075,.075,sn)
const face=side.position.clone().addScaledVector(sn,.075+.012)
for(const x of [11.82,12.16,12.5,12.84,13.18])
 beam(street,C.copper,face.clone().setX(x).addScaledVector(ss,-1.38),face.clone().setX(x).addScaledVector(ss,1.4),.045,.04,sn)
beam(street,C.copper,face.clone().setX(11.5).addScaledVector(ss,1.42),face.clone().setX(13.55).addScaledVector(ss,1.42),.09,.07,sn)

// ---------------------------------------------------------------- 5 dormers
part='dormers'
for(const {b,k} of dormers){
 const g=frame(b),d=3.39-.48*k,yc=14.18+1.16*k,df=d+.24,yb=yc-.485
 // Sash frame around the light, pilaster cheeks and sill.
 for(const sx of [-1,1]){
  span(g,C.jade,sx>0?.3:-.375,sx>0?.375:-.3,yc-.4,yc+.4,d+.25,d+.31)
  span(g,C.cream,sx>0?.375:-.465,sx>0?.465:-.375,yb,yc+.465,df,df+.04)
 }
 span(g,C.jade,-.3,.3,yc+.34,yc+.4,d+.25,d+.31)
 span(g,C.jade,-.3,.3,yc-.4,yc-.34,d+.25,d+.31)
 mesh(g,prism([[-.02,.02],[.1,0],[.11,-.05],[.085,-.05],[.08,-.035],[-.02,-.035]],.98),C.cream,0,yc-.4,df)
 // Lid: drip lip under the front edge, pediment (lower) or segmental head (upper).
 span(g,C.cream,-.515,.515,yc+.425,yc+.47,d+.385,d+.42)
 if(k)mesh(g,slab([[-.52,0],[.52,0],[0,.16]],.5),C.cream,0,yc+.575,d+.15)
 else{
  const arc=[];for(let i=0;i<=6;i++){const t=PI*i/6;arc.push([-.5*Math.cos(t),.075*Math.sin(t)])}
  mesh(g,slab(arc,.5),C.cream,0,yc+.575,d+.15)
 }
 // Lead apron dressed down the slope under the dormer, and soakers up both cheeks.
 const r=y=>roofR(y)-.04,lo=yb-.17,front=df+.03
 mesh(g,prism([[r(yb),yb],[front,yb],[front,yb-.035],[r(lo),lo]],.96),C.copper,0,0,0)
 const back=d-.24,yTop=H+(3.55-back)/(1.08/2.65),n=new T.Vector3(0,Math.sin(Math.atan2(1.08,2.65)),Math.cos(Math.atan2(1.08,2.65)))
 for(const sx of [-1,1]){
  const zAt=y=>Math.sqrt(roofR(y)**2-.22)+.01
  beam(g,C.copper,new T.Vector3(sx*.47,yb,zAt(yb)),new T.Vector3(sx*.47,yTop,zAt(yTop)),.05,.035,n)
 }
}

// ---------------------------------------------------------------- 6 columns
part='columns'
retire(o=>o.geometry.type==='SphereGeometry'&&near(o.scale.x,.113))
for(const a of piers){
 const g=frame(a),Z=3.55
 // Ionic-style capital: astragal, gilded volutes on stone discs, moulded abacus.
 lathe(g,C.cream,[[.13,12.39],[.168,12.4],[.18,12.43],[.168,12.46],[.13,12.47]],0,Z,10)
 span(g,C.cream,-.29,.29,12.69,12.77,Z-.29,Z+.29)
 span(g,C.cream,-.31,.31,12.77,12.81,Z-.31,Z+.31)
 for(const sx of [-1,1]){
  const cx=sx*.2,cy=12.585,pts=[[0,12.668,Z+.215],[sx*.12,12.668,Z+.215]]
  for(let i=0;i<=12;i++){const t=PI*2*1.5*i/12,rho=.083*(1-i/16);pts.push([cx+sx*rho*Math.sin(t),cy+rho*Math.cos(t),Z+.215])}
  vine(g,C.brass,pts,.02,14,3)
  mesh(g,once('disc',()=>new T.CircleGeometry(.088,10)),C.cream,cx,cy,Z+.2)
 }
 // Attic base on the balcony slab: square plinth and torus.
 span(g,C.cream,-.25,.25,4.21,4.33,Z-.25,Z+.25)
 lathe(g,C.cream,[[.15,4.33],[.205,4.335],[.218,4.37],[.205,4.41],[.16,4.43]],0,Z,10)
 // Ground-floor pier: stone plinth, banded rustication, cap and shop console.
 span(g,C.ash,-.23,.23,0,.32,Z-.23,Z+.23)
 for(let i=0;i<6;i++)span(g,C.cream,-.2,.2,.36+.375*i,.7+.375*i,Z-.2,Z+.2)
 span(g,C.chalk,-.23,.23,2.62,2.7,Z-.23,Z+.23)
 mesh(g,prism([[0,2.72],[.05,2.72],[.07,2.8],[.07,2.95],[.1,3.1],[.16,3.25],[.2,3.36],[.22,3.47],[0,3.47]],.2),C.cream,0,0,Z+.18)
}
// Balcony consoles under the slab, on every pier line and at each bay centre.
for(const a of [...piers,...bays])mesh(frame(a),prism([[0,3.58],[.06,3.58],[.1,3.66],[.14,3.76],[.24,3.86],[.34,3.92],[.36,4],[0,4]],.16),C.cream,0,0,3.47)

// ---------------------------------------------------------------- 7 balcony
part='balcony'
retire(o=>hex(o)===C.jade&&o.geometry.type==='BoxGeometry'&&(near(o.scale.x,.027)||near(o.scale.x,1.66)))
const R=3.81,band=(y,h)=>[[R-.02,y],[R+.02,y],[R+.02,y+h],[R-.02,y+h],[R-.02,y]]
for(const b of bays){
 const a0=b-11,a1=b+11
 ring(C.jade,band(4.24,.04),a0,a1,8)
 ring(C.jade,band(5.08,.03),a0,a1,8)
 ring(C.jade,[[R-.025,5.27],[R+.025,5.27],[R+.035,5.31],[R,5.345],[R-.035,5.31]],a0,a1,8)
 for(const a of [a0,a1])box(frame(a),C.jade,0,4.79,R,.05,1.1,.05)
 let n=0
 for(let a=a0+1.8;a<a1-1;a+=1.8)if(Math.abs(a-b)>3){
  const g=frame(a);box(g,C.jade,0,4.76,R,.026,1.0,.026)
  if(n++%2)box(g,C.brass,0,4.74,R,.05,.035,.05)
 }
 // Whiplash panel: two mirrored lashes and a gilded bud on a stem.
 const g=frame(b),lash=[[0,4.43,R],[.08,4.48,R],[.16,4.6,R],[.17,4.76,R],[.1,4.88,R],[.04,4.84,R],[.06,4.77,R],[.11,4.8,R]]
 const crown=[[0,5.07,R],[.07,5.05,R],[.15,4.98,R],[.17,4.92,R]]
 for(const pts of [lash,mirror(lash)])vine(g,C.brass,pts,.014,14)
 for(const pts of [crown,mirror(crown)])vine(g,C.jade,pts,.013,6)
 box(g,C.jade,0,4.75,R,.024,.64,.024)
 petal(g,C.brass,0,4.98,R,.035,.06,.03)
}

// ---------------------------------------------------------------- 8 bay sills
part='bay-windows'
const q=(H-4.75)/3
for(const b of bays){
 const g=frame(b)
 for(const k of [1,2]){
  const yb=4.17+q*(k+.49)-q*.395-.05
  mesh(g,prism([[0,.005],[.3,.005],[.3,-.07],[.27,-.07],[.27,-.035],[0,-.035]],1.52),C.cream,0,yb,3.5)
  for(const sx of [-1,1])span(g,C.cream,sx*.6-.05,sx*.6+.05,yb-.19,yb-.035,3.42,3.72)
 }
}

// ---------------------------------------------------------------- 9 shopfront
part='shopfront'
retire(o=>o.geometry.type==='TubeGeometry'||(o.geometry.type==='SphereGeometry'&&near(o.scale.y,.09)))
const arch=[[-.62,2.08],[-.645,2.48],[-.53,2.82],[-.24,2.96],[0,2.985],[.24,2.96],[.53,2.82],[.645,2.48],[.62,2.08]]
const whip=[[0,2.09],[.12,2.16],[.34,2.22],[.48,2.38],[.44,2.6],[.28,2.66],[.21,2.55],[.28,2.48],[.34,2.53]]
for(const b of bays){
 const g=frame(b),Z=3.6
 // Stall riser: fielded panel within a gilt bead.
 box(g,C.jade,0,.28,3.595,1.2,.24,.03)
 for(const y of [.14,.42])box(g,C.brass,0,y,3.6,1.3,.022,.03)
 for(const sx of [-1,1])box(g,C.brass,sx*.64,.28,3.6,.022,.3,.03)
 // Transom and head frames, then the Art Nouveau fanlight ironwork.
 box(g,C.jade,0,2.04,3.55,1.42,.07,.1)
 box(g,C.jade,0,3.02,3.55,1.42,.06,.1)
 vine(g,C.brass,arch.map(([x,y])=>[x,y,Z]),.016,14)
 for(const s of [1,-1])vine(g,C.brass,whip.map(([x,y])=>[s*x,y,Z]),.014,14)
 box(g,C.brass,0,2.37,Z,.022,.56,.022)
 petal(g,C.brass,0,2.73,Z,.045,.11,.025)
 for(const s of [1,-1]){
  petal(g,C.brass,s*.065,2.69,Z,.03,.09,.022,-s*.6)
 }
}
// Return shopfront: panelled glazed doors, rusticated pilasters, fascia.
for(const [c,pr] of [[C.jade,[[0,3.08],[.3,3.08],[.3,3.47],[0,3.47]]],[C.brass,[[0,3.47],[.37,3.47],[.37,3.58],[0,3.58]]]])mesh(street,prism(pr,2.05),c,12.525,0,Z0)
const doorArc=[[-.3,2.5],[-.3,2.8],[-.16,2.96],[0,2.99],[.16,2.96],[.3,2.8],[.3,2.5]]
for(const X of cols){
 const zf=-3.975
 span(street,C.jade,X-.33,X+.33,.2,.95,zf,zf+.025)
 span(street,C.glass,X-.3,X+.3,1.15,2.35,zf,zf+.012)
 for(const [a,b,c,d] of [[X-.34,X+.34,1.1,1.15],[X-.34,X+.34,2.35,2.4],[X-.34,X-.3,1.15,2.35],[X+.3,X+.34,1.15,2.35]])span(street,C.jade,a,b,c,d,zf,zf+.03)
 span(street,C.brass,X-.4,X+.4,.04,.17,zf,zf+.01)
 span(street,C.brass,X+.25,X+.28,1.0,1.12,zf,zf+.05)
 vine(street,C.brass,doorArc.map(([x,y])=>[X+x,y,zf+.02]),.016,12)
}
for(const [x0,x1] of [[12.41,12.57],[13.43,13.55]]){
 span(street,C.ash,x0-.02,x1,0,.32,Z0-.01,Z0+.11)
 for(let i=0;i<6;i++)span(street,C.cream,x0,x1,.36+.375*i,.7+.375*i,Z0-.01,Z0+.08)
 span(street,C.chalk,x0-.02,x1,2.62,2.7,Z0-.01,Z0+.11)
}
}
