/* The cooking motions. Each one works for any dish: cafe/steps.py says which motions a dish needs, in the order of its recipe, and what goes in.
   A step is {do, ...} and lasts `len` seconds. Steps on the same appliance (stir, then boil in the same pot) share one place on the counter.
   Food is written as 'raw>cooked': names of pieces from models/food.glb, with an optional colour to dip them in and a size, e.g. 'noodle~#ea6236/.6*1.1'.
   '#c0301a' is a liquid, 'tray' is what was just deep-fried, and a trailing '>' melts away while it cooks. */
export function cooking(kit){
const {THREE,KS,add,box,cyl,ball,group,bowlMesh,dbl,glow,M,V,span,ease,clamp,laid,aim,PIECE,rawOf,size,mix,PAINT,TINT,flatGeo,CT,PAW}=kit;
const up=V(0,1,0), PI=Math.PI, C=c=>new THREE.Color(c), {sin,cos,floor,abs,sqrt,min,max,round}=Math;

/* ---------- food ---------- */
const coats={}, coat=(n,i,c,k,raw)=>{const g=raw?rawOf(n,i):PIECE(n,i); if(!c)return g; return coats[g.uuid+c+k]??=(()=>{const q=g.clone(),a=q.attributes.color=g.attributes.color.clone(),to=C(c); // the same piece, dipped in a colour
  for(let j=0;j<a.count;j++)a.setXYZ(j,a.getX(j)+(to.r-a.getX(j))*k,a.getY(j)+(to.g-a.getY(j))*k,a.getZ(j)+(to.b-a.getZ(j))*k); return q})()};
const pieces={}, piece=(s,raw=false)=>pieces[s+raw]??=(()=>{const [,n,c,k,q]=/^([a-z_]+)(?:~(#\w{6})(?:\/([\d.]+))?)?(?:\*([\d.]+))?$/.exec(s); return {n,key:s+raw,s:+(q||1),geo:i=>coat(n,i,c,+(k||.6),raw)}})();
const food=t=>{const [s,n]=t.split('@'); return {...foodOf(s),...(n?{n:+n}:{})}}, foodOf=s=>s[0]==='#'?{liquid:s}:s.startsWith('tray')?{tray:true,done:s.split('>')[1]}:(q=>({st:q.filter(Boolean).map((x,i)=>piece(x,!i&&q.length>1)),melts:q.length>1&&!q[q.length-1]}))(s.split('>'));
const wide=p=>size(p.geo(0)).wide*p.s;
// what one step makes and a later one uses: not on the counter beforehand, and gone from the first place once it is taken
let step=0; const early=(a,n)=>a.late[n]&&step<a.idx, taken=(a,n)=>a.gone[n]<=step;
// a small bowlful of one ingredient, waiting beside the stove
const piles={}, pile=(p,n=15,r=.125,k=.72)=>piles[p.key+n]??=(()=>{const P=[],N=[],K=[],v=V(0,0,0),m=new THREE.Matrix4(); k*=p.s; const w=wide(p); if(w>.11){k*=.11/w;n=9}
  for(let i=0;i<n;i++){const h=p.geo(i).toNonIndexed(),{position:q,normal:o,color:c}=h.attributes,a=i*2.4,d=r*sqrt((i+.5)/n);m.compose(V(cos(a)*d,.034*(1-d/r)+(i%3)*.008,sin(a)*d),new THREE.Quaternion().setFromEuler(new THREE.Euler((i%5-2)*.22,a*1.7,(i%4-1.5)*.22)),V(k,k,k));
    for(let j=0;j<q.count;j++){P.push(...v.fromBufferAttribute(q,j).applyMatrix4(m));N.push(...v.fromBufferAttribute(o,j).transformDirection(m))}K.push(...c.array)}
  const g=flatGeo(P,K);g.setAttribute('normal',new THREE.Float32BufferAttribute(N,3));return g})();
const jump=n=>n%5?5:n%7?7:11; // where a tossed piece lands: every one somewhere else
const spot=(j,n,r,a=0)=>{const q=r*sqrt((j+.5)/n),w=j*2.4+a;return [cos(w)*q,sin(w)*q]}; // spread evenly over a round floor
const way=(e,K)=>{let i=0;while(i<K.length-1&&e>=K[i+1][0])i++;const a=K[i],b=K[min(i+1,K.length-1)],u=a===b?0:ease((e-a[0])/(b[0]-a[0]));return V(a[1]+(b[1]-a[1])*u,a[2]+(b[2]-a[2])*u,a[3]+(b[3]-a[3])*u)};
const during=(e,a,b,f=.3)=>span(e,a,a+f)*(1-span(e,b-f,b));

/* ---------- things that several motions use ---------- */
const LIQUID=new THREE.CylinderGeometry(.17,.14,.03,14), DROP=new THREE.SphereGeometry(.028,12,8);
const bowls=['#5a6695','#b4553b'].map(c=>[0,1,2,3].map(()=>{const g=bowlMesh(.19,.125,'#f6ead0',KS,c);g.userData=add(LIQUID,PAINT,0,.1,0,g);return g})); // one set for each of the two stations
const home=(X,k)=>V(X-.735,CT,-.53+k*.40);
const fall=Array.from({length:14},()=>add(DROP,PAINT,0,0,0,KS)), stream=add(new THREE.CylinderGeometry(.022,.030,1,10).translate(0,-.5,0),'#ffffff',0,0,0,KS);
const glassJar=(p,r,h)=>{const g=group(p); add(new THREE.CylinderGeometry(r,r*.8,h,18,1,true),new THREE.MeshLambertMaterial({color:'#dcebf5',side:THREE.BackSide}),0,h/2,0,g); cyl(r*.8,r*.8,.015,'#9fb4c4',0,.008,0,g,18);
  add(new THREE.TorusGeometry(r,.014,6,22),'#ffffff',0,h,0,g).rotation.x=PI/2; const H=add(new THREE.TorusGeometry(h*.26,.022,6,12,PI),'#dcebf5',-r*.95,h*.55,0,g);H.rotation.z=PI/2; g.userData.fill=add(new THREE.CylinderGeometry(r*.95,r*.80,1,18).translate(0,.5,0),'#ffffff',0,.02,0,g); return g};
const jug=glassJar(KS,.15,.30);
const spat=group(KS), sh=cyl(.022,.026,1,'#c99a5e',0,0,0,spat,8); ball(.075,'#c99a5e',0,0,0,spat,1,.5,1.3);
const whisk=group(KS); cyl(.026,.022,.42,'#8b98a2',0,.55,0,whisk,8); for(let i=0;i<3;i++){const m=add(new THREE.TorusGeometry(.085,.008,5,18),'#dfe6ea',0,.17,0,whisk);m.scale.y=1.9;m.rotation.y=i*PI/3}
const turner=group(KS); box(.17,.012,.20,'#aab6c0',0,.006,0,turner); const TG=V(.34,.36,.42); {const a=V(0,.01,.09),d=TG.clone().sub(a),h=cyl(.018,.018,d.length()+.14,'#43261f',0,0,0,turner,8);h.position.copy(a).addScaledVector(d.clone().normalize(),d.length()/2+.07);h.quaternion.setFromUnitVectors(up,d.normalize())}
const dust=Array.from({length:34},()=>ball(.013,'#fffaf0',0,0,0,KS)), fizz=Array.from({length:52},(_,i)=>ball(.026,i%3?'#ffe7a8':'#fff6dc',0,0,0,KS));
const burner=S=>{box(.98,.09,.86,'#59636b',0,CT+.045,-.06,S);cyl(.36,.36,.03,'#2f363c',0,CT+.1,-.06,S,20);box(.2,.05,.03,'#c3ccd4',0,CT+.05,.38,S);
  return Array.from({length:14},(_,i)=>{const a=i/14*6.283;return add(new THREE.ConeGeometry(.035,.1,5),glow(i%2?'#ffb03a':'#6fa8ff',1.3),cos(a)*.34,CT+.14,-.06+sin(a)*.34,S,false)})};
const burn=(K,t)=>K.flames.forEach((f,n)=>f.scale.y=(.8+.5*((floor(t*12)+n*5)%4)/3)*.6);
// powder or seeds falling from a paw at p onto a round patch around (x,y,z)
function sprinkle(t,p,x,y,z,r,c,n=34){dust.forEach((m,i)=>{const u=(t*1.9+i*.297)%1;m.visible=i<n;if(!m.visible)return;m.material=M(c);const q=i*2.4,d=sqrt((i+.5)/34)*r,k=.25+.75*u;m.position.set(p.x+(x+cos(q)*d-p.x)*k,p.y-.08+(y-p.y+.08)*u*u,p.z+(z+sin(q)*d*.85-p.z)*k)})}
const hold=(tool,tip,hand,H,k=1)=>{aim(tool,tip,hand);H.R.lerp(laid(hand,hand.clone().sub(tip).normalize(),PAW),k)};
function stick(tip,hand,H){hold(spat,tip,hand,H);const l=tip.distanceTo(hand)+.24;sh.scale.y=l;sh.position.y=l/2;spat.visible=true}
// the left paw tips something over the station: a bowl, the jug or the tray. s.at is when it is picked up
function tip(K,s,e,on,H,g,from,over,angle=1.5){const a=s.at, l=span(e,a,a+.55)*(1-span(e,a+1.4,a+1.9)), q=span(e,a+.5,a+.8)*(1-span(e,a+1.3,a+1.5));
  g.visible=true; g.position.lerpVectors(from,over,l); g.rotation.z=-angle*q; if(on)H.L.lerp(g.localToWorld(s.grip.clone()),span(e,a-.4,a-.05)*(1-span(e,a+1.8,a+2.2))); return q}
const GRIP=V(-.2,.06,.10), JUG=V(-.27,.17,.03), TRAYG=V(-.29,.02,.10);
function pourIn(K,s,e,on,H,t){ // y: how high the food lands
  const X=K.x+(K.dx||0), y=K.top; if(!s.tray&&K.slots.some(o=>o!==s&&!o.has&&o.k%4===s.k%4&&(o.k>s.k)===(step>=max(o.a.idx,s.a.idx))))return; // a fifth ingredient takes over the first empty bowl
  if(s.jug){tip(K,s,e,on,H,jug,home(K.x,s.k%4).add(V(0,0,.02)),V(X-.34,y+.46,-.05),1.35);const f=jug.userData.fill,u=1-span(e,s.at+.75,s.at+1.4);f.visible=u>.03&&!(s.a.after&&step<s.a.idx);f.scale.y=.02+.2*u;f.material=M(s.liquid)}
  else if(s.tray)tip(K,s,e,on,H,tray,V(X-.735,CT,.14),V(X-.50,y+.40,0),.9);
  else {const g=K.bowls[s.k%4], f=g.userData; tip(K,s,e,on,H,g,home(K.x,s.k%4),V(X-.40,y+.44,-.05)); f.visible=e<s.at+.95&&!(s.st&&early(s.a,s.st[0].n)); f.geometry=s.liquid?LIQUID:pile(s.st[0]); f.material=s.liquid?M(s.liquid):PAINT; f.position.y=s.liquid?.095:.08}
  if(!on)return; const v=e-s.at-.75;
  if(s.liquid&&v>0&&v<.62){stream.visible=true;stream.material=M(s.liquid);const h=y+.46;stream.position.set(X-(s.jug?.20:.24)+.02,h,-.05);stream.scale.set(s.jug?1.5:1,(h-K.floor)*min(1,v/.12),s.jug?1.5:1)}
  if(s.st&&v>0&&v<.9)fall.forEach((m,k)=>{const u=(v-k*.035)/.32;m.visible=u>0&&u<1;m.geometry=s.st[0].geo(k);m.material=PAINT;m.scale.setScalar(.8*s.st[0].s*min(1,.11/wide(s.st[0])));m.position.set(X-.2+u*.14+sin(k*9)*.06,y+.46-u*u*(y+.46-K.floor),-.05+cos(k*7)*.08);m.rotation.set(k,k*2,u*4)})}
// lays out the pieces of all the slots of a station on its round floor. a new order every round, so that no ingredient ends up on one side
function deal(K,r){const S=K.slots.filter(s=>s.st); K.on=[]; if(!S.length)return; const n=S.map(s=>{const w=max(.055,wide(s.st[s.st.length-1]));return s.n??clamp(round(r*r*1.15/(w*w)/S.length),3,14)});
  for(let j=0;j<14;j++)S.forEach((_,q)=>{const i=(q+j)%S.length;if(j<n[i])K.on.push({s:S[i],j})}); K.on.length=min(K.on.length,K.pool.length); K.on.forEach((p,i)=>{const w=wide(p.s.st[p.s.st.length-1]);[p.x,p.z]=spot(i,K.on.length,max(.05,r-w*.55));p.i=i})}
const stage=(p,e,E2,dry)=>{const s=p.s,n=s.st.length,v=e-s.at-(p.i%5)*.24; return s.melts&&(dry?E2>1.2+(p.i%5)*.24:v>2.6)?-1:min(n-1,(v>2.7?1:0)+(E2>1+(p.i%4)*.2?1:0))};

/* ---------- the stove: a pot, a pan. stirring, boiling and pan-frying happen in either ---------- */
function stove(isPan){const g=group(KS), K={g,isPan,flames:burner(g),pool:Array.from({length:34},()=>add(DROP,PAINT,0,0,0,KS)),floor:CT+(isPan?.183:.20),surf:CT+(isPan?.192:.38),top:CT+(isPan?.40:.44),R:isPan?.43:.375};
  const v=K.v=group(g); v.position.set(0,CT+(isPan?.13:.17),-.06);
  if(isPan){cyl(.5,.42,.03,'#2f363c',0,0,0,v,28);add(new THREE.CylinderGeometry(.53,.47,.1,28,1,true),dbl('#3b444b'),0,.05,0,v);add(new THREE.TorusGeometry(.53,.014,6,28),'#59636b',0,.1,0,v).rotation.x=PI/2;box(.09,.045,.5,'#43261f',-.41,.08,.70,v).rotation.y=-.55;cyl(.49,.45,.02,'#33262d',0,.043,0,v,28)}
  else {add(new THREE.CylinderGeometry(.45,.41,.3,26,1,true),dbl('#b4553b'),0,.15,0,v);add(new THREE.TorusGeometry(.45,.022,6,26),'#d07a52',0,.3,0,v).rotation.x=PI/2;for(const q of[-1,1])box(.14,.04,.2,'#8c3b2e',q*.51,.23,0,v);cyl(.41,.41,.012,'#6b2f24',0,.018,0,v,26)}
  K.soup=cyl(isPan?.49:.43,isPan?.45:.40,.02,new THREE.MeshLambertMaterial({color:'#cfc6a0'}),0,.05,0,v,28); K.oil=kit.oil(K.soup,.0125,isPan?.46:.41);
  K.bub=Array.from({length:12},()=>ball(.035,'#fbf0cc',0,0,0,g)); if(isPan)K.items=Array.from({length:6},()=>add(DROP,PAINT,0,0,0,KS)); return K}
const POT=stove(false), PAN=stove(true), dish=group(KS); cyl(.27,.2,.02,'#f6ead0',0,.012,0,dish,26); add(new THREE.TorusGeometry(.265,.01,6,26),'#b4553b',0,.022,0,dish).rotation.x=PI/2; // the plate raw meat waits on
const tinted2={}, sided=c=>tinted2[c||'']??=(()=>{const m=TINT(c).clone();m.side=THREE.DoubleSide;return m})();
function setStove(K,L){
  K.slots=[]; K.wetAt=null; K.colors=null; K.steps=L; let k=0;
  L.forEach((a,j)=>{if(a.soup)K.colors=a.soup; let at=.5; const take=s=>{K.slots.push({...s,a,j,k:k++,at,grip:s.jug?JUG:s.tray?TRAYG:GRIP});at+=1.9};
    if(a.jug)take({jug:true,liquid:a.jug}); if(a.do==='grill'){a.items=a.on.map(([n,i,x,z,s,c,y=0,raw])=>({p:piece(n),q:(raw||a.raw)&&piece(`${n.split('~')[0]}~${raw||a.raw}`),i,x,z,s,c,y})); if(a.batter)take({liquid:a.batter});
      const m=a.items.length; a.gap=min(.8,1.7/m); a.f0=a.batter?3.4:3.3; a.rounds??=1; a.len=a.roll?8:a.f0+a.rounds*m*a.gap+(a.rounds-1)*1.1+1.3}
    else {(a.add||[]).forEach(s=>take(food(s))); a.toss=a.do==='stir'&&K.isPan&&a.toss!==false; a.len=at+(a.do==='boil'?2.7:a.toss?3.5:2.5)+(a.top?1.1:0)}});
  // when it is wet: from the start if the first step says so, otherwise from the moment something liquid is poured
  K.pour=K.slots.find(s=>s.liquid&&!L[s.j].batter); K.first=!!L[0].soup&&!K.slots.some(s=>s.j===0&&s.liquid); K.colors??=K.pour?[K.pour.liquid,K.pour.liquid]:null;
  if(!K.colors)K.pour=null; deal(K,K.R);
  K.small=K.on.every(p=>wide(p.s.st[0])<.2); K.oil.visible=false}
function runStove(K,T,t,H){
  const X=K.x, now=T.findIndex(q=>q.on), S=K.slots; burn(K,t);
  const wet=K.first?1:K.pour?span(T[K.pour.j].e,K.pour.at+.8,K.pour.at+1.6):0, wj=K.first?0:K.pour?.j??0, we=T[wj].e-(K.first?0:K.pour?K.pour.at+1.6:0), wl=T[wj].len-(K.first?0:K.pour?K.pour.at+1.6:0), done=span(we,wl*.25,wl*.95);
  const v=K.v; let hop=0, rock=0; const last=T.length-1, jt=T.findIndex(q=>q.a.toss), tt=jt<0?[]:[2.35,1.35].map(q=>T[jt].len-q-(T[jt].a.top?1.1:0)), w=tt.map(q=>clamp((T[jt].e-q)/.75));
  hop=w.reduce((s,q)=>s+sin(q*PI),0); rock=w.reduce((s,q)=>s+sin(q*2*PI),0);
  v.position.set(0,CT+(K.isPan?.13+.07*hop:.17),-.06+.07*rock); v.rotation.x=-.2*rock;
  // what it is cooked in. a sauce in a pan cooks down
  K.soup.visible=wet>.02; const less=K.isPan?(.55+.40*wet)*(1-(jt>=0||T[last].a.do==='grill'?.22*done:0)):.95+.05*wet; K.soup.scale.set(less,1,less); K.soup.position.y=K.isPan?.05:.03+.17*wet;
  if(K.colors)K.soup.material.color.copy(C(K.colors[0])).lerp(C(K.colors[1]),done); K.oil.visible=!!K.greasy&&wet>.9; if(K.colors)K.oil.material=M(mix(K.colors[1],'#fff6dc',.55));
  const SY=K.floor+(K.surf-K.floor)*wet;
  K.bub.forEach((m,n)=>{const u=(t*.95+n*.37)%1,q=floor(t*.95+n*.37)+n;m.visible=now>=0&&wet>.9&&we>1.2&&u<.6&&T[now].a.do!=='grill';if(!m.visible)return;m.material=M(mix('#'+K.soup.material.color.getHexString(),'#fff6dc',.28));m.scale.setScalar((.4+u)*(K.isPan?.8:1.1));m.position.set(cos(q*2.3)*K.R*.82*less,SY+.005,-.06+sin(q*2.3)*K.R*.8*less)});
  // the pieces
  const q=T[max(0,now)], step=T.map((c,j)=>{const S1=S.filter(s=>s.j===j)[0], from=c.a.do==='grill'?99:(S1?1.9:.6)+.5; return max(0,min(c.e,(tt.length&&j===jt?tt[0]-.2:c.len-.4))-from)*2.1}), turn=step.reduce((a,b)=>a+b,0);
  K.pool.forEach((m,n)=>{const p=K.on[n]; m.visible=false; if(!p)return; const c=T[p.s.j], v0=c.e-p.s.at-1.0-(p.j%6)*.05; if(v0<=0||taken(c.a,p.s.st[0].n))return; const z=stage(p,c.e,p.s.j<last&&wet>.5?we:0,c.a.do==='stir'&&p.s.j<last&&!(K.pour&&K.pour.j===p.s.j)); if(z<0)return; m.visible=true;
    const f=p.s.st[z]; m.geometry=f.geo(p.j); m.material=PAINT; let r=Math.hypot(p.x,p.z), a=Math.atan2(p.z,p.x)+turn*(.72-r), x=cos(a)*r, zz=sin(a)*r, y=0, rx=0;
    w.forEach((u,k)=>{const h=clamp((u-.12)/.88),[a2,b2]=spot((p.i*jump(K.on.length)+k*3+2)%K.on.length,K.on.length,K.R-.09,k);x+=(a2-x)*ease(h);zz+=(b2-zz)*ease(h);y+=(.26+.05*(p.i%4))*4*h*(1-h);rx+=h*6.283});
    m.position.set(X+x,SY+(wet>.5&&!K.isPan?(wide(f)>.14?.055:.02)-size(m.geometry).sink*f.s:(p.i%3)*.012)+y,-.06+zz); m.rotation.set(rx,a+p.j*1.9,0); m.scale.setScalar(f.s)});
  // bowls, the jug, and what comes from the tray
  S.forEach(s=>pourIn(K,s,T[s.j].e,T[s.j].on,H,t));
  K.lump=(j,n)=>{const s=S.find(s=>s.tray), G=T[s.j].e; let [x,z]=spot(j,n,K.R-.07,turn*.2), y=0, rx=0; w.forEach((u,k)=>{const h=clamp((u-.12)/.88),[a2,b2]=spot((j*jump(n)+k*3+2)%n,n,K.R-.07,k);x+=(a2-x)*ease(h);z+=(b2-z)*ease(h);y+=(.30+.05*(j%4))*4*h*(1-h);rx+=h*6.283}); return {p:V(X+x,SY+.035+y,-.06+z),rx,f:clamp((G-s.at-.75-j*.03)/.3),done:s.done&&(w.length?w[j%2]>.45:G>s.at+2.4+(j%5)*.25)&&s.done}};
  if(K.items){const gi=T.findIndex(q=>q.a.do==='grill'); K.items.forEach(m=>m.visible=false); if(gi>=0)grill(K,T[gi],t,H,SY)}
  if(now<0||q.a.do==='grill')return;
  // the right paw stirs; in a pan the left one tosses, and at the end something is sprinkled on top
  const e=q.e, first=S.find(s=>s.j===now), s0=first?first.at+1.1:.4, tossing=now===jt?span(e,tt[0]-.35,tt[0]-.1)*(1-span(e,tt[1]+.75,tt[1]+1)):0, end=q.len-(q.a.top?1.1:0), go=span(e,s0,s0+.5)*(1-span(e,end-.45,end-.1)), ang=max(0,e-s0-.3)*3.15;
  const tp=V(X+cos(ang)*.2+.42*tossing,SY-.02+.30*tossing,-.06+sin(ang)*.17+.16*tossing), hd=V(X+.41+cos(ang)*.08+.32*tossing,CT+.83,.35+sin(ang)*.07); tp.lerp(V(X+.69,CT+.1,.1),1-go); hd.lerp(V(X+.67,CT+.34,.5),1-go); stick(tp,hd,H); spat.visible=go>.02;
  if(go<=.02)H.R.lerp(V(X+.5,CT+.2,.42),1);
  if(now===jt){v.updateMatrixWorld();H.L.lerp(v.localToWorld(V(-.50,.14,.80)),span(e,tt[0]-1.0,tt[0]-.5)*(1-span(e,tt[1]+.9,tt[1]+1.3)))}
  if(q.a.top){const sp=during(e,q.len-1.35,q.len-.02);H.R.lerp(V(X+.12+sin(e*8)*.14,CT+.62+abs(sin(e*13))*.04,.12),sp);if(e>q.len-1.05&&e<q.len-.2)sprinkle(t,H.R,X,SY+.05,-.04,.32,q.a.top,22)}
}
/* pan-frying: laid in raw, turned over one by one. batter is poured in and spreads */
function grill(K,T,t,H,SY){const {a,e,on}=T, X=K.x, m=a.items.length;
  const l=span(e,.35,.85)*(1-span(e,1.9,2.4)), q=span(e,.9,1.15)*(1-span(e,1.75,1.95));
  if(!a.batter){dish.visible=!early(a,a.items[0].p.n);dish.position.lerpVectors(V(X-.735,CT,.16),V(X-.46,CT+.58,-.02),l);dish.rotation.z=-.85*q;dish.updateMatrixWorld();if(on)H.L.lerp(dish.localToWorld(V(-.27,.03,.09)),span(e,0,.3)*(1-span(e,2.3,2.7)))}
  const flips=[]; for(let r=0;r<a.rounds;r++)for(let j=0;j<m;j++)flips.push([a.f0+r*(m*a.gap+1.1)+j*a.gap,j]);
  const R=a.roll?span(e,3.2,6.8):0;
  a.items.forEach((o,j)=>{const M1=K.items[j], w=wide(o.p)*o.s, F=flips.filter(f=>f[1]===j), us=F.map(f=>clamp((e-f[0]-.12)/.5)), n=us.reduce((s,u)=>s+u,0), hop=us.reduce((s,u)=>s+sin(u*PI),0), up1=o.y+(w>.3?.36:.24)*hop;
    const u=a.batter?span(e,1.3,2.5):clamp((e-1.15-j*.12)/.3); M1.visible=a.batter?u>.02:!early(a,o.p.n); const cooked=(us[0]??1)>.5||(a.roll&&e>3), f=cooked||!o.q?o.p:o.q; M1.geometry=f.geo(o.i); M1.material=sided(o.c);
    const to=V(X+o.x,SY+.012+up1,-.06+o.z); let s=o.s;
    if(a.batter){s*=.25+.75*u;M1.position.copy(to)} else {const from=dish.localToWorld(V((j-(m-1)/2)*.12,.05+.03*(j%2),(j%2-.5)*.05));M1.position.lerpVectors(from,to,u);M1.position.y+=.06*sin(u*PI);s*=min(1,.24/w)+(1-min(1,.24/w))*u;if(u<1)M1.rotation.z=0}
    M1.rotation.set(0,(o.turn||0),u<1?-.85*q*(1-u):-PI*(n%1),'YXZ'); M1.scale.setScalar(s);
    if(a.roll){const left=1-R; M1.scale.x=s*max(.001,left); M1.position.x=X+w*.92*(R); M1.visible=u>.02&&left>.04}});
  if(a.roll){const lg=K.log; lg.visible=R>.02; const rr=.03+.055*sqrt(R); lg.scale.set(rr,1,rr); lg.position.set(X-.36+.62*R,SY+rr,-.06); lg.rotation.set(PI/2,-R*9,0,'ZXY')}
  else if(K.log)K.log.visible=false;
  if(!on)return;
  // fat spits around whatever lies in the pan
  fizz.forEach((f,n)=>{const j=n%m,o=a.items[j],u=(t*2.6+n*.413)%1,c=floor(t*2.6+n*.413)*1.7+n*2.4,w=wide(o.p)*o.s*(a.batter?.25+.75*span(e,1.3,2.5):1),jump=n>38?.13*4*u*(1-u):0,air=flips.some(f=>f[1]===j&&e>f[0]&&e<f[0]+.7); f.visible=e>1.7+j*.1&&!air&&u<.75&&n<46&&!(a.roll&&R>0);if(!f.visible)return;f.scale.setScalar((.25+.5*u)*(jump?.8:1));const k=K.items[j].position;f.position.set(k.x+cos(c)*(w*.92+.02*u),SY+.008+jump,k.z+sin(c)*(w*.8+.02*u))});
  // the turner goes under each one in turn
  let tp=V(X+.50,CT+.42,.06), tilt=0; const go=a.roll?during(e,2.7,7.2):during(e,2.6,a.len-.35);
  if(a.roll)tp=V(X-.36+.62*R+.10,SY+.05+.03*abs(sin(e*5)),.06); else for(const [f,j] of flips){const o=a.items[j], k=span(e,f-a.gap*.5,f-.02)*(1-span(e,f+.32,f+.32+a.gap*.45)); tp.lerp(V(X+o.x+.07,SY+.03+.20*span(e,f+.02,f+.25),-.06+o.z+.07),k); tilt=max(tilt,span(e,f+.05,f+.25)*(1-span(e,f+.3,f+.5)))}
  tp.lerp(V(X+1.3,CT+.4,.9),1-go); turner.visible=go>.03; turner.position.copy(tp); turner.rotation.z=.5*tilt; turner.updateMatrixWorld(); H.R.lerp(laid(turner.localToWorld(TG.clone()),TG.clone().normalize().transformDirection(turner.matrixWorld),PAW),go)}
{ // a rolled omelette, seen from the side while it is being rolled
  const g=PAN.log=group(KS), m=add(new THREE.CylinderGeometry(1,1,.44,18),new THREE.MeshLambertMaterial({color:'#f0b437'}),0,0,0,g); m.castShadow=true; for(const q of[-1,1])for(const [r,c] of[[.86,'#ffe07a'],[.55,'#e89a28'],[.36,'#ffe07a']]){const d=add(new THREE.CylinderGeometry(r,r,.004,16),c,0,q*(.222+.003*(1-r)),0,g);d.castShadow=false}}

/* ---------- deep frying ---------- */
const FRY=(()=>{const g=group(KS), K={g,flames:burner(g),floor:CT+.40,top:CT+.46,slots:[],on:[]}, f=group(g); f.position.set(0,CT+.17,-.06);
  add(new THREE.CylinderGeometry(.48,.42,.3,28,1,true),dbl('#3b444b'),0,.15,0,f);add(new THREE.TorusGeometry(.48,.02,6,28),'#8b98a2',0,.3,0,f).rotation.x=PI/2;for(const q of[-1,1]){const h=add(new THREE.TorusGeometry(.09,.02,6,12,3.14),'#8b98a2',q*.49,.22,0,f);h.rotation.set(PI/2,0,-q*PI/2)}
  cyl(.462,.44,.02,'#dd9a34',0,.225,0,f,28);add(new THREE.RingGeometry(.40,.455,28),new THREE.MeshLambertMaterial({color:'#b8741f'}),0,.2365,0,f,false).rotation.x=-PI/2;return K})();
const wire=(L,g,r,y)=>{for(let k=-2;k<=2;k++){const q=k*r/2.6,w=2*sqrt(r*r-q*q)*(L?1:0)||2*r;box(w,.008,.012,'#c3ccd4',0,y,q,g);box(.012,.008,w,'#c3ccd4',q,y,0,g)}};
const skim=group(KS), GS=V(.34,.30,.50); add(new THREE.TorusGeometry(.2,.014,6,24),'#dfe6ea',0,.012,0,skim).rotation.x=PI/2; wire(1,skim,.195,0);
{const a=V(.08,.012,.18),d=GS.clone().sub(a),h=cyl(.016,.016,d.length()+.16,'#c3ccd4',0,0,0,skim,8);h.position.copy(a).addScaledVector(d.clone().normalize(),d.length()/2+.08);h.quaternion.setFromUnitVectors(up,d.normalize())}
const tray=group(KS); box(.56,.02,.52,'#59636b',0,.012,0,tray); for(const q of[-1,1]){box(.56,.05,.018,'#8b98a2',0,.03,q*.26,tray);box(.018,.05,.52,'#8b98a2',q*.28,.03,0,tray)} wire(0,tray,.25,.045);
const FY=CT+.405, SCOOP=[4.9,6.7], lumps=Array.from({length:14},()=>add(DROP,PAINT,0,0,0,KS)), CRUST=new THREE.MeshLambertMaterial({vertexColors:true});
const onTray=(j,n)=>n<5?V((j-(n-1)/2)*.17,.10,(j%2-.5)*.06):j<9?V((j%3-1)*.165+.012*sin(j*5),.095,(floor(j/3)-1)*.155):V(((j-9)%2-.5)*.17+.02*sin(j*3),.185,(floor((j-9)/2)-.8)*.13);
function setFry(K,[a]){a.n??=14; a.len=8.6; [a.p,a.q]=a.food.split('>').map(x=>piece(x)); K.slots=[{st:[a.p],a,k:0,at:.5,j:0,grip:GRIP}]}
function runFry(K,[{a,e,on}],t,H,next){
  const X=K.x, F=e, N=a.n, big=N<5; burn(K,t); pourIn(K,K.slots[0],e,on,H,t); fall.forEach(m=>{if(on)m.visible=false});
  if(on){const st=span(F,2.4,2.8)*(1-span(F,4.3,4.6)), q=F*2.3, sh2=SCOOP.reduce((s,q)=>s+(F>q+.72&&F<q+.95?sin((F-q)*55)*.02:0),0), tp=way(e,[[0,1.5,.5,.9],[1.95,1.5,.5,.9],[2.4,.14,.03,.04],[4.6,.10,.03,.04],...SCOOP.flatMap(q=>[[q,-.17,-.05,-.02],[q+.3,.02,-.06,-.02],[q+.68,.05,.22,.0],[q+.95,.05,.22,.0],[q+1.22,.58,.07,.12],[q+1.55,.58,.07,.12]]),[8.6,1.5,.5,.9]]);
    skim.visible=true; skim.position.set(X+tp.x+cos(q)*.17*st,FY+tp.y+sh2,tp.z+sin(q)*.13*st); skim.rotation.z=-.7*SCOOP.reduce((s,q)=>s+span(e,q+1.18,q+1.32)*(1-span(e,q+1.48,q+1.62)),0); skim.updateMatrixWorld();
    const p=skim.localToWorld(GS.clone()); H.R.copy(laid(p,GS.clone().sub(V(.08,.012,.18)).normalize().transformDirection(skim.matrixWorld),PAW))}
  if(!next){tray.visible=true;tray.position.set(X+.80,CT,.14);tray.rotation.z=0} tray.updateMatrixWorld();
  CRUST.color.set('#ffffff').lerp(C('#e8a94e'),span(e,2.1,4.1)*(e<4.1?1:0));
  lumps.forEach((m,j)=>{const t1=1.05+j*.05, k=j%2, i=j>>1, sc=SCOOP[k], half=Math.ceil(N/2); m.visible=j<N&&F>t1; if(!m.visible)return;
    const form=F<4.1?a.p:a.q; m.geometry=form.geo(j>>2); m.material=F<4.1?CRUST:PAINT; let S=form.s;
    const [x,z]=spot(j,N,big?.24:.37,max(0,min(F,4.6)-2.4)*.28), u=clamp((F-t1)/.3), under=.07*span(F,t1+.26,t1+.4)*(1-span(F,t1+.5,t1+1)), P=V(X+x*u-(1-u)*.2,(CT+.84)*(1-u*u)+(FY-.005)*u*u-under+(u===1?.010*sin(t*7+j*2):0),-.06+z);
    let rx=u*(big?6.283:3)+.12*sin(t*5+j), ry=big?j*.5:j*1.9;
    if(F>sc){const c=span(F,sc+.06+i*.03,sc+.3+i*.03),[ox,oz]=big?[(i-(half-1)/2)*.15,0]:spot(i,7,.155);P.lerp(skim.localToWorld(V(ox,i<5?.055:.125,oz)),on?c:1);rx*=1-c;
      const v=on?clamp((F-sc-1.26-i*.02)/.2):1,rest=tray.localToWorld(onTray(j,N));if(v>0){P.lerp(rest,v);P.y=max(P.y,rest.y)}}
    if(F>=99){P.copy(tray.localToWorld(onTray(j,N)));rx=0}
    const to=next?.lump?.(j,N); if(to&&to.f>0){P.x+=(to.p.x-P.x)*to.f;P.z+=(to.p.z-P.z)*to.f;P.y=to.p.y+(P.y-to.p.y)*(1-to.f*to.f);rx+=to.rx;if(to.done){const g=piece(to.done);m.geometry=g.geo(j>>2);m.material=PAINT;S=g.s*1.04}}
    m.position.copy(P);m.rotation.set(rx,ry,0);m.scale.setScalar(S)});
  if(on)fizz.forEach((m,n)=>{const j=n%N,o=lumps[j],u=(t*2.1+n*.413)%1,c=floor(t*2.1+n*.413)*1.7+n*2.4,w=wide(a.p)*(big?.9:1);m.visible=F>1.4+j*.05&&F<SCOOP[j%2]+.2&&u<.8;if(!m.visible)return;
    const wild=1.35-.6*span(F,2.2,4.4),jump=n>41?.17*4*u*(1-u):0;m.scale.setScalar((.35+.75*u)*wild*(jump?.5:1));m.position.set(o.position.x+cos(c)*(w+.03*u),FY+.006+jump,o.position.z+sin(c)*(w*.93+.03*u))})}

/* ---------- mixing: tossed by hand or with a spoon, or whisked into a batter ---------- */
const MIX=(()=>{const g=group(KS), K={g,floor:CT+.09,top:CT+.42,R:.33,pool:Array.from({length:30},()=>add(DROP,PAINT,0,0,0,KS))}; cyl(.5,.5,.012,'#8c5a3a',0,CT+.006,-.04,g,30); const b=bowlMesh(.47,.26,'#c3ccd4',g,'#8b98a2');b.position.set(0,CT+.012,-.04);
  K.pool2=add(new THREE.CylinderGeometry(1,.92,.02,28),new THREE.MeshLambertMaterial({color:'#ffffff'}),0,0,-.04,g); return K})();
function setMix(K,[a]){let k=0,at=.5; K.slots=(a.has||[]).map(s=>({...food(s),a,j:0,k:-1,at:-9,has:true})); (a.add||[]).forEach(s=>{const f=food(s);K.slots.push({...f,a,j:0,k:k++,at,grip:f.tray?TRAYG:GRIP});at+=1.9}); a.len=at+3.1+(a.top?1.1:0);
  const wet=K.slots.filter(s=>s.liquid); K.wetAt=wet.length?wet[wet.length-1].at:null; deal(K,K.R); if(a.tool==='whisk')K.on.length=min(K.on.length,16)}
function runMix(K,[{a,e,on,len}],t,H){const X=K.x, S=K.slots, s0=S.filter(s=>!s.has&&!s.tray).length?1.7:.6, end=len-(a.top?1.1:0), stir=max(0,min(e,end-.4)-s0), wetAt=K.wetAt??(S.some(s=>s.tray)?S.find(s=>s.tray).at:.2), after=e-wetAt-1.4, batter=!!a.batter;
  const p2=K.pool2, wets=S.filter(s=>s.liquid), L=batter?(.30+.70*S.reduce((v,s)=>v+span(e,s.at+.8,s.at+1.4),0)/S.length)*(e>=S[0].at+.75?1:0):a.crumbs?.62:wets.reduce((v,s)=>max(v,span(e,s.at+.8,s.at+1.3)),0)*(.30-.14*span(after,.6,3)); p2.visible=L>.02;
  const r=batter?.27+.13*L:a.crumbs?.36:.24+.4*L*.3; p2.scale.set(r,1,r); p2.position.y=CT+(batter?.055+.125*L:a.crumbs?.11:.075); p2.material.color.copy(C(batter?a.batter[0]:a.crumbs||wets[0]?.liquid||'#ffffff')); if(batter)p2.material.color.lerp(C(a.batter[1]),span(e,wetAt+1.2,end-.6));
  K.pool.forEach((m,n)=>{const p=K.on[n];m.visible=false;if(!p)return;const v=e-p.s.at-1.0-(p.j%6)*.05,n0=p.s.st[0].n;if(v<=0||taken(a,n0)||early(a,n0))return; const st=p.s.st,mixed=after-.5-(p.i%7)*.26;if(p.s.melts&&mixed>0)return; m.visible=true; const f=st[mixed>0?st.length-1:0];m.geometry=f.geo(p.j);m.material=PAINT;
    const r=Math.hypot(p.x,p.z),ang=Math.atan2(p.z,p.x)+stir*(a.tool==='whisk'?1.6:1.1)*(.9-r),work=on?during(e,s0+.4,end-.3):0,lift=work*max(0,sin(stir*5+p.i*1.7))*.05;
    m.position.set(X+cos(ang)*r,(batter||a.crumbs?p2.position.y+.012-size(m.geometry).sink*f.s*.7:CT+.06+.75*r*r+.13*(1-r/K.R)*(K.on.length>12?1:.45)+(p.i%3)*.018)+lift,-.04+sin(ang)*r); m.rotation.set(.25*sin(p.i*3+stir*2*work),ang+p.j*1.9,.25*cos(p.i*5+stir*2*work)); m.scale.setScalar(f.s)});
  S.forEach(s=>{if(!s.has)pourIn(K,s,e,on,H,t)});
  K.lump=(j,n)=>{const s=S.find(s=>s.tray),[x,z]=spot(j,n,K.R-.06,stir*.8);return {p:V(X+x,CT+.13+.06*(j%3)+.03*max(0,sin(stir*5+j)),-.04+z),rx:stir*.6,f:clamp((e-s.at-.75-j*.03)/.3),done:s.done&&e>s.at+2.2+(j%5)*.2&&s.done}};
  if(!on)return; const go=span(e,s0,s0+.5)*(1-span(e,end-.45,end-.1)), k=a.tool==='whisk'?6.5:3.6, q=stir*k, busy=S.some(s=>!s.has&&e>s.at-.4&&e<s.at+2.0);
  if(a.tool==='hand'){H.R.lerp(V(X+.20+cos(q)*.09,CT+.27+.05*sin(q*2),.05+sin(q)*.10),go); H.L.lerp(V(X-.20-cos(q+.9)*.09,CT+.27+.05*sin(q*2+1.5),.05+sin(q+.9)*.10),busy?0:go*span(e,s0+.3,s0+.8))}
  else {const tp=V(X+cos(q)*.17,CT+.10+(batter?.04:0),-.04+sin(q)*.13), hd=V(X+.36+cos(q)*.09,CT+.80,.32+sin(q)*.08); tp.lerp(V(X+.70,CT+.1,.1),1-go);hd.lerp(V(X+.67,CT+.36,.5),1-go);
    if(a.tool==='whisk'){whisk.visible=go>.02;hold(whisk,tp,tp.clone().add(hd.clone().sub(tp).normalize().multiplyScalar(.62)),H)} else {stick(tp,hd,H);spat.visible=go>.02} if(go<=.02)H.R.set(X+.5,CT+.2,.42);
    H.L.lerp(V(X-.47,CT+.30,.12),busy?0:go)}
  if(a.top){const sp=during(e,len-1.35,len-.02);H.R.lerp(V(X+.12+sin(e*8)*.12,CT+.62+abs(sin(e*13))*.04,.10),sp);if(e>len-1.05&&e<len-.2)sprinkle(t,H.R,X,CT+.2,-.04,.28,a.top,22)}}

/* ---------- shaping by hand, rolling up, rolling out: all on a floured board ---------- */
const DO=(()=>{const g=group(KS), K={g,floor:CT+.07,top:CT+.4,slots:[]}; box(1.02,.06,.74,'#e3cfa6',0,CT+.03,.02,g);box(1.02,.062,.03,'#c9ae7c',0,CT+.03,.38,g); K.flour=cyl(.30,.30,.004,'#fff8ea',-.05,CT+.062,.04,g,20);K.flour.scale.z=.8;
  K.dough=ball(.17,'#fff6ec',-.33,CT+.12,-.20,g,1,.62,.86); K.one=ball(.075,'#fff6ec',0,0,0,KS); K.plate=group(g);K.plate.position.set(.29,CT+.06,-.17);cyl(.235,.20,.022,'#8c5a3a',0,.012,0,K.plate,26);K.out=Array.from({length:12},()=>add(DROP,PAINT,0,0,0,KS)); K.held=Array.from({length:3},()=>add(DROP,PAINT,0,0,0,KS));
  // for rolling up
  K.mat=group(g);for(let i=0;i<13;i++)box(.62,.014,.036,i%2?'#d9b77a':'#c9a361',0,CT+.068,-.30+i*.047,K.mat); K.gim=box(.54,.006,.44,'#22382a',0,CT+.080,-.02,g); K.rice=add(new THREE.BoxGeometry(1,.022,.34),'#fff6e6',0,CT+.094,-.0,g); K.fill=['#e07f2c','#f6b13a','#56813a','#d2452b','#dca878'].map((c,i)=>box(.52,.030,.034,c,0,CT+.12,.02+i*.036-.05,g));
  K.log=group(KS); const lg=add(new THREE.CylinderGeometry(.088,.088,.54,18),'#22382a',0,0,0,K.log);lg.rotation.z=PI/2;for(const q of[-1,1]){for(const [r,c,k] of[[.076,'#fff6e6',.272],[.036,'#f6b13a',.274],[.018,'#d2452b',.276]]){const d=add(new THREE.CylinderGeometry(r,r,.004,14),c,q*k,0,0,K.log);d.rotation.z=PI/2}}
  K.slices=Array.from({length:7},()=>add(DROP,PAINT,0,0,0,KS)); K.knife=group(KS);box(.014,.16,.42,'#cfd8df',0,.08,-.08,K.knife);box(.016,.025,.42,'#f4f8fa',0,.010,-.08,K.knife);box(.045,.06,.32,'#43261f',0,.135,.27,K.knife); K.knife.rotation.y=.32;
  // for rolling out
  K.pin=group(KS);cyl(.05,.05,.52,'#c99a5e',0,0,0,K.pin,14).rotation.z=PI/2;cyl(.024,.024,.76,'#8d5734',0,0,0,K.pin,10).rotation.z=PI/2; K.sheet=add(new THREE.CylinderGeometry(1,1.02,1,26),'#fff3dc',0,0,0,g); K.strips=Array.from({length:7},()=>add(DROP,PAINT,0,0,0,KS)); return K})();
function setDough(K,[a]){K.a=a; a.len=a.do==='roll'?7.8:a.do==='pin'?7.6:6.9; for(const m of[K.dough,K.one,K.sheet])m.material=M(a.dough||'#fff6ec'); if(a.do==='shape'){a.p=piece(a.food);const w=wide(a.p);a.q=w<.06?3:w<.095?2:1;a.big=w>.12;a.n??=4} else if(a.do==='pin')a.p=piece(a.food)}
function runDough(K,[{a,e,on}],t,H){const X=K.x, is=a.do; for(const n of['dough','plate','flour'])K[n].visible=is!=='roll'; K.dough.visible=is==='shape'; K.one.visible=false;K.pin.visible=K.sheet.visible=is==='pin'; for(const m of[K.mat,K.gim,K.rice,...K.fill,K.log])m.visible=is==='roll'; [...K.out,...K.held,...K.slices,...K.strips].forEach(m=>m.visible=false);K.knife.visible=false;K.plate.visible=is==='shape';
  if(is==='shape'){const n=a.n, T=5.8/n, c=clamp(floor((e-.6)/T),-1,n), u=(e-.6-c*T)/T, at=(k,i)=>{const N=n*a.q,j=k*a.q+i;if(a.big)return V((j%2-.5)*.21,.024,n<3?0:(floor(j/2)-.5)*.20);const [x,z]=spot(j,N,.185);return V(x,.024,z)}, world=v=>v.applyMatrix4(K.plate.matrixWorld); K.g.updateMatrixWorld(true);
    const S=a.p.s*(a.big?.74:.9), left=1-clamp((e-.6)/T/n); K.dough.scale.set(.35+.65*left,(.3+.7*left)*.62,(.35+.65*left)*.86);K.dough.visible=left>.05&&!(a.after&&step<a.idx);
    K.out.forEach((m,j)=>{const k=floor(j/a.q);if(j>=n*a.q||taken(a,a.p.n)||!(k<c||(k===c&&u>.94)||e>50))return;m.visible=true;m.geometry=a.p.geo(j);m.material=PAINT;m.scale.setScalar(S);m.position.copy(world(at(k,j%a.q)));m.position.y+=a.lift||0;m.rotation.set(0,j*1.3*(a.big?.2:1),0)});
    if(!on||c<0||c>=n)return; const mid=V(X-.05,CT+.17,.15), src=V(X-.33,CT+.21,-.16), dst=world(at(c,0)).add(V(0,.09,0)), roll=during(u,.20,.72,.10)*(n<4?.75:1), q=u*T*11, ball1=V(0,0,0);
    ball1.copy(src).lerp(mid,span(u,.12,.26)).lerp(dst,span(u,.72,.92)); const ready=u>.56;
    if(!ready){K.one.visible=u>.08;K.one.position.copy(ball1);const k=(a.big?1.3:1)*(.8+.2*span(u,.1,.3));K.one.scale.set(k*(1+.15*sin(q)*roll),k*(1-.15*sin(q)*roll),k);K.one.rotation.set(q*.5,0,q*.7)}
    else K.held.forEach((m,i)=>{if(i>=a.q||u>.94)return;m.visible=true;m.geometry=a.p.geo(c*a.q+i);m.material=PAINT;m.scale.setScalar(S);m.position.copy(ball1).add(V((i-(a.q-1)/2)*.075,-.03,(i%2)*.04));m.rotation.set(0,c+i,0)});
    H.L.lerp(src.clone().add(V(-.03,.10,.05)).lerp(mid.clone().add(V(-.215-.012*sin(q)*roll,.02+.03*cos(q)*roll,-.05+.05*cos(q)*roll)),span(u,.12,.28)).lerp(V(X-.36,CT+.22,.16),span(u,.74,.95)),span(e,.2,.6)*(1-span(e,a.len-.6,a.len-.1)));
    H.R.lerp(mid.clone().add(V(.215+.012*sin(q)*roll,.03-.03*cos(q)*roll,-.05-.05*cos(q)*roll)).lerp(dst.clone().add(V(.05,.13,.10)),span(u,.70,.90)).lerp(mid.clone().add(V(.215,.03,-.05)),span(u,.95,1)),span(e,.2,.6)*(1-span(e,a.len-.6,a.len-.1)))}
  else if(is==='roll'){const r=span(e,.35,1.4), up1=span(e,3.3,4.9), z=.17-.30*up1, cut=clamp((e-5.4)/1.9); K.gim.visible=K.rice.visible=up1<.97; K.rice.scale.x=.03+.49*r; K.rice.position.x=-.24*(1-r); K.rice.visible&&=r>.02;
    // sheet, rice and filling are taken up into the roll from the near edge
    const rest=1-up1; K.gim.scale.z=max(.01,rest);K.gim.position.z=-.02-.22*(1-rest);K.rice.scale.z=max(.01,rest);K.rice.position.z=-.17*(1-rest);
    K.fill.forEach((m,i)=>{const f=clamp((e-1.5-i*.28)/.28);m.visible=f>0&&up1<.35;m.position.y=CT+.12+.34*(1-f*f)});
    K.log.visible=up1>.06&&cut<1; const g=.5+.5*span(e,3.3,4.3); K.log.position.set(X,CT+.075+.088*g,z);K.log.scale.set(1,g,g);K.log.rotation.set(-up1*7,0,0);
    // then cut into slices from the right
    const n=7,k=floor(cut*n),len=.54/n; if(cut>0){K.log.scale.x=max(.001,1-k/n);K.log.position.x=X-(k/n)*.27;K.log.visible=k<n;K.slices.forEach((m,i)=>{if(i>=k)return;m.visible=true;m.geometry=PIECE('gimbab',i);m.material=PAINT;m.scale.setScalar(.72);const fall1=clamp((cut*n-i-1)*3+1);m.position.set(X+.27-len*(i+.5)+.05*fall1,CT+.075+.088-.045*fall1,z+.02*fall1);m.rotation.set(0,0,-PI/2+1.0*fall1)})}
    if(!on)return; K.knife.visible=e>5.1&&e<7.5; const x=X+.27-len*(cut*n<n?floor(cut*n)+1:n), chop=abs(cos(cut*n*PI));
    H.R.lerp(V(X+.26*sin(e*5),CT+.24+.03*abs(sin(e*10)),.06),during(e,.2,1.5)); H.L.lerp(V(X-.18,CT+.36,.02+.06*sin(e*9)).add(V(.12*sin(e*7),.05*abs(sin(e*9)),0)),during(e,1.3,3.1));
    const both=during(e,3.0,5.2); H.R.lerp(V(X+.20,CT+.075+.088*g+.17,z+.09),both);H.L.lerp(V(X-.20,CT+.075+.088*g+.17,z+.09),both);
    if(K.knife.visible){const i2=during(e,5.1,7.5);K.knife.position.set(x+(1-i2)*.4,CT+.075+chop*.16+(1-i2)*.2,z+.0);H.R.lerp(K.knife.position.clone().add(V(.02,.14,.30)),i2);H.L.lerp(V(max(X-.42,x-.24),CT+.29,z+.05),i2)}}
  else {const o=span(e,.5,4.0), fold=span(e,4.2,4.7), cut=clamp((e-4.9)/2.0), z=.02+.17*sin(max(0,e-.6)*4.2)*during(e,.5,4.0), sheet=K.sheet; const rr=.15+.24*o; sheet.visible=cut<1; sheet.scale.set(rr*(1-.0*fold),(.13-.10*o)+.05*fold,rr*.86*(1-.62*fold)); sheet.position.set(-.05,CT+.062+sheet.scale.y/2,.03);
    const n=7,k=floor(cut*n); if(cut>0){const w=2*rr/n;sheet.scale.x=rr*max(.001,1-k/n);sheet.position.x=-.05-rr*k/n;K.strips.forEach((m,i)=>{if(i>=k||taken(a,a.p.n))return;m.visible=true;m.geometry=a.p.geo(i);m.material=PAINT;m.scale.setScalar(a.p.s*.82);const [x1,z1]=spot(i,7,.13);m.position.set(X+.33+x1*.8,CT+.065+.02*(i%3),.02+z1);m.rotation.y=i*1.7});
      if(on){K.knife.visible=true;const i2=during(e,4.8,7.1),x=X-.05+rr-w*(k+1);K.knife.position.set(x+(1-i2)*.4,CT+.07+abs(cos(cut*n*PI))*.15+(1-i2)*.2,.04);H.R.lerp(K.knife.position.clone().add(V(.02,.14,.30)),i2);H.L.lerp(V(x-.22,CT+.24,.08),i2)}}
    const go=during(e,.3,4.2); K.pin.visible=e<4.6; K.pin.position.set(X-.05,CT+.062+(.13-.10*o)+.05,z).lerp(V(X+.05,CT+.115,-.32),1-go); if(on){H.R.lerp(V(X+.30,CT+.062+(.13-.10*o)+.07,z).add(V(0,.03,.03)),go);H.L.lerp(V(X-.40,CT+.062+(.13-.10*o)+.07,z).add(V(0,.03,.03)),go);if(e>.5&&e<1.6)sprinkle(t,V(X+.1,CT+.5,.1),X-.05,CT+.09,.03,.25,'#fffaf0',12)}}}

/* ---------- the blender ---------- */
const BLEND=(()=>{const g=group(KS), K={g,floor:CT+.24,top:CT+.60,dx:.17,slots:[]}; const b=add(new THREE.CylinderGeometry(.17,.23,.19,20),'#b4553b',0,CT+.095,-.06,g); cyl(.045,.045,.03,'#f6ead0',0,CT+.09,.155,g,14).rotation.x=PI/2; box(.012,.04,.012,'#43261f',0,CT+.10,.175,g); K.jar=glassJar(KS,.19,.44); K.lid=group(KS);cyl(.2,.2,.045,'#2f363c',0,0,0,K.lid,20);cyl(.07,.08,.05,'#59636b',0,.045,0,K.lid,14);
  K.bits=Array.from({length:16},()=>add(DROP,PAINT,0,0,0,K.jar)); return K})();
function setBlend(K,[a]){let at=.5; K.slots=a.add.map((s,k)=>{const f={...food(s),a,j:0,k,at,grip:GRIP};at+=1.9;return f}); a.on=at+.5; a.off=at+3.0; a.len=at+3.7; K.solid=K.slots.filter(s=>s.st)}
function runBlend(K,[{a,e,on}],t,H,after){const X=K.x,S=K.slots, run=during(e,a.on,a.off,.12), shake=on?run*sin(t*75)*.007:0, k=span(e,a.on+.1,a.on+1.5), lidOn=span(e,a.on-.6,a.on-.2)*(1-span(e,a.off+.1,a.off+.5)), J=K.jar; J.visible=!K.taken; J.position.set(X+shake,CT+.19,-.06+shake*.7); J.rotation.set(0,-.5,0);
  const got=S.map(s=>span(e,s.at+.8,s.at+1.4)), fill=got.reduce((s,q)=>s+q,0)/S.length, L=S.map((s,i)=>s.liquid?got[i]:0).reduce((s,q)=>s+q,0), f=J.userData.fill, h=max(.05*L+.10*L,k*.26*fill); f.visible=h>.01; f.scale.y=max(.01,h); f.material=K.mat??=new THREE.MeshLambertMaterial({color:'#ffffff'}); f.material.color.copy(C(S.find(s=>s.liquid)?.liquid||a.color)).lerp(C(a.color),span(e,a.on,a.on+1.2)); f.material.emissive.copy(f.material.color).multiplyScalar(.28);
  K.bits.forEach((m,n)=>{const s=K.solid[n%K.solid.length]; m.visible=false; if(!s||n>=10||e<s.at+1.05+n*.03||k>.8)return; m.visible=true; const p=s.st[0],w=min(1,.075/wide(p)); m.geometry=p.geo(n);m.material=PAINT;m.scale.setScalar(p.s*w*(1-.75*k)); const q=n*2.4+k*t*14,r=.085+.03*run; m.position.set(cos(q)*r,.06+(floor(n/3))*.055+.10*run*abs(sin(t*9+n)),sin(q)*r);m.rotation.set(n+k*t*9,n*2,0)});
  S.forEach(s=>pourIn(K,s,e,on,H,t));
  const rest=V(X+.46,CT+.03,.10), seat=V(X+shake,CT+.65,-.06+shake); K.lid.visible=!K.taken||!on; K.lid.position.copy(rest).lerp(V(X+.25,CT+.92,.0),span(e,a.on-1.0,a.on-.6)*(1-span(e,a.off+.5,a.off+.8))).lerp(seat,lidOn);
  if(on)H.R.lerp(K.lid.position.clone().add(V(.02,.17,.05)),during(e,a.on-1.3,a.off+.95))}

/* ---------- the oven ---------- */
const OVEN=(()=>{const g=group(KS), K={g,floor:CT+.1,top:CT+.5,slots:[]}, w=.92,h=.60,z0=-.56,z1=.02,B='#59636b'; box(w,.05,z1-z0,B,0,CT+.025,(z0+z1)/2,g);box(w,.07,z1-z0,'#6b7680',0,CT+h,(z0+z1)/2,g);for(const q of[-1,1])box(.07,h,z1-z0,B,q*(w/2-.035),CT+h/2,(z0+z1)/2,g);box(w,h,.03,'#3a1f16',0,CT+h/2,z0,g); K.back=box(w-.14,h-.12,.01,new THREE.MeshBasicMaterial({color:'#3a1a10'}),0,CT+h/2,z0+.022,g); K.bottom=box(w-.14,.01,z1-z0-.05,new THREE.MeshBasicMaterial({color:'#4a2212'}),0,CT+.056,(z0+z1)/2,g);
  for(let i=-3;i<=3;i++)box(.012,.012,.50,'#c3ccd4',i*.105,CT+.125,(z0+z1)/2,g); box(w,.10,.035,'#3b444b',0,CT+h-.02,z1+.012,g); for(const x of[-.3,-.16,.3]){const k=cyl(.032,.032,.03,'#f6ead0',x,CT+h-.02,z1+.04,g,12);k.rotation.x=PI/2} K.dial=box(.010,.045,.012,'#b4553b',.3,CT+h-.02,z1+.058,g);
  K.door=group(g);K.door.position.set(0,CT+.055,z1+.02);const H=h-.13;box(w-.04,.07,.03,'#3b444b',0,.035,0,K.door);box(w-.04,.06,.03,'#3b444b',0,H-.03,0,K.door);for(const q of[-1,1])box(.09,H,.03,'#3b444b',q*(w/2-.065),H/2,0,K.door);box(.5,.025,.03,'#c3ccd4',0,H-.03,.045,K.door);
  K.lamp=new THREE.PointLight('#ff9a3c',0,1.4,1.4);K.lamp.position.set(0,CT+.42,-.2);g.add(K.lamp); K.tin=group(KS); K.metal=[];
  K.sheet=group(K.tin);box(.62,.02,.42,'#8b98a2',0,.012,0,K.sheet);for(const q of[-1,1]){box(.62,.035,.015,'#aab6c0',0,.028,q*.21,K.sheet);box(.015,.035,.42,'#aab6c0',q*.31,.028,0,K.sheet)}
  K.round=group(K.tin);add(new THREE.CylinderGeometry(.245,.225,.13,26,1,true),dbl('#8b98a2'),0,.065,0,K.round);cyl(.225,.225,.01,'#59636b',0,.008,0,K.round,24);K.cake=add(new THREE.CylinderGeometry(.232,.222,.10,26),new THREE.MeshLambertMaterial({color:'#fff0c4'}),0,.06,0,K.round);
  K.food=Array.from({length:14},()=>add(DROP,PAINT,0,0,0,K.tin)); return K})();
function setOven(K,[a]){a.len=8; K.round.visible=!!a.cake;K.sheet.visible=!a.cake; const n=a.on||[]; K.items=n.map(([s,i,x,z,q,y=0])=>{const [p,d]=s.split('>').map(x=>piece(x));return {p,d:d||p,i,x,z,q,y}})}
function runOven(K,[{a,e,on}],t,H){const X=K.x, inn=span(e,.7,1.5), out=span(e,6.3,7.2), open=max(1-span(e,1.7,2.2),span(e,5.7,6.2)), hot=span(e,1.9,2.8)*(1-span(e,6.6,7.6)), done=span(e,2.6,5.4), k=inn*(1-out); K.door.rotation.x=1.45*open;
  K.tin.visible=true; K.tin.position.set(X,CT+.135+(1-k)*.17,-.27+(1-k)*.47); const g=.65+.12*sin(t*9); K.lamp.intensity=hot*2.4*g; K.back.material.color.copy(C('#3a1a10')).lerp(C('#f07a22'),hot*g);K.bottom.material.color.copy(C('#4a2212')).lerp(C('#e06a1c'),hot*g); K.dial.rotation.z=-2.2*span(e,2.1,2.6)+2.2*clamp((e-2.6)/3.1);
  if(a.cake){K.cake.material.color.copy(C(a.cake[0])).lerp(C(a.cake[1]),done);K.cake.scale.y=.6+.55*done;K.cake.position.y=.012+.05*K.cake.scale.y}
  K.food.forEach((m,j)=>{const o=K.items[j];m.visible=!!o;if(!o)return;const f=done>.35+(j%5)*.09?o.d:o.p;m.geometry=f.geo(o.i);m.material=PAINT;m.scale.setScalar(f.s*o.q);m.position.set(o.x,(a.cake?.115:.03)+o.y,o.z);m.rotation.y=j*.9*(o.q<.95||K.items.length>5?1:0)});
  if(!on)return; const w=a.cake?.27:.33, L=K.tin.position.clone().add(V(-w,.05,.10)), R=K.tin.position.clone().add(V(w,.05,.10)), both=during(e,.15,1.7)+during(e,6.15,7.9,.25); H.L.lerp(L,min(1,both));H.R.lerp(R,min(1,both));
  const dr=V(X+.10,CT+.055+.44*cos(1.45*open),.10+.44*sin(1.45*open)), sh1=during(e,1.65,2.45,.2)+during(e,5.45,6.25,.2); H.R.lerp(dr.add(V(0,.05,.08)),min(1,sh1)); const kn=during(e,2.45,3.0,.2);H.R.lerp(V(X+.33,CT+.62,.17),kn)}

/* ---------- the steamer ---------- */
const STEAM=(()=>{const g=group(KS), K={g,flames:burner(g),floor:CT+.34,top:CT+.52,slots:[],R:.30}, v=group(g);v.position.set(0,CT+.13,-.06); add(new THREE.CylinderGeometry(.46,.42,.16,28,1,true),dbl('#8b98a2'),0,.08,0,v);for(const q of[-1,1])box(.12,.03,.14,'#59636b',q*.51,.11,0,v);
  add(new THREE.CylinderGeometry(.44,.44,.17,28,1,true),dbl('#c99a5e'),0,.245,0,v);for(const y of[.175,.315])add(new THREE.TorusGeometry(.445,.016,6,30),'#8d5734',0,y,0,v).rotation.x=PI/2;cyl(.43,.43,.012,'#b98648',0,.175,0,v,28);for(let i=-4;i<=4;i++)box(2*sqrt(.42*.42-(i*.09)**2),.012,.05,'#d9b77a',0,.187,i*.09,v);
  K.lid=group(KS);add(new THREE.SphereGeometry(.47,24,8,0,6.3,0,1.05),dbl('#c99a5e'),0,-.235,0,K.lid);add(new THREE.TorusGeometry(.41,.022,6,28),'#8d5734',0,0,0,K.lid).rotation.x=PI/2;for(let i=0;i<6;i++){const m=add(new THREE.TorusGeometry(.475,.007,4,16,1.7),'#a8783f',0,-.235,0,K.lid);m.rotation.set(0,i*PI/6,.72)} ball(.05,'#8d5734',0,.25,0,K.lid);
  K.cups=Array.from({length:3},()=>{const q=bowlMesh(.15,.11,'#f6ead0',KS,'#b4553b');q.userData.fill=cyl(.138,.12,.02,new THREE.MeshLambertMaterial({color:'#ffffff'}),0,.088,0,q,18);return q}); K.big=bowlMesh(.28,.15,'#f6ead0',KS,'#b4553b');K.big.userData.fill=add(new THREE.SphereGeometry(.262,20,8,0,6.3,0,1.57),new THREE.MeshLambertMaterial({color:'#ffffff'}),0,.115,0,K.big);
  K.pool=Array.from({length:12},()=>add(DROP,PAINT,0,0,0,KS)); const mist=new THREE.MeshBasicMaterial({color:'#dcebf5'}); K.puff=Array.from({length:90},()=>{const m=ball(.012,mist,0,0,0,KS);m.castShadow=m.receiveShadow=false;return m}); return K})();
function setSteam(K,[a]){a.len=7.6; K.slots=a.food?[{...food(a.food),a,j:0,k:0,at:.4,grip:GRIP}]:[]; if(a.food)deal(K,K.R);else K.on=[]}
function runSteam(K,[{a,e,on}],t,H){const X=K.x; burn(K,t); const Y=CT+.33, shut=span(e,2.4,2.9)*(1-span(e,5.9,6.4)), lift=span(e,1.95,2.4)*(1-span(e,6.4,6.9)), done=span(e,3.0,5.6);
  const rest=V(X+.72,CT+.06,-.38), over=V(X+.10,CT+.86,-.04), seat=V(X,CT+.465+(on?during(e,3.2,5.8)*.012*abs(sin(t*23)):0),-.06); K.lid.visible=true; K.lid.position.copy(rest).lerp(over,lift).lerp(seat,shut); K.lid.rotation.z=-.35*lift*(1-shut);
  K.cups.forEach((q,i)=>q.visible=a.into==='cups'); K.big.visible=a.into==='bowl';
  const put=(q,i,x,z)=>{const u=span(e,.4+i*.42,.85+i*.42);q.position.set(X+x*u-(1-u)*.72,Y+.34*sin(u*PI)*.9+(1-u)*(CT-Y),z*u+(1-u)*(-.1+i*.3)-.06*u);return q};
  if(a.into==='cups')K.cups.forEach((q,i)=>{const w=i*2.094+.5;put(q,i,cos(w)*.19,sin(w)*.19)}); if(a.into==='bowl')put(K.big,.6,0,0);
  if(a.into){for(const q of a.into==='cups'?K.cups:[K.big]){const f=q.userData.fill;f.material.color.copy(C(a.color[0])).lerp(C(a.color[1]),done);if(q===K.big)f.scale.y=.05+.28*done} if(on){const q=a.into==='cups'?K.cups[clamp(floor((e-.4)/.42),0,2)]:K.big, i=during(e,.05,1.95); H.L.lerp(q.position.clone().add(V(-(a.into==='cups'?.15:.26),.08,.08)),i);if(a.into==='bowl')H.R.lerp(q.position.clone().add(V(.26,.08,.08)),i)}}
  K.pool.forEach((m,n)=>{const p=K.on[n];m.visible=false;if(!p||e<p.s.at+1.0+p.j*.04)return;m.visible=true;const f=p.s.st[done>.5?p.s.st.length-1:0];m.geometry=f.geo(p.j);m.material=PAINT;m.scale.setScalar(f.s);m.position.set(X+p.x,Y+.004+(p.i%2)*.02,-.06+p.z);m.rotation.y=p.i*1.9}); K.slots.forEach(s=>pourIn(K,s,e,on,H,t));
  const puffing=on&&e>2.9&&e<7.0; K.puff.forEach((m,n)=>{const w=t*.75+n*.381,u=w%1,s=sin((floor(w)*7+n)*12.9)*43.7,h=s-floor(s),q=h*6.283+n,opened=e>6; m.visible=puffing&&(opened||n%2>0);if(!m.visible)return;const r=opened?.32*sqrt(h):.43+.06*u;m.scale.setScalar((.5+.9*(n%3)/2)*min(1,(1-u)*3));m.position.set(X+cos(q)*r+.05*sin(u*7+n),CT+.44+(opened?.80:.55)*u,-.06+sin(q)*r)});
  if(on)H.R.lerp(K.lid.position.clone().add(V(.02,.36,.05)),during(e,1.6,3.0)+during(e,5.6,7.1))}

/* ---------- which appliance a step needs, and the order along the counter ---------- */
const KIT={fry:[FRY,setFry,runFry],mix:[MIX,setMix,runMix],shape:[DO,setDough,runDough],roll:[DO,setDough,runDough],pin:[DO,setDough,runDough],blend:[BLEND,setBlend,runBlend],bake:[OVEN,setOven,runOven],steam:[STEAM,setSteam,runSteam]};
const STOVES=[POT,PAN], ALL=[...STOVES,FRY,MIX,DO,BLEND,OVEN,STEAM], stoveOf=a=>a.in==='pan'?PAN:POT, kitOf=a=>KIT[a.do]||(['boil','stir','grill'].includes(a.do)?[stoveOf(a),setStove,runStove]:null);
const loose=[...bowls.flat(),...fall,stream,jug,spat,whisk,turner,skim,tray,dish,...dust,...fizz,...lumps,...ALL.flatMap(K=>[...(K.pool||[]),...(K.items||[])]),PAN.log,DO.one,DO.log,DO.knife,DO.pin,...DO.out,...DO.held,...DO.slices,...DO.strips,BLEND.jar,BLEND.lid,OVEN.tin,STEAM.lid,STEAM.big,...STEAM.cups,...STEAM.puff];
let use=[];
const soundCue={step:-1,ding:false,cut:-1,lastE:-1};
function cueSound(a,c,e){
  const sfx=kit.sound;
  if(!sfx||sfx.silent)return;
  if(!a){sfx.stopCook();soundCue.step=-1;return}
  if(c!==soundCue.step||e<soundCue.lastE-.2){soundCue.step=c;soundCue.ding=false;soundCue.cut=-1}
  soundCue.lastE=e;
  const d=a.do;
  if(d==='boil')sfx.cook('boil');
  else if(d==='stir')sfx.cook('stove');
  else if(d==='grill')sfx.cook('grill');
  else if(d==='fry'){if(e>=.8&&e<7.8)sfx.cook('fry');else sfx.stopCook()}
  else if(d==='steam'){if(e>=2.4&&e<7.1)sfx.cook('steam');else sfx.stopCook()}
  else if(d==='mix')sfx.cook('mix');
  else if(d==='shape')sfx.cook('dough');
  else if(d==='roll'){
    if(e>=5.4&&e<=7.4){sfx.stopCook();const k=floor(clamp((e-5.4)/1.9)*7);if(k>soundCue.cut){soundCue.cut=k;sfx.chop()}}
    else if(e>=.2&&e<5.4)sfx.cook('dough');
    else sfx.stopCook();
  }else if(d==='pin'){
    if(e>=4.9&&e<=7.0){sfx.stopCook();const k=floor(clamp((e-4.9)/2.0)*7);if(k>soundCue.cut){soundCue.cut=k;sfx.chop()}}
    else if(e>=.3&&e<4.9)sfx.cook('dough');
    else sfx.stopCook();
  }else if(d==='blend'){if(e>=a.on&&e<=a.off)sfx.cook('blend');else sfx.stopCook()}
  else if(d==='bake'){
    if(e>=1.9&&e<5.7)sfx.cook('oven');
    else {sfx.stopCook();if(e>=5.7&&!soundCue.ding){soundCue.ding=true;sfx.ding()}}
  }else sfx.stopCook();
}
return {
  // works out where each step happens and how long it takes. returns {at:[x of each step], len:[seconds]}
  set(acts,o={}){
    ALL.forEach(K=>K.g.visible=false); use=[]; const places=[], at=acts.map(a=>{const k=kitOf(a), id=k?k[0]:a.do; let i=places.indexOf(id); if(i<0)i=places.push(id)-1; if(k){let u=use.find(u=>u.K===id);if(!u)use.push(u={K:id,set:k[1],run:k[2],acts:[],i});u.acts.push(a)} return i}), X=i=>(i-(places.length-1)/2)*1.55;
    const made={}; acts.forEach((a,j)=>{a.idx=j; a.late={}; a.gone={}; a.after=['steam','blend'].includes(acts[j-1]?.do);
      const uses=(a.do==='grill'?(a.on||[]).map(o=>o[0]):[...(a.add||[]),...(a.has||[]),...(a.food?[a.food]:[])]).filter(s=>s[0]!=='#').flatMap(s=>s.split('>')).map(s=>/^[a-z_]*/.exec(s)[0]).filter(Boolean);
      for(const n of new Set(uses)){const b=made[n]; if(b&&kitOf(b)?.[0]!==kitOf(a)?.[0]){a.late[n]=true;b.gone[n]=j} made[n]=a}});
    use.forEach((u,n)=>{u.K.g.visible=true;u.K.x=u.K.g.position.x=X(u.i);u.K.bowls=bowls[n%2];u.K.greasy=o.oil;u.K.taken=false;u.set(u.K,u.acts)});
    return {at:at.map(X),len:acts.map(a=>a.len)}},
  // draws every appliance as it is at second e of step c. H.R and H.L are the paws, and are moved to where the work is
  run(acts,c,t,e,H){step=c; loose.forEach(m=>m.visible=false); BLEND.taken=c>=0&&acts[c].do==='plate'&&acts[c].from==='jar'&&use.some(u=>u.K===BLEND);
    use.slice().reverse().forEach((u,i,A)=>u.run(u.K,u.acts.map(a=>{const j=acts.indexOf(a);return {a,len:a.len,on:j===c,e:j===c?e:j<c?99:-1}}),t,H,i?A[i-1].K.slots.some(s=>s.tray)?A[i-1].K:null:null));
    cueSound(c>=0?acts[c]:null,c,e)},
  place:a=>kitOf(a)?.[0], hot:a=>a.do==='bake'?'oven':['boil','stir','grill','fry','steam'].includes(a.do),
  steam:(a,e)=>{const K=kitOf(a)?.[0];return !K||!['boil','stir','grill','fry','steam','bake'].includes(a.do)||(a.do==='bake'&&e<5.8)?null:{x:K.x,y:a.do==='steam'?CT+.5:a.do==='bake'?CT+.3:K===FRY?FY+.1:(K.surf||CT+.2)+.06}},
  jar:BLEND.jar, jug, piece,
  // the seconds of a step worth keeping as a still, in the order they happen. data/shots.txt says which one goes with which line of a recipe
  moments(a,len){const end=len-(a.top?1.1:0), adds=Array.from({length:(a.jug?1:0)+(a.add||[]).length},(_,k)=>2.5+1.9*k);
    return {cut:a.flour?[2,3.6]:[.245*len,.70*len], plate:[.21*len,.9*len], blend:[...adds,(a.on+a.off)/2], grill:a.roll?[2.5,5.4]:[a.batter?2.9:2.7,len-.9], fry:[3.7,len-.9], bake:[1.1,4.6,7], steam:[1.6,4,6.9],
      shape:[.6*len], pin:[.32*len,.8*len], roll:[2.95,.86*len]}[a.do]||[...adds,adds.length?end-.65:len-.1,...(a.top?[len-.6]:[])]}}
}
