"""손님 여덟 명과 곰 주인장, 숟가락과 포크와 젓가락을 만드는 코드. 결과는 .blend 하나로 저장된다.

서 있는 손님:  Blender -b --factory-startup --python design/blender/characters.py -- person_4 OUT.blend
앉은 손님:    SEAT=1 Blender -b --factory-startup --python design/blender/characters.py -- person_4 SEATED.blend
게임용으로:   Blender -b --factory-startup --python design/blender/lighten.py -- SEATED.blend design/blender/guest_4.blend
              그다음 export.py로 .glb를 내보낸다. (Blender = /Applications/Blender.app/Contents/MacOS/Blender)
"""
import bpy, bmesh, sys, math
from mathutils import Vector, Matrix
which, out = sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
P=lambda p: Vector((p[0],-p[2],p[1]))
_m={}
def mat(h):
    if h not in _m:
        f=lambda v:(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4)
        c=[f(int(h[i:i+2],16)/255) for i in(1,3,5)]
        m=bpy.data.materials.new(h); m.use_nodes=True; b=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value=(*c,1); b.inputs["Roughness"].default_value=1; m.diffuse_color=(*c,1); _m[h]=m
    return _m[h]
def ell(c,r,rot=(0,0,0)): return ("e",c,r if isinstance(r,(tuple,list)) else (r,r,r),rot)
def path(pts,rad):
    """round tube through the points; rad gives the thickness at each point"""
    o=[]; v=[Vector(p) for p in pts]; n=len(v)
    for i in range(n-1):
        a,b,c,d=v[max(i-1,0)],v[i],v[i+1],v[min(i+2,n-1)]; k=max(3,int((c-b).length/(min(rad[i],rad[i+1])*.3)))
        for j in range(k+(i==n-2)):
            t=j/k; q=.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3); o.append(("s",tuple(q),rad[i]+(rad[i+1]-rad[i])*t))
    return o
def fill(bm,prims):
    for q in prims:
        if q[0]=="s": bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1,matrix=Matrix.Translation(P(q[1]))@Matrix.Scale(q[2],4))
        else:
            _,c,r,t=q; M=Matrix.Translation(P(c))@Matrix.Rotation(t[1],4,"Z")@Matrix.Rotation(-t[2],4,"Y")@Matrix.Rotation(t[0],4,"X")@Matrix.Diagonal((r[0],r[2],r[1],1))
            if q[0]=="e": bmesh.ops.create_icosphere(bm,subdivisions=4 if max(r)>.3 else 3,radius=1,matrix=M)
            else: bmesh.ops.create_cube(bm,size=2,matrix=M)
def raw(name,prims):
    me=bpy.data.meshes.new(name); bm=bmesh.new(); fill(bm,prims); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
def blob(name,prims,color,voxel=.013,smooth=5,tris=1600,cut=None,pivot=(0,0,0),plain=False):
    """soft clay shape: merge the primitives, cut, smooth, thin out. pivot = the point the part turns around"""
    o=raw(name,prims); k=None
    if not plain:
        r=o.modifiers.new("r","REMESH"); r.mode="VOXEL"; r.voxel_size=voxel
        if cut: k=raw("cut",cut); b=o.modifiers.new("b","BOOLEAN"); b.operation="DIFFERENCE"; b.object=k; b.solver="EXACT"; b.use_self=True; r2=o.modifiers.new("r2","REMESH"); r2.mode="VOXEL"; r2.voxel_size=voxel
        s=o.modifiers.new("s","SMOOTH"); s.factor=.5; s.iterations=smooth
        dg=bpy.context.evaluated_depsgraph_get(); n=sum(len(p.vertices)-2 for p in o.evaluated_get(dg).data.polygons)
        if n>tris: d=o.modifiers.new("d","DECIMATE"); d.ratio=tris/n
        dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=me
        if k: bpy.data.objects.remove(k,do_unlink=True)
    o.data.transform(Matrix.Translation(-P(pivot))); o.location=P(pivot)
    o.data.materials.clear(); o.data.materials.append(mat(color)); o.data.polygons.foreach_set("use_smooth",[True]*len(o.data.polygons)); o.data.update(); return o

SKIN,DARK="#e9c59b","#2b1a1c"
both=lambda f: [q for s in(-1,1) for q in f(s)]
side=lambda s:"RL"[s>0]                     # the character's own right hand is at x<0
PV={}
def part(name,prims,color,pivot=(0,0,0),to=None,**k):
    """one named part; pivot is the joint it turns around, `to` is the part it hangs from"""
    o=blob(name,prims,color,pivot=pivot,**k); o.name=name; PV[name]=pivot
    if to: o.parent=bpy.data.objects[to]; o.location=P(pivot)-P(PV[to])
    return o
def root(name):
    o=bpy.data.objects.new(name,None); bpy.context.scene.collection.objects.link(o); PV[name]=(0,0,0)
def lathe(name,prof,color,pivot,seg=28):
    """turned shape: prof = (radius, height) around the pivot"""
    bm=bmesh.new(); R=[[bm.verts.new(P((r*math.sin(6.28319*i/seg),h,r*math.cos(6.28319*i/seg)))) for i in range(seg)] for r,h in prof]
    for u,v in zip(R,R[1:]+R[:1]):
        for i in range(seg): bm.faces.new((u[i],u[(i+1)%seg],v[(i+1)%seg],v[i]))
    return finish(name,bm,color,pivot)
def finish(name,bm,color,pivot):
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat(color)); me.polygons.foreach_set("use_smooth",[True]*len(me.polygons))
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.location=P(pivot); return o
smooth=lambda v:(lambda c:c*c*(3-2*c))(min(1,max(0,v)))
def rig(arms):
    """one skeleton for both arms. every bone points straight up, so in the browser an unposed bone has no rotation"""
    d=bpy.data.armatures.new("rig"); r=bpy.data.objects.new("rig",d); bpy.context.scene.collection.objects.link(r); r.parent=bpy.data.objects[ROOT]
    bpy.context.view_layer.objects.active=r; bpy.ops.object.mode_set(mode="EDIT")
    for s,sh,A in arms:
        n=side(s); x,y,z=sh[0]*s,sh[1],sh[2]
        for b,p,to in(("clav_",(x,y,z),None),("sh_",(x,y,z),None),("arm_",(x,y,z),None),("elbow_",(x,y-A,z),"arm_"),("fore_",(x,y-A,z),"arm_")):
            e=d.edit_bones.new(b+n); e.head=P(p); e.tail=P((p[0],p[1]+.05,p[2])); e.roll=0
            if to: e.parent=d.edit_bones[to+n]
    bpy.ops.object.mode_set(mode="OBJECT"); return r
def arm(s,sh,A,B,rad,stub,sleeve,cuff,hand,skin,rg,seg=22,step=.02,straight=False,plump=False,beta=0):
    """one unbroken sleeve from inside the chest to the wrist, bending softly at the shoulder and the elbow.
    rad = thickness at (chest, shoulder, middle of the upper arm, elbow, middle of the forearm, wrist); sh_ and elbow_ take half of the bend"""
    n=side(s); x,y,z=sh[0]*s,sh[1],sh[2]; W=A+B-hand*.80; rho=min(stub*.7,rad[1]*.75)*(1+beta); phi=math.pi/2-beta; arc=rho*phi; T=rho*math.tan(phi/2); bm=bmesh.new(); dl=bm.verts.layers.deform.verify()
    keys=[(-stub,rad[0]),(0,rad[1]),(A*.5,rad[2]),(A,rad[3]),(A+(W-A)*.5,rad[4]),(W,rad[5])]
    def r_at(u):
        for (a,p),(b,q) in zip(keys,keys[1:]):
            if u<=b: return p+(q-p)*smooth((u-a)/(b-a))
        return keys[-1][1]
    if straight: rho=arc=T=1e-6               # seen through the owner's eyes: no chest to come out of
    def at(u):                                  # middle line: out of the chest, round the shoulder, down the arm
        if straight: return (x,y-u),(0,-1)
        cb,sb=math.cos(beta),math.sin(beta)
        if u<-arc/2: k=T-u-arc/2; return (x-s*cb*k,y+sb*k),(s*cb,-sb)
        if u<arc/2: a=beta+(u+arc/2)/rho; return (x-s*cb*T+s*rho*(math.sin(a)-sb),y+sb*T+rho*(math.cos(a)-cb)),(s*math.cos(a),-math.sin(a))
        return (x,y-T-(u-arc/2)),(0,-1)
    L0,L1=-stub,W-T+arc/2; N=int((L1-L0)/step); rings=[]; bw,be=rad[1]*.85,rad[3]*1.7; G=["clav_","sh_","arm_","elbow_","fore_"]
    for i in range(N+1):
        u=L0+(L1-L0)*i/N; (cx,cy),(tx,ty)=at(u); d=u+(T-arc/2)*max(-1,min(1,2*u/arc)); r=r_at(d); ring=[]   # d = distance down from the shoulder joint
        p=d/bw; k=smooth(p); v=(d-A)/be; w=[1-smooth(1+p),smooth(1+p)-k,k*(1-smooth(1+v)),k*(smooth(1+v)-smooth(v)),k*smooth(v)]
        for j in range(seg):
            a=6.28319*j/seg; q=bm.verts.new(P((cx-ty*r*math.cos(a)-x,cy+tx*r*math.cos(a)-y,r*math.sin(a))))
            for g,h in enumerate(w):
                if h>.0005: q[dl][g]=h
            ring.append(q)
        rings.append(ring)
    for a,b in zip(rings,rings[1:]):
        for j in range(seg): bm.faces.new((a[j],a[(j+1)%seg],b[(j+1)%seg],b[j]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])
    o=finish("sleeve_"+n,bm,sleeve,(x,y,z)); [o.vertex_groups.new(name=g+n) for g in G]; o.parent=rg; m=o.modifiers.new("rig","ARMATURE"); m.object=rg
    rw,h=rad[5],hand*.27; ring=[(rw*.8,-h),(rw*1.04,-h),(rw*1.15,-h*.55),(rw*1.15,h*.55),(rw*1.04,h),(rw*.8,h)]
    if plump: h=hand*.30*plump; ring=[(rw*.97+h*1.05/plump*math.cos(a),h*math.sin(a)) for a in(6.28319*i/14 for i in range(14))]
    c=lathe("cuff_"+n,ring,cuff,(x,y-W,z))
    k=blob("hand_"+n,[ell((x,y-A-B,z),hand)],skin,pivot=(x,y-A-B,z),plain=True); k.name="hand_"+n
    for o in(c,k): o.parent=rg; o.parent_type="BONE"; o.parent_bone="fore_"+n
    bpy.context.view_layer.update(); c.matrix_world=Matrix.Translation(P((x,y-W,z))); k.matrix_world=Matrix.Translation(P((x,y-A-B,z)))

def bear_arms(straight=False):
    SH=(.40,1.43,-.01); rg=rig([(s,SH,.38) for s in(-1,1)])
    for s in(-1,1): arm(s,SH,.38,.42,(.180,.172,.208,.228,.228,.172) if straight else (.150,.190,.210,.220,.218,.172),.50 if straight else .30,"#4d5f55","#e8d5ab",.182,"#7c5a45",rg,seg=28 if straight else 36,straight=straight,plump=True,beta=.80)
def hang(o,name,pivot,to):
    o.name=name; PV[name]=pivot; o.parent=bpy.data.objects[to]; o.location=P(pivot)-P(PV[to]); return o
def around(ob):
    """distance from the middle axis to the surface of a part, in direction a (0 = front) at height y"""
    from mathutils.bvhtree import BVHTree
    bm=bmesh.new(); bm.from_mesh(ob.data); bm.transform(Matrix.Translation(P(PV[ob.name]))); tree=BVHTree.FromBMesh(bm); bm.free()
    def r(a,y):
        d=Vector((math.sin(a),0,math.cos(a))); q=tree.ray_cast(P((d.x*3,y,d.z*3)),P((-d.x,0,-d.z))); return 3-q[3] if q[0] else .05
    return r
def cloth(bm,at,half,y0,y1,nu,nv,thick=.02):
    """piece of cloth cut to a width (half = half its angle at a height) and laid at distance `at`; its edge is rounded"""
    F=[[bm.verts.new(P(at(half(y)*(2*i/nu-1),y,thick*(.25 if i in(0,nu) or j in(0,nv) else 1)))) for i in range(nu+1)] for j,y in((j,y0+(y1-y0)*j/nv) for j in range(nv+1))]
    B=[[bm.verts.new(P(at(half(y)*(2*i/nu-1),y,-.012))) for i in range(nu+1)] for y in(y0+(y1-y0)*j/nv for j in range(nv+1))]
    for g in(F,B):
        for j in range(nv):
            for i in range(nu): bm.faces.new((g[j][i],g[j][i+1],g[j+1][i+1],g[j+1][i]))
    rim=lambda g:[*g[0],*[r[-1] for r in g[1:]],*g[-1][-2::-1],*[r[0] for r in g[-2:0:-1]]]; a,b=rim(F),rim(B)
    for i in range(len(a)): k=(i+1)%len(a); bm.faces.new((a[i],a[k],b[k],b[i]))
def bear_clothes():
    """trousers and an apron, each its own part so they can be swapped later"""
    PIV=(0,.45,0); blue,blueL,linen,linenD,brick="#46506e","#5d6888","#e8d5ab","#cfae78","#b4553b"; r=around(bpy.data.objects["body"]); egg=lambda y,k=0:(math.sqrt(max(0,1-((y-1)/.744)**2)))
    # trousers: the seat follows the round tummy, each leg hangs from its own hip
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=4,radius=1,matrix=Matrix.Translation(P((0,1.0,0)))@Matrix.Diagonal((.634,.510,.758,1)))
    bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],plane_co=P((0,.86,0)),plane_no=(0,0,1),clear_outer=True); bm.transform(Matrix.Translation(-P(PIV))); hang(finish("pants",bm,blue,PIV),"pants",PIV,"body")
    for s in(-1,1):
        n=side(s); piv=PV["leg_"+n]; hang(lathe("t",[(.05,.10),(.15,.09),(.212,.02),(.226,-.09),(.216,-.20),(.200,-.30),(.17,-.30)],blue,piv,32),"pants_leg_"+n,piv,"leg_"+n)
        hang(lathe("t",[(.193+.036*math.cos(a),-.295+.040*math.sin(a)) for a in(6.28319*i/12 for i in range(12))],blueL,piv,32),"pants_hem_"+n,piv,"leg_"+n)
    # ribbed hem of the jumper, over the trousers
    bm=bmesh.new(); N=72; y=.845; k=egg(y); R=[[bm.verts.new(P(((.612*k+.034*math.cos(b))*math.sin(a),y-.45+.046*math.sin(b),(.490*k+.034*math.cos(b))*math.cos(a)))) for b in(6.28319*q/12 for q in range(12))] for a in(6.28319*i/N for i in range(N))]
    for u,v in zip(R,R[1:]+R[:1]):
        for q in range(12): bm.faces.new((u[q],u[(q+1)%12],v[(q+1)%12],v[q]))
    hang(finish("hem",bm,"#435449",PIV),"hem",PIV,"body")
    # apron: hangs straight down from the widest place, with two or three soft folds
    from functools import lru_cache
    wide=lru_cache(None)(lambda a:max(r(a,.94+.02*i) for i in range(6)))
    def lay(off,fold=.013):
        def at(a,y,t):
            d=r(a,y)
            if y<1.0: d=d+(wide(a)-d)*.62
            q=d+off+t+fold*math.cos(a*7.5)*smooth((.92-y)/.36); return (q*math.sin(a),y-.45,q*math.cos(a))
        return at
    W,T,H=1.13,1.475,.46
    skirt=lambda y:1.10*(1-.62*(1-min(1,(y-H)/.26))**2.6); bib=lambda y:(.74-.17*(y-W)/(T-W))*(1-.42*max(0,(y-T+.11)/.11)**2.6)
    bm=bmesh.new(); cloth(bm,lay(.012),skirt,H,W,44,26); cloth(bm,lay(.012),bib,W-.03,T,22,14); hang(finish("apron",bm,linen,PIV),"apron",PIV,"body")
    bm=bmesh.new(); cloth(bm,lay(.036),lambda y:.40*(1-.50*(1-min(1,(y-.67)/.13))**2.4),.67,.89,18,12); hang(finish("apron_pocket",bm,linen,PIV),"apron_pocket",PIV,"body")
    bm=bmesh.new(); cloth(bm,lay(.050),lambda y:.415,.875,.915,18,3); cloth(bm,lambda a,y,q:lay(.004+.028*smooth((1.24-abs(a))/.12))(a,y,q),lambda y:3.1416,W-.030,W+.030,96,4,.014); hang(finish("apron_tie",bm,linenD,PIV),"apron_tie",PIV,"body")
    on=lambda a,y,o=.010:((r(a,y)+o)*math.sin(a),y,(r(a,y)+o)*math.cos(a)); pi=math.pi
    for s in(-1,1):   # over the shoulder, under the scarf, crossed on the back
        part("strap_"+side(s),path([on(s*.40,1.40,.022),on(s*.43,1.50),on(s*.49,1.60),on(s*.62,1.67,0)],[.031]*4)+path([on(s*(pi-.62),1.67,0),on(s*(pi-.42),1.56),on(s*(pi-.10),1.40),on(-s*(pi-.22),1.26),on(-s*(pi-.42),1.13,.02)],[.031]*5),linenD,PIV,"body",voxel=.010,tris=900,smooth=3)
        part("apron_button_"+side(s),[ell(on(s*.40,1.395,.050),(.032,.032,.018),(0,s*.40,0))],brick,PIV,"body",plain=True)
    b=-(r(pi,W)+.055); part("apron_bow",[*both(lambda s:[ell((s*.115,W+.018,b),(.108,.066,.045),(0,0,s*.28)),*path([(s*.02,W,b),(s*.075,W-.13,b-.012),(s*.115,W-.27,b+.005)],[.030,.036,.040])]),ell((0,W,b-.012),(.046,.048,.045))],linenD,PIV,"body",voxel=.011,tris=1300,smooth=3)
def guest_arms(straight=False):
    SH=(.140,1.030,.045); rg=rig([(s,SH,.235) for s in(-1,1)])
    for s in(-1,1): arm(s,SH,.235,.265,(.072 if straight else .062,.072,.070,.068,.069,.072),.14 if straight else .10,"#5a6f94","#455878",.070,SKIN,rg,seg=18,step=.012,straight=straight)
# ---------- guest, second version ----------
def cat(v,x):
    """smooth curve through the values, x from 0 to len-1"""
    n=len(v); i=min(int(x),n-2); t=x-i; g=lambda k:v[min(max(k,0),n-1)]; a,b,c,d=g(i-1),g(i),g(i+1),g(i+2)
    return .5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)
def sweep(bm,pts,nor,W,T,n=22,seg=12,under=.45):
    """soft flat band through the points: nor = which way its face looks, W / T = half width and thickness along it"""
    p=[Vector(q) for q in pts]; q=[Vector(k) for k in nor]; m=len(p)-1; R=[]
    for i in range(n+1):
        x=m*i/n; c=cat(p,x); t=(cat(p,min(m,x+.02))-cat(p,max(0,x-.02))).normalized(); s=t.cross(cat(q,x)).normalized(); f=s.cross(t); w=max(.002,cat(W,x*(len(W)-1)/m)); h=max(.002,cat(T,x*(len(T)-1)/m))
        R.append([bm.verts.new(P(c+s*w*math.cos(a)+f*h*math.sin(a)*(1 if math.sin(a)>0 else under))) for a in(6.28319*j/seg for j in range(seg))])
    for u,v in zip(R,R[1:]):
        for j in range(seg): bm.faces.new((u[j],u[(j+1)%seg],v[(j+1)%seg],v[j]))
    bm.faces.new(R[0]); bm.faces.new(R[-1][::-1])
def shell(bm,K,n=40,rows=26,close=True):
    """body of cloth: K = (height, half width, half depth, middle z) from top to bottom"""
    R=[]
    for i in range(rows+1):
        x=(len(K)-1)*i/rows; y,a,b,z=[cat([k[j] for k in K],x) for j in range(4)]; R.append([bm.verts.new(P((a*math.sin(t),y,z+b*math.cos(t)))) for t in(6.28319*j/n for j in range(n))])
    for u,v in zip(R,R[1:]):
        for j in range(n): bm.faces.new((u[j],u[(j+1)%n],v[(j+1)%n],v[j]))
    if close: bm.faces.new(R[0]); bm.faces.new(R[-1][::-1])
def band(bm,y,a,b,z,w,h,n=40,seg=10,dy=lambda t:0):
    """rolled edge around an oval: w = how far it stands out, h = half its height"""
    R=[[bm.verts.new(P(((a+w*math.cos(q))*math.sin(t),y+dy(t)+h*math.sin(q),z+(b+w*math.cos(q))*math.cos(t)))) for q in(6.28319*k/seg for k in range(seg))] for t in(6.28319*j/n for j in range(n))]
    for u,v in zip(R,R[1:]+R[:1]):
        for k in range(seg): bm.faces.new((u[k],u[(k+1)%seg],v[(k+1)%seg],v[k]))
def made(name,color,pivot,to,f):
    bm=bmesh.new(); f(bm); bm.transform(Matrix.Translation(-P(pivot))); return hang(finish(name,bm,color,pivot),name,pivot,to)
def guest():
    N=(0,1.08,.04); PV_T=(0,.74,0); H=(0,1.345,.06); y=H[1]
    coat,coatD,coatL,cream,creamD,gold,trou,trouL="#5a6f94","#455878","#6c82a8","#f0e2c0","#d8c194","#ecbc6c","#4c3a44","#65505c"; hairC,hairD="#5a4038","#4a332d"
    # ---- coat: narrow shoulders, falls out softly to the hem
    K=[(1.105,.070,.066,.045),(1.075,.112,.094,.045),(1.040,.150,.116,.044),(.985,.170,.134,.040),(.910,.180,.148,.034),(.830,.197,.170,.026),(.760,.219,.196,.020),(.715,.228,.205,.018),(.700,.214,.190,.018)]
    hang(made_root("top",coat,PV_T,lambda bm:shell(bm,K)),"top",PV_T,ROOT); r=around(bpy.data.objects["top"])
    on=lambda a,h,o=0:((r(a,h)+o)*math.sin(a),h,(r(a,h)+o)*math.cos(a)); lay=lambda o:(lambda a,h,t:on(a,h,o+t)); pi=math.pi
    turn=lambda c,g:(lambda a,h,t:g(a+c,h,t))
    made("top_hem",coatD,PV_T,"top",lambda bm:band(bm,.722,.224,.201,.018,.015,.024))
    made("placket",coatL,PV_T,"top",lambda bm:cloth(bm,turn(.03,lay(.002)),lambda h:.030/r(0,h),.738,1.045,6,18,.010))
    def pocket(bm):
        for s in(-1,1): cloth(bm,turn(s*.66,lay(.002)),lambda h:.052/r(s*.66,h)*(1-.35*max(0,(.785-h)/.03)**2),.755,.850,10,8,.012)
    made("pockets",coat,PV_T,"top",pocket)
    def flap(bm):
        for s in(-1,1): cloth(bm,turn(s*.66,lay(.008)),lambda h:.057/r(s*.66,h),.838,.866,10,4,.012)
    made("pocket_flaps",coatD,PV_T,"top",flap)
    made("belt",coatD,PV_T,"top",lambda bm:cloth(bm,turn(pi-.10,lay(.003)),lambda h:.105/r(pi,h),.878,.918,14,5,.012))   # half belt on the back: the guest is mostly seen from behind
    for i,(a,h) in enumerate(((.03,.985),(.03,.895),(.03,.805),(pi-.52,.898),(pi+.14,.898))): part(f"button_{i}",[ell(on(a,h,.014),(.0185,.0185,.009),(0,a,0))],gold,PV_T,"top",plain=True)
    # ---- scarf: two turns round the neck, one flat tail with stripes and a fringe down the back
    def wrap(bm):
        band(bm,1.096,.116,.110,.046,.056,.036,n=36,seg=12,dy=lambda t:-.012*math.cos(t)); band(bm,1.045,.128,.116,.046,.058,.037,n=36,seg=12,dy=lambda t:.012*math.sin(t+.6)-.012*math.cos(t))
    made("scarf",cream,PV_T,"top",wrap)
    A=.52-pi; tail=[(-.075,1.090,-.080),on(A-.04,1.045,.064),on(A,.985,.030),on(A+.02,.920,.028),on(A+.05,.860,.034)]; tn=[(.2,.8,-.6)]+[(math.sin(A),.12,math.cos(A))]*4
    made("scarf_tail",cream,PV_T,"top",lambda bm:sweep(bm,tail,tn,[.040,.054,.058,.060,.061],[.019]*5,n=20,seg=14,under=.8))
    mid=lambda u:tuple(cat([Vector(q) for q in tail],u))
    def stripes(bm):
        for u in(3.12,3.50): sweep(bm,[mid(u),mid(u+.13),mid(u+.24)],[tn[3]]*3,[.0625]*3,[.0215]*3,n=4,seg=14,under=.9)
    made("scarf_stripes","#c9764f",PV_T,"top",stripes)
    def fringe(bm):
        e=Vector(tail[-1]); sd=Vector((math.cos(A),0,-math.sin(A)))
        for k in range(5): c=e+sd*(k-2)*.0255; sweep(bm,[c+Vector((0,.008,0)),c+Vector((0,-.018,0)),c+Vector((0,-.040,0))+sd*(k-2)*.003],[tn[3]]*3,[.0118,.0125,.009],[.012,.012,.008],n=5,seg=8,under=1)
    made("scarf_fringe",creamD,PV_T,"top",fringe)
    # ---- trousers with a fold at the knee, turned up above socks and laced shoes
    part("bottom",[ell((0,.768,.01),(.158,.082,.135)),*both(lambda s:path([(s*.078,.768,.04),(s*.090,.770,.150),(s*.096,.752,.232),(s*.097,.690,.258),(s*.097,.612,.256)],[.076,.077,.076,.069,.067]))],trou,(0,.765,0),ROOT,voxel=.009,tris=2600,smooth=5)
    B=(0,.765,0)
    def legs(f):
        def g(bm):
            for s in(-1,1): f(bm,s)
        return g
    made("bottom_hem",trouL,B,"bottom",legs(lambda bm,s:[bm.verts.ensure_lookup_table(),off(bm,s*.097,lambda b:band(b,.618,.062,.062,.256,.016,.023,n=24,seg=10))]))
    for s in(-1,1):
        n=side(s); x=s*.097; J=(x,.60,.256)
        hang(made_root("t",cream,J,lambda bm:off(bm,x,lambda b:shell(b,[(.612,.047,.047,.254),(.590,.046,.046,.254),(.560,.047,.048,.256)],n=18,rows=4))),"sock_"+n,J,ROOT)
        part("shoe_"+n,[ell((x,.553,.318),(.060,.036,.066)),ell((x,.556,.262),(.056,.040,.058)),ell((x,.572,.246),(.052,.028,.046))],"#98603f",J,ROOT,voxel=.007,tris=900,smooth=5)
        def sole(b):
            L=[]; 
            for h,k in((.532,.96),(.528,1.03),(.516,1.03),(.511,.97)):
                L.append([b.verts.new(P(((.058+.007*math.cos(t))*k*math.sin(t),h,.293+(.092*k)*math.cos(t)))) for t in(6.28319*j/26 for j in range(26))])
            for u,v in zip(L,L[1:]):
                for j in range(26): b.faces.new((u[j],u[(j+1)%26],v[(j+1)%26],v[j]))
            b.faces.new(L[0]); b.faces.new(L[-1][::-1])
        made("sole_"+n,cream,J,"shoe_"+n,lambda bm:off(bm,x,sole))
        def lace(b):
            for z0,h in((.305,.591),(.330,.586)): sweep(b,[(-.036,h-.016,z0),(0,h+.0015,z0),(.036,h-.016,z0)],[(-.5,.8,.3),(0,.95,.3),(.5,.8,.3)],[.0062]*3,[.006]*3,n=8,seg=8)
        made("lace_"+n,cream,J,"shoe_"+n,lambda bm:off(bm,x,lace))
    # ---- head, and a face painted onto it: every feature follows the skin, only the nose rises a little
    x,y,z=H
    part("head",[ell(H,(.335,.255,.285)),ell((0,y-.065,z+.012),(.318,.20,.272)),*both(lambda s:[ell((s*.335,y-.045,z-.01),(.05,.062,.04))])],SKIN,N,ROOT,tris=5200,smooth=9)
    skin=surface(bpy.data.objects["head"])
    for s in(-1,1):
        n=side(s); paint("eye_"+n,[DARK],skin,(s*.135,y-.055,z+.268),.0215,.0305,"head"); paint("cheek_"+n,["#ea9d80"]+fade(SKIN,"#ea9d80",13),skin,(s*.215,y-.118,z+.222),.052,.033,"head")
    paint("mouth",["#8a4a3a"],skin,(0,y-.143,z+.272),.0235,.0062,"head"); paint("nose",["#dfa17f"]*6+fade(SKIN,"#dfa17f",5),skin,(0,y-.088,z+.286),.0240,.0195,"head",rise=.0100)
    # ---- hair: a cap with a clean hairline, and locks laid over it
    C,RR=(0,1.350,.040),(.360,.318,.322)
    def hp(a,p,o=0): return (C[0]+math.sin(a)*math.sin(p)*(RR[0]+o),C[1]+math.cos(p)*(RR[1]+o),C[2]+math.cos(a)*math.sin(p)*(RR[2]+o))
    hn=lambda a,p:tuple(Vector((math.sin(a)*math.sin(p)/RR[0],math.cos(p)/RR[1],math.cos(a)*math.sin(p)/RR[2])).normalized())
    EDGE=((0,1.00),(.7,1.05),(1.05,1.30),(1.25,1.66),(1.42,1.62),(1.62,1.52),(1.85,1.86),(2.1,2.08),(2.6,2.20),(3.15,2.24))
    def edge(a):
        a=abs(a)
        for (p,q),(u,v) in zip(EDGE,EDGE[1:]):
            if a<=u: return q+(v-q)*smooth((a-p)/(u-p))
        return EDGE[-1][1]
    def cap(bm):
        n=64; rows=20; R=[]
        for i in range(1,rows+1):
            t=i/rows; o=-.040*max(0,(t-.84)/.16)**2.2; R.append([bm.verts.new(P(hp(a,edge(a)*t,o))) for a in(-pi+6.28319*j/n for j in range(n))])
        top=bm.verts.new(P(hp(0,0)))
        for j in range(n): bm.faces.new((top,R[0][j],R[0][(j+1)%n]))
        for u,v in zip(R,R[1:]):
            for j in range(n): bm.faces.new((u[j],v[j],v[(j+1)%n],u[(j+1)%n]))
    def lock(bm,k,W,T,n=20): sweep(bm,[hp(*q) for q in k],[hn(q[0],q[1]) for q in k],W,T,n=n,seg=12)
    def tops(bm):
        cap(bm)
        for a,e,w,b,f in((2.02,1.60,.112,.22,.040),(2.60,1.92,.120,.24,.030),(3.16,1.68,.126,.26,.044),(3.72,1.96,.120,.22,.032),(4.27,1.62,.112,.20,.040)): lock(bm,[(a-b,.06,-.010),(a-b*.45,.52,.014),(a,1.02,.024),(a+b*.22,(1.02+e)/2,.026),(a+b*.30,e,f)],[.045,w*.95,w,w*.74,.016],[.022,.050,.056,.046,.012],n=24)
        for s in(-1,1): lock(bm,[(s*1.28,.18,-.014),(s*1.42,.60,.006),(s*1.47,1.02,.012),(s*1.44,1.30,.012),(s*1.38,1.54,.006)],[.045,.108,.104,.070,.014],[.02,.034,.034,.026,.009])
    made("hair",hairC,N,"head",tops)
    def crown(bm):
        for a,q,w,h in((pi-1.28,1.20,.092,.050),(pi-.62,1.06,.100,.046),(pi+.06,1.30,.106,.048),(pi+.72,1.04,.100,.046),(pi+1.34,1.24,.092,.050)): lock(bm,[(a-.42,.08,-.014),(a-.24,q*.42,.020),(a-.07,q*.80,.042),(a+.06,q,.034+h)],[.040,w,w*.84,.013],[.022,.050,.052,.014],n=18)
    made("hair_top","#71523f",N,"head",crown)
    def front(bm):
        P0=(.40,.20,-.012)
        for k,w,h in(([P0,(-.58,.52,.008),(-.98,.88,.018),(-1.12,1.12,.018),(-1.20,1.33,.010)],.116,.038),
                     ([(.60,.22,-.012),(.92,.56,.006),(1.03,.92,.016),(1.06,1.16,.016),(1.05,1.37,.008)],.112,.038),
                     ([(.48,.22,-.010),(.58,.60,.010),(.64,.92,.022),(.64,1.12,.022),(.58,1.29,.012)],.100,.038),
                     ([P0,(.20,.60,.014),(.18,.92,.026),(.13,1.10,.026),(.04,1.27,.016)],.098,.038),
                     ([P0,(-.24,.54,.014),(-.56,.90,.028),(-.70,1.12,.028),(-.80,1.32,.016)],.112,.040),
                     ([P0,(.00,.56,.020),(-.20,.92,.036),(-.31,1.12,.036),(-.42,1.33,.020)],.108,.042)): lock(bm,k,[.05,w,w*.94,w*.66,.015],[.02,h,h,h*.78,.009],n=24)
        for s in(-1,1): lock(bm,[(s*1.12,.72,-.010),(s*1.20,1.08,.004),(s*1.22,1.42,.008),(s*1.17,1.84,.006)],[.04,.070,.056,.007],[.02,.030,.028,.007],n=16)
    made("hair_front",hairC,N,"head",front)
    def back(bm):
        for i,e in enumerate((2.02,2.26,2.16,2.38,2.22,2.30,2.04)):
            d=i-3; a=pi+d*.40+.05; lock(bm,[(a-.10,1.05,-.024),(a-.04,1.55,-.006),(a,(1.55+e)/2,.012),(a+.07,e,.046)],[.07,.100,.080,.013],[.02,.044,.044,.011],n=16)
    made("hair_back",hairD,N,"head",back)
    guest_arms2()
def made_root(name,color,pivot,f):
    bm=bmesh.new(); f(bm); bm.transform(Matrix.Translation(-P(pivot))); return finish(name,bm,color,pivot)
def off(bm,x,f):
    """draw something around x=0, then move it sideways"""
    b=bmesh.new(); f(b); b.transform(Matrix.Translation(P((x,0,0)))); me=bpy.data.meshes.new("t"); b.to_mesh(me); b.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
def guest_arms2(straight=False):
    SH=(.140,1.030,.045); rg=rig([(s,SH,.235) for s in(-1,1)])
    for s in(-1,1): arm(s,SH,.235,.265,(.062,.064,.063,.063,.063,.057) if straight else (.060,.071,.072,.074,.074,.066),.14 if straight else .10,"#5a6f94","#6c82a8",.070,SKIN,rg,seg=20,step=.012,straight=straight,plump=1.35 if straight else 1.45,beta=.45)
def fade(a,b,n):
    """colours from the middle of a spot out to the skin around it"""
    h=lambda c:[int(c[i:i+2],16) for i in(1,3,5)]; A,B=h(a),h(b); return [b]+["#%02x%02x%02x"%tuple(round(q+(p-q)*k/n) for p,q in zip(A,B)) for k in range(1,n)]
def surface(ob):
    """finds the point of a part's surface under any point, with the soft normal the light sees there"""
    from mathutils.bvhtree import BVHTree
    bm=bmesh.new(); bm.from_mesh(ob.data); bm.transform(Matrix.Translation(P(PV[ob.name]))); bmesh.ops.triangulate(bm,faces=bm.faces); bm.normal_update(); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); tree=BVHTree.FromBMesh(bm)
    from mathutils.interpolate import poly_3d_calc
    def soft(q,i): v=bm.faces[i].verts; w=poly_3d_calc([k.co for k in v],q); return sum((k.normal*a for k,a in zip(v,w)),Vector()).normalized()
    def f(q,d=None):
        if d is None: c,_,i,_=tree.find_nearest(q)
        else: c,_,i,_=tree.ray_cast(q+d*.2,-d)
        return c,soft(c,i)
    return f
def paint(name,cols,skin,at,ra,rb,to,rise=0,lift=.0009,seg=40,arch=0):
    """an oval laid into the surface: same curve and same light as the skin under it. cols go from the middle outwards"""
    C,n=skin(P(at)); u=Vector((0,0,1)).cross(n).normalized(); v=n.cross(u); F=Matrix((u,-n,v)); K=len(cols); rings=max(8,K); bm=bmesh.new(); nor=[]; R=[]
    def vert(a,r):
        q,m=skin(C+u*(ra*r*math.cos(a))+v*(rb*r*math.sin(a)+arch*(1-(r*math.cos(a))**2)),n); bump=rise*(1-r**3)**2-(0 if K==1 else .0014*r**24); w=bm.verts.new(F@(q+m*(lift+bump)-C))
        g=6*rise*r*r*(1-r**3); nor.append(F@(m+(u*math.cos(a)/ra+v*math.sin(a)/rb)*g).normalized()); return w
    mid=vert(0,0); R=[[vert(6.28319*k/seg,i/rings) for k in range(seg)] for i in range(1,rings+1)]
    lay=lambda i:min(K-1,int((i+.5)/rings*K))
    for k in range(seg): bm.faces.new((mid,R[0][k],R[0][(k+1)%seg])).material_index=0
    for i,(a,b) in enumerate(zip(R,R[1:])):
        for k in range(seg): bm.faces.new((a[k],b[k],b[(k+1)%seg],a[(k+1)%seg])).material_index=lay(i+1)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); [me.materials.append(mat(c)) for c in cols]; me.polygons.foreach_set("use_smooth",[True]*len(me.polygons)); me.normals_split_custom_set_from_vertices([tuple(q) for q in nor])
    if me.polygons[0].normal.y>0: raise RuntimeError("inside out: "+name)
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.name=name; o.parent=bpy.data.objects[to]; o.location=C-P(PV[to]); o.rotation_euler=F.transposed().to_euler(); PV[name]=(C.x,C.z,-C.y); return o
pi=math.pi
def shellw(bm,K,wob,n=72,rows=30):
    """like shell, but the cloth can wave: wob(angle, height) scales the width"""
    R=[]
    for i in range(rows+1):
        x=(len(K)-1)*i/rows; y,a,b,z=[cat([k[j] for k in K],x) for j in range(4)]; R.append([bm.verts.new(P((a*wob(t,y)*math.sin(t),y,z+b*wob(t,y)*math.cos(t)))) for t in(6.28319*j/n for j in range(n))])
    for u,v in zip(R,R[1:]):
        for j in range(n): bm.faces.new((u[j],u[(j+1)%n],v[(j+1)%n],v[j]))
    bm.faces.new(R[0]); bm.faces.new(R[-1][::-1])
class Top:
    def __init__(s,K,color,wob=None):
        hang(made_root("top",color,PT,(lambda bm:shellw(bm,K,wob)) if wob else (lambda bm:shell(bm,K))),"top",PT,ROOT); s.r=around(bpy.data.objects["top"])
    def on(s,a,h,o=0): d=s.r(a,h)+o; return (d*math.sin(a),h,d*math.cos(a))
    def lay(s,o,c=0): return lambda a,h,t:s.on(a+c,h,o+t)
    def patch(s,name,color,at,half,y0,y1,o=.002,nu=10,nv=8,thick=.012):
        """cloth sewn on: at = where round the body, half = half its width at a height"""
        made(name,color,PT,"top",lambda bm:[cloth(bm,s.lay(o,c),lambda h,c=c:half(h)/s.r(c,h),y0,y1,nu,nv,thick) for c in at])
    def buttons(s,at,color,r=.0165,o=.013): 
        for i,(a,h) in enumerate(at): part(f"button_{i}",[ell(s.on(a,h,o),(r,r,.009),(0,a,0))],color,PT,"top",plain=True)
    def hem(s,color,y,a,b,z,w=.015,h=.024): made("top_hem",color,PT,"top",lambda bm:band(bm,y,a,b,z,w,h))
def along(E):
    def e(a):
        a=abs((a+pi)%(2*pi)-pi)
        for (p,q),(u,v) in zip(E,E[1:]):
            if a<=u: return q+(v-q)*smooth((a-p)/(u-p))
        return E[-1][1]
    return e
# ---------- body: head about half of the height, narrow body, short thin arms and legs ----------
SOLE=.375
def face(skin,ears=True):
    x,y,z=HD; part("head",[ell((x,y+.012,z),(.300,.268,.280)),ell((0,y-.062,z+.008),(.296,.214,.270)),*(both(lambda s:[ell((s*.298,y-.085,z-.02),(.040,.052,.036))]) if ears else [])],skin,NK,ROOT,tris=5200,smooth=9); f=surface(bpy.data.objects["head"])
    mix=lambda a,b,k:"#%02x%02x%02x"%tuple(round(int(a[i:i+2],16)*(1-k)+int(b[i:i+2],16)*k) for i in(1,3,5)); ch=mix(skin,"#ec7a62",.52); no=mix(skin,"#cf6f52",.36)
    for s in(-1,1):
        n=side(s); paint("eye_"+n,[DARK],f,(s*.124,y-.078,z+.255),.0225,.0325,"head"); paint("cheek_"+n,[ch]+fade(skin,ch,13),f,(s*.196,y-.145,z+.205),.048,.031,"head")
    paint("mouth",["#8a4a3a"],f,(0,y-.172,z+.255),.0235,.0062,"head"); paint("nose",[no]*6+fade(skin,no,5),f,(0,y-.114,z+.274),.0230,.0185,"head",rise=.0100)
def drape(bm,pts,nor,W,T,fold=lambda u,v:0,u0=0,u1=1,n=60,seg=28,grow=0):
    """a strip of cloth: even thickness, soft edges, lengthwise folds. u0..u1 = only that stretch of it"""
    p=[Vector(q) for q in pts]; q=[Vector(k) for k in nor]; m=len(p)-1; R=[]; pw=lambda x,e:math.copysign(abs(x)**e,x)
    for i in range(n+1):
        u=u0+(u1-u0)*i/n; x=m*u; c=cat(p,x); t=(cat(p,min(m,x+.02))-cat(p,max(0,x-.02))).normalized(); s=t.cross(cat(q,x)).normalized(); f=s.cross(t); w=cat(W,x)+grow; r=[]
        for k in range(seg): a=6.28319*k/seg; v=pw(math.cos(a),.75); r.append(bm.verts.new(P(c+s*w*v+f*((T+grow)*pw(math.sin(a),.75)+fold(u,v)))))
        R.append(r)
    for a,b in zip(R,R[1:]):
        for k in range(seg): bm.faces.new((a[k],a[(k+1)%seg],b[(k+1)%seg],b[k]))
    bm.faces.new(R[0]); bm.faces.new(R[-1][::-1])
def wrap(bm,y,a,b,w,h,dy,fat,crease,n=110,seg=32):
    """cloth wound round the neck: not an even ring, with creases running along it"""
    R=[]
    for j in range(n):
        t=6.28319*j/n; r=[]
        for k in range(seg):
            q=6.28319*k/seg; d=fat(t)*(1-sum(z*math.exp(-((math.remainder(q-c(t),6.28319))/.20)**2) for c,z in crease)); r.append(bm.verts.new(P(((a+w*d*math.cos(q))*math.sin(t),y+dy(t)+h*d*math.sin(q),.046+(b+w*d*math.cos(q))*math.cos(t)))))
        R.append(r)
    for u,v in zip(R,R[1:]+R[:1]):
        for k in range(seg): bm.faces.new((u[k],u[(k+1)%seg],v[(k+1)%seg],v[k]))
def scarf(b,c,cd,st):
    """wound round the neck, the loose end thrown over it and hanging down the chest"""
    A=.56
    def rings(bm):
        wrap(bm,1.063,.090,.086,.040,.028,lambda t:.007*math.cos(t+.9),lambda t:1+.05*math.sin(2*t+.6),[(lambda t:.30+.35*math.sin(t+.4),.10)])
        wrap(bm,1.024,.103,.096,.045,.033,lambda t:-.012*math.cos(t-.35),lambda t:1+.07*math.sin(2*t-.5)+.04*math.sin(3*t+1),[(lambda t:.42+.40*math.sin(t-.6),.12),(lambda t:-.42+.30*math.sin(t+1.4),.09)])
    made("scarf",c,PT,"top",rings)
    o=lambda k,y,t=A:((.103+k)*math.sin(t),y,.046+(.096+k)*math.cos(t)); g=.47
    tail=[o(-.006,1.050,A-.05),o(.032,1.045,A-.03),o(.0535,1.020),o(.0500,.990),b.on(g,.958,.024),b.on(g+.01,.925,.0135),b.on(g+.03,.886,.0125),b.on(g+.04,.848,.0150)]
    F=(math.sin(A),0,math.cos(A)); tn=[(F[0]*.5,.85,F[2]*.5),(F[0]*.8,.6,F[2]*.8),(F[0],.05,F[2]),(F[0],-.15,F[2]),(F[0],.10,F[2]),(F[0],.12,F[2]),(F[0],.10,F[2]),(F[0],.05,F[2])]
    W=[.014,.0235,.0310,.0345,.0370,.0395,.0412,.0422]; fold=lambda u,v:.0042*(1-.75*smooth((u-.35)/.6))*math.cos(v*4.4+.5)
    made("scarf_tail",c,PT,"top",lambda bm:drape(bm,tail,tn,W,.0085,fold))
    made("scarf_stripes",st,PT,"top",lambda bm:[drape(bm,tail,tn,W,.0085,fold,u,u+.034,n=6,grow=.0009) for u in(.838,.900)])
    def fr(bm):
        e=Vector(tail[-1]); f=Vector(tn[-1]).normalized(); d=(Vector(tail[-1])-Vector(tail[-2])).normalized(); s=d.cross(f).normalized()
        for k in range(11): v=(k-5)/5; q=e+s*v*.0387+f*fold(1,v); L=.021+.003*math.sin(k*2.4); sweep(bm,[q-d*.006,q+d*L*.5,q+d*L+s*v*.0025],[tuple(f)]*3,[.0040,.0042,.0026],[.0055,.0052,.0032],n=6,seg=8,under=1)
    made("scarf_fringe",cd,PT,"top",fr)
def straps(c):
    """dungaree straps laid on the real surface of shirt and sleeves: bib, over the shoulder, crossed on the back, waist"""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); V=[]; Q=[]
    for o in bpy.data.objects:
        if o.type=="MESH" and (o.name=="top" or o.name.startswith(("arm","sleeve"))):
            e=o.evaluated_get(dg); m=e.to_mesh(); n=len(V); V+=[e.matrix_world@v.co for v in m.vertices]; Q+=[[n+q for q in f.vertices] for f in m.polygons]; e.to_mesh_clear()
    T=BVHTree.FromPolygons(V,Q); Y,Z=.930,.045
    #  sideways, turn round the shoulder (0 front, 90 up, 180 back), lift
    K=[(.060,-14,.013),(.068,14,.010),(.084,38,.007),(.100,62,.005),(.108,90,.005),(.104,116,.005),(.086,142,.007),(.050,166,.009),(.010,188,.010),(-.028,208,.012),(-.050,226,.018)]
    for s in(-1,1):
        p=[];N=48
        for i in range(N+1):
            x,f,l=[cat([q[j] for q in K],(len(K)-1)*i/N) for j in range(3)]; f=math.radians(f); d=Vector((0,math.sin(f),math.cos(f))); h=T.ray_cast(P(Vector((s*x,Y,Z))+d*.5),-P(d),.6)[0]
            l+=.010*(s>0)*smooth((i/N-.60)/.08)*(1-smooth((i/N-.90)/.08)); p.append(Vector((h.x,h.z,-h.y))+d*l)
        for _ in range(5): p=[p[0],*[(a+b*2+c_)/4 for a,b,c_ in zip(p,p[1:],p[2:])],p[-1]]
        nr=[]
        for i in range(N+1):
            f=math.radians(cat([q[1] for q in K],(len(K)-1)*i/N)); x=p[i].x; nr.append(Vector((x*3.2,math.sin(f),math.cos(f))).normalized())
        made("strap_"+side(s),c,PT,"top",lambda bm:sweep(bm,p,nr,[.018]*(N+1),[.009]*(N+1),n=90,seg=10))
def turtleneck(c):
    """one soft ribbed fold"""
    made("collar",c,PT,"top",lambda bm:shellw(bm,[(1.084,.080,.076,.046),(1.090,.104,.100,.046),(1.080,.121,.116,.046),(1.052,.130,.123,.046),(1.020,.136,.128,.046),(1.004,.131,.123,.046),(1.001,.108,.100,.046)],lambda a,y:1+.016*math.cos(a*24),n=240,rows=30))
def flat_collar(c,pts,W,T=.011):
    """turned-down collar, open at the front"""
    N=[(0,.55,.85),(.35,.6,.7),(.8,.6,.2),(.8,.6,-.3),(.4,.65,-.65),(0,.7,-.7)]
    made("collar",c,PT,"top",lambda bm:[sweep(bm,[(s*x,y,z) for x,y,z in pts],[(s*x,y,z) for x,y,z in N],W,[T]*6,n=26,seg=12) for s in(-1,1)])
def stand_collar(c,zc):
    """padded vest: one high collar, the zip runs right up to its edge"""
    made("collar",c,PT,"top",lambda bm:shellw(bm,[(1.086,.086,.081,.046),(1.093,.110,.105,.046),(1.082,.127,.121,.046),(1.052,.138,.131,.046),(1.020,.142,.134,.046),(1.003,.135,.127,.046),(1.000,.112,.104,.046)],lambda a,y:1-.045*math.exp(-(1-math.cos(a))/.0035),n=200,rows=30))
    made("collar_zip",zc,PT,"top",lambda bm:sweep(bm,[(0,.998,.160),(0,1.012,.171),(0,1.030,.174),(0,1.055,.171),(0,1.078,.164),(0,1.090,.150)],[(0,0,1)]*4+[(0,.4,.9),(0,.9,.4)],[.0068]*6,[.006]*6,n=20,seg=8,under=1))
    part("zip_pull",[ell((0,1.050,.182),(.0095,.0150,.0060))],zc,PT,"top",plain=True)
def hood(c):
    k=.80; q=lambda x,y,z:(x*k,1.030+(y-1.055)*k,.045+(z-.045)*k)
    part("hood",[*path([q(*p) for p in((-.120,1.055,.085),(-.150,1.062,-.015),(-.095,1.055,-.110),(0,1.045,-.140),(.095,1.055,-.110),(.150,1.062,-.015),(.120,1.055,.085))],[.030,.038,.046,.050,.046,.038,.030]),ell(q(0,.985,-.140),(.096,.070,.043)),ell(q(0,.930,-.150),(.056,.042,.033))],c,PT,"top",voxel=.009,tris=2400,smooth=6)
def collar_roll(c,rows=((1.060,.088,.084,.042,.030),(1.026,.098,.090,.038,.024))):
    made("collar",c,PT,"top",lambda bm:[band(bm,y,a,b,.046,w,h,n=48,seg=12) for y,a,b,w,h in rows])
def fuse(name,f,color,pivot,to,voxel=.006,smooth=18,tris=3600):
    """several closed shapes melted into one even skin"""
    bm=bmesh.new(); f(bm); o=finish("t",bm,color,(0,0,0)); q=o.modifiers.new("r","REMESH"); q.mode="VOXEL"; q.voxel_size=voxel; s=o.modifiers.new("s","SMOOTH"); s.factor=.5; s.iterations=smooth
    dg=bpy.context.evaluated_depsgraph_get(); n=sum(len(p.vertices)-2 for p in o.evaluated_get(dg).data.polygons)
    if n>tris: d=o.modifiers.new("d","DECIMATE"); d.ratio=tris/n
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=me; me.transform(Matrix.Translation(-P(pivot))); me.materials.clear(); me.materials.append(mat(color)); me.polygons.foreach_set("use_smooth",[True]*len(me.polygons)); return hang(o,name,pivot,to)
def trousers(c,r=1.0,bib=None):
    """one garment from waist to ankle: the outside line runs straight on from hip to foot and only gets slimmer"""
    #   height, half width of the whole, half depth, middle
    K=[(.812,.128,.108,.030),(.780,.137,.113,.028),(.740,.1385,.112,.026),(.710,.1368,.101,.024),(.678,.1325,.086,.022)] if not bib else [(.836,.140,.121,.034),(.845,.1455,.1265,.034),(.815,.1480,.1285,.033),(.775,.1490,.1275,.031),(.735,.1465,.1215,.029),(.705,.1418,.1060,.026),(.678,.1345,.087,.023)]
    #   legs: height, half width, half depth, middle, how far out
    L=[(.725,.066,.090,.024,.0690),(.660,.0640,.0830,.022,.0688),(.600,.0575*(.4+.6*r),.0715*(.4+.6*r),.019,.0698),(.530,.0525*r,.0595*r,.015,.0702),(.460,.0480*r,.0510*r,.012,.0710)]
    def sitting(bm):
        shell(bm,[k for k in K if k[0]>.70]+[(.700,.134 if not bib else .140,.100,.024),(.690,.118,.084,.022)],n=48,rows=24)
        for s in(-1,1): sweep(bm,[(s*.060,.742,.000),(s*.0655,.744,.090),(s*.0700,.741,.165),(s*.0725,.722,.212),(s*.0735,.680,.229),(s*.0735,.640,.229),(s*.0735,.596,.228)],[(0,1,0),(0,1,.05),(0,.95,.35),(0,.70,.70),(0,.25,.97),(0,0,1),(0,0,1)],[.066,.0635,.0600*(.4+.6*r),.0570*(.4+.6*r),.0540*r,.0510*r,.0480*r],[.050,.052,.0530*(.4+.6*r),.0540*(.4+.6*r),.0530*r,.0520*r,.0500*r],n=44,seg=28,under=1)
    def f(bm):
        if SEAT: return sitting(bm)
        shell(bm,K+[(.652,.112,.054,.021)],n=48,rows=24)
        for s in(-1,1):
            b=bmesh.new(); shell(b,[k[:4] for k in L],n=32,rows=24)
            for v in b.verts: y=v.co.z; x=(len(L)-1); y0=[k[0] for k in L]; i=next((i for i in range(len(L)-1) if y>=y0[i+1]),len(L)-2); u=min(1,max(0,(y0[i]-y)/(y0[i]-y0[i+1]))); v.co.x+=s*(L[i][4]*(1-u)+L[i+1][4]*u)
            me=bpy.data.meshes.new("t"); b.to_mesh(me); b.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    fuse("bottom",f,c,BT,ROOT)
def lower(cloth_,turn_,sock,shoe,sole_,lace_,r=1.0,boot=None,hem=True,hips=None):
    X=.070; up=lambda h:SOLE+h
    trousers(cloth_,r,hips)
    if hem: made("bottom_hem",turn_,BT,"bottom",lambda bm:[off(bm,s*X,lambda b:band(b,up(.122),.0485*r,.0485*r,.012,.0135,.022,n=24,seg=10)) for s in(-1,1)])
    for s in(-1,1):
        n=side(s); x=s*X; J=(x,up(.09),.012); K=[(.125,.043,.043,.012),(.095,.042,.042,.012),(.055,.044,.046,.014)] if not boot else [(.150,.046,.046,.012),(.157,.052,.052,.012),(.142,.054,.054,.012),(.095,.050,.051,.014),(.050,.052,.056,.016)]
        hang(made_root("t",boot or sock,J,lambda bm:off(bm,x,lambda b:shell(b,[(up(h),a,c,z) for h,a,c,z in K],n=22,rows=6 if not boot else 14))),"sock_"+n,J,ROOT)
        part("shoe_"+n,[ell((x,up(.044),.092),(.062,.038,.062)),ell((x,up(.050),.040),(.058,.045,.066)),ell((x,up(.058),-.008),(.052,.042,.050))],shoe,J,ROOT,voxel=.007,tris=1000,smooth=5)
        def so(b):
            R=[[b.verts.new(P(((.060+.005*math.cos(t))*k*math.sin(t),up(h),.048+(.110*k)*math.cos(t)))) for t in(6.28319*j/30 for j in range(30))] for h,k in((.027,.96),(.022,1.03),(.006,1.03),(0,.97))]
            for u,v in zip(R,R[1:]):
                for j in range(30): b.faces.new((u[j],u[(j+1)%30],v[(j+1)%30],v[j]))
            b.faces.new(R[0]); b.faces.new(R[-1][::-1])
        made("sole_"+n,sole_,J,"shoe_"+n,lambda bm:off(bm,x,so))
        if lace_: made("lace_"+n,lace_,J,"shoe_"+n,lambda bm:off(bm,x,lambda b:[sweep(b,[(-.034,up(h-.016),z0),(0,up(h+.0015),z0),(.034,up(h-.016),z0)],[(-.5,.8,.3),(0,.95,.3),(.5,.8,.3)],[.0062]*3,[.006]*3,n=8,seg=8) for z0,h in((.066,.089),(.094,.082))]))
UP,LO,SHO=.150,.168,(.104,.985,.045)
def sleeves(c,cuff,skin,fat=1.0,roll=1.35):
    rg=rig([(s,SHO,UP) for s in(-1,1)])
    for s in(-1,1): arm(s,SHO,UP,LO,(.046,.054,.053*fat,.053*fat,.053*fat,.048),.08,c,cuff,.059,skin,rg,seg=20,step=.010,plump=roll,beta=.45)
# ---------- hair: one combed surface; every clump has its own length, notch and lift ----------
HC,HR=(0,1.358,.040),(.328,.332,.326)
def hq(a,s,o=0):
    """a = way round the head (0 = front), s = way down (0 crown, 1 widest place, then .5 metres of height for every 1), o = away from the head"""
    p=min(s,1)*pi/2; k=math.sin(p); return (HC[0]+math.sin(a)*k*(HR[0]+o),HC[1]+math.cos(p)*(HR[1]+o)-max(0,s-1)*.5,HC[2]+math.cos(a)*k*(HR[2]+o))
def hm(a,s): p=min(s,1)*pi/2; return tuple(Vector((math.sin(a)*math.sin(p)/HR[0],math.cos(p)/HR[1],math.cos(a)*math.sin(p)/HR[2])).normalized())
def strand(bm,k,W,T,n=26,seg=14): sweep(bm,[hq(*q) for q in k],[hm(q[0],q[1]) for q in k],W,T,n=n,seg=seg)
def sym(half,mids=()): return sorted([*mids,*half,*[(-b,-a,*r) for a,b,*r in half]])
def mane(bm,C,D=.012,skew=.6,F=lambda a,s,e:0,sw=lambda a,s:0,thick=.032,rows=40,per=30,fine=0,top=0,mn=7):
    """C = clumps (from angle, to angle, length, notch between tips, lift)"""
    cols=[]
    for b0,b1,e,T,l in C:
        m=max(mn,int((b1-b0)*per)); sk=skew if (b0+b1)/2>0 else 1-skew
        for j in range(m): u=j/m; w=u/sk if u<sk else (1-u)/(1-sk); an=b0+(b1-b0)*u; cols.append((an,(4*u*(1-u))**.6,(e(an) if callable(e) else e)-T*(1-smooth(w)),l))
    R=[]
    for i in range(1,rows+6):
        r=[]
        for a,q,e,l in cols:
            if i<=rows: t=1-(1-i/rows)**1.15; s=e*t; o=-thick*.45*max(0,(t-.95)/.05)**2
            elif i==rows+1: s,o=e+.012,-thick*.62
            else: s,o=e*(1-.045*(i-rows-1)**1.4),-thick
            g=smooth((s-.18)/.75); r.append(bm.verts.new(P(hq(a+sw(a,s),max(.02,s),o+(D*(q-1)+l)*g+fine*math.cos(a*46)*g+F(a,s,e)))))
        R.append(r)
    n=len(cols); c=bm.verts.new(P(hq(0,0,top+F(0,0,1))))
    for j in range(n): bm.faces.new((c,R[0][j],R[0][(j+1)%n]))
    for u,v in zip(R,R[1:]):
        for j in range(n): bm.faces.new((u[j],v[j],v[(j+1)%n],u[(j+1)%n]))
bump=lambda s,m,w:math.exp(-((s-m)/w)**2)
def knot(bm,c,R,k=5,tw=2.6,deep=.12,n=80,rows=26):
    """a bun: hair wound round itself"""
    G=[[bm.verts.new(P((c[0]+R[0]*q*math.sin(t)*math.sin(f),c[1]+R[1]*q*math.cos(f),c[2]+R[2]*q*math.cos(t)*math.sin(f)))) for t in(6.28319*j/n for j in range(n)) for q in(1-deep*math.sin(f)**.5*(1-abs(math.sin((t*k+f*tw*k)/2))**.55),)] for f in(pi*(i+.5)/rows for i in range(rows))]
    for u,v in zip(G,G[1:]):
        for j in range(n): bm.faces.new((u[j],v[j],v[(j+1)%n],u[(j+1)%n]))
    bm.faces.new(G[0]); bm.faces.new(G[-1][::-1])
def hat_beanie(c,d):
    """fisherman's beanie: close to the head, one wide turned-up edge"""
    e=lambda a:.84-.12*math.cos(a); C=[(-pi+2*pi*i/40,-pi+2*pi*(i+1)/40,lambda a:e(a),0,0) for i in range(40)]
    made("hat",c,NK,"head",lambda bm:mane(bm,C,D=.0075,per=1,mn=5,rows=22,thick=.02,F=lambda a,s,q:.020+.014*math.cos(min(1,s)*pi/2)**.7))
    def brim(bm):
        n=240; R=[]
        for j in range(n):
            a=6.28319*j/n; rib=.0045*abs(math.sin(a*20))**.6; R.append([bm.verts.new(P(hq(a,e(a)-.040+.105*math.sin(q),.030-.010*math.sin(q)+(.017+rib*(math.cos(q)>0))*math.copysign(abs(math.cos(q))**.6,math.cos(q))))) for q in(6.28319*k/16 for k in range(16))])
        for u,v in zip(R,R[1:]+R[:1]):
            for k in range(16): bm.faces.new((u[k],u[(k+1)%16],v[(k+1)%16],v[k]))
    made("hat_brim",d,NK,"head",brim)
def settle():
    """upper body a little shorter and softer towards the hem, so the legs get their share of the height"""
    bpy.context.view_layer.update(); Y0,k=.97,.84; f=lambda y:y if y>Y0 else Y0-(Y0-y)*k; g=lambda y:1-.075*smooth((1.0-y)/.09)+.030*smooth((.86-y)/.15)
    for o in bpy.data.objects:
        n=o.name
        if o.type!="MESH" or n in("dungarees","bottom","bottom_hem","head") or n.startswith(("arm","sleeve","cuff","hand","hair","hat","sock","shoe","sole","lace","eye","cheek","mouth","nose","brow","braid","tie","bun")): continue
        q=o
        while q and q.name not in("top","skirt"): q=q.parent
        if not q: continue
        M=o.matrix_world.copy(); I=M.inverted(); W=[M@v.co for v in o.data.vertices]; rigid=n.startswith(("button","zip_pull","scarf_knot"))
        if rigid: c=sum(W,Vector())/len(W); y=f(c.z); d=Vector((c.x*(g(y)-1),(c.y+.03)*(g(y)-1),y-c.z))
        for v,w in zip(o.data.vertices,W):
            if rigid: v.co=I@(w+d)
            else: y=f(w.z); v.co=I@Vector((w.x*g(y),-.03+(w.y+.03)*g(y),y))
        o.data.update(); SETTLED.append(n)
SETTLED=[]
import os; SEAT=os.environ.get("SEAT")=="1"
def sit_down():
    """seated: feet hang in front of the stool, the hem spreads on the seat and lies over the lap"""
    dy,dz=.140,.216
    for n in("sock_L","sock_R","shoe_L","shoe_R"): bpy.data.objects[n].location+=P((0,dy,dz))
    h=bpy.data.objects.get("bottom_hem")
    if h:
        for v in h.data.vertices: v.co+=P((0,dy,dz))
    bpy.context.view_layer.update(); Y1,LAP,CUSH=.832,.804,.698
    def low(names): z=[(o.matrix_world@v.co).z for n in names if (o:=bpy.data.objects.get(n)) for v in o.data.vertices]; return min(z) if z else 9
    ht=low(("top","top_hem")); hs=low(("skirt",))
    from mathutils.bvhtree import BVHTree
    bt=bpy.data.objects["bottom"]; legs=BVHTree.FromPolygons([bt.matrix_world@v.co for v in bt.data.vertices],[tuple(p.vertices) for p in bt.data.polygons])
    def rest(w,o,f):                            # cloth lies on the thighs, never inside them
        if f<=0: return w
        h=max((c[0].z for d in(0,-.012,.012) if (c:=legs.ray_cast(Vector((w.x+d,w.y,1.0)),Vector((0,0,-1))))[0]),default=-9)
        return Vector((w.x,w.y,max(w.z,h+o))) if w.z>h-.075 else w
    for n in SETTLED:
        o=bpy.data.objects[n]; hem=hs if n=="skirt" else ht; lift=.009 if n in("top","skirt") else .013; long_=hem<.69; c=max(0,(.245-.175)/(Y1-hem)) if long_ else .10; M=o.matrix_world.copy(); I=M.inverted(); rigid=n.startswith("button")
        def g(w):
            x,y,z=w.x,w.z,-w.y; s=Y1-y
            if s<=0: return w
            f=smooth((z-.02)/.09)*(1-.75*smooth((abs(x)-.115)/.06)); q=smooth(s/.03)
            yb=y if hem>=CUSH else Y1-s*(Y1-CUSH)/(Y1-hem); yf=Y1-s*(Y1-LAP)/(Y1-hem)
            z2=z+f*c*s; drop=.050*smooth((z2-.165)/.085)*f if long_ else 0   # the cloth falls over the knees
            return rest(Vector((x*(1+(.05*s/(Y1-hem) if long_ else 0)),-z2,yb+(yf-yb)*f-drop)),lift,f if long_ and n!="skirt" else 0)
        W=[M@v.co for v in o.data.vertices]
        if rigid: m=sum(W,Vector())/len(W); d=g(m)-m; W=[w+d for w in W]
        else: W=[g(w) for w in W]
        for v,w in zip(o.data.vertices,W): v.co=I@w
        o.data.update()
_hem=Top.hem
Top.hem=lambda s,color,y,a,b,z,w=.015,h=.024:_hem(s,color,y,a-.002,b-.002,z,w*.72,h)
# ---------- the six ----------
PT,NK,HD,BT=(0,.66,0),(0,1.06,.04),(0,1.345,.06),(0,.665,0)
Kt=[(1.072,.058,.056,.045),(1.045,.090,.080,.045),(1.005,.116,.098,.044),(.940,.132,.112,.041)]
COAT=Kt+[(.850,.149,.129,.036),(.760,.167,.147,.030),(.680,.184,.164,.026),(.632,.193,.173,.024),(.618,.183,.163,.024)]
KNIT=Kt+[(.850,.146,.126,.036),(.760,.155,.136,.031),(.688,.151,.132,.028),(.664,.137,.118,.027)]
def wear(v,o=None):
    light,mid_,tan="#e9c59b","#dcae82","#c58f66"
    if v=="a":
        coat,cd,cl,cream,gold=o or ("#5a6f94","#455878","#6c82a8","#f0e2c0","#ecbc6c"); b=Top(COAT,coat); b.hem(cd,.638,.190,.170,.024,.013,.022)
        b.patch("placket",cl,(.03,),lambda h:.026,.650,1.012,nu=6,nv=18,thick=.010); b.patch("pockets",coat,(-.66,.66),lambda h:.044*(1-.35*max(0,(.705-h)/.025)**2),.680,.760); b.patch("pocket_flaps",cd,(-.66,.66),lambda h:.049,.750,.775,o=.008,nv=4)
        b.patch("belt",cd,(pi-.10,),lambda h:.086,.790,.824,o=.003,nu=14,nv=5); b.buttons(((.03,.925),(.03,.835),(.03,.745),(pi-.56,.807),(pi+.22,.807)),gold); (flat_collar(cl,[(.012,1.010,.160),(.062,1.018,.148),(.110,1.038,.084),(.112,1.052,.000),(.060,1.056,-.052),(.004,1.056,-.064)],[.016,.037,.036,.034,.033,.033]) if o else scarf(b,cream,"#e6d5ae","#c9764f"))
        lower("#4c3a44","#65505c",cream,"#98603f",cream,cream)
    if v=="b":
        m,md=o or ("#d9a441","#c48c2f"); b=Top(KNIT,m,lambda a,y:1+.010*math.cos(a*20)); b.hem(md,.679,.148,.129,.028,.015,.024); turtleneck(m)
        lower("#3d3540","#3d3540","#3d3540","#7a4a34","#4a3230",None,r=.80,boot="#7a4a34",hem=False)
        made("skirt","#8c4a3c",BT,ROOT,lambda bm:shellw(bm,[(.775,.112,.094,.029),(.720,.124,.106,.029),(.668,.144,.126,.027),(.600,.176,.158,.023),(.508,.207,.190,.019),(.496,.203,.186,.019),(.502,.174,.157,.019)],lambda a,y:1+.040*smooth((.66-y)/.14)*math.cos(a*18),n=216,rows=30))
        
    if v=="c":
        o,od="#d8c7a4","#c2ae88"; b=Top(KNIT,o); b.hem(od,.679,.150,.131,.028,.014,.025); b.patch("pocket",o,(0,),lambda h:.080-.028*smooth((h-.752)/.045),.708,.808,o=.003,nu=16,nv=10,thick=.015); hood(o)
        made("strings","#f5ecd6",PT,"top",lambda bm:[sweep(bm,[b.on(s*.28,.996,.026),b.on(s*.26,.950,.011),b.on(s*.27,.900,.011)],[(s*.24,.1,.97)]*3,[.0065,.0065,.0085],[.0065,.0065,.0085],n=10,seg=8,under=1) for s in(-1,1)])
        lower("#4f6485","#7189ab","#f0e2c0","#b4553b","#f0e2c0","#f0e2c0",r=1.03)
    if v=="d":
        w,dn,dl="#f0dcc0","#5b77a1","#7690b6"; b=Top(Kt+[(.850,.140,.120,.036),(.760,.142,.122,.031),(.700,.128,.108,.028)],w)
        flat_collar("#fbf0da",[(.010,1.022,.152),(.054,1.027,.137),(.090,1.044,.078),(.090,1.056,.004),(.050,1.060,-.040),(.004,1.060,-.050)],[.010,.027,.024,.023,.024,.024],.010)
        b.patch("bib",dn,(0,),lambda h:.092-.026*smooth((h-.80)/.11),.780,.925,o=.004,nu=18,nv=12,thick=.013); b.patch("bib_pocket",dl,(0,),lambda h:.042,.838,.888,o=.017,nu=10,nv=6,thick=.010)
        b.buttons(((-.44,.903),(.44,.903)),"#ecbc6c",o=.027); lower(dn,dl,"#f0e2c0","#6a4a3a","#d8c194","#f0e2c0",r=1.05,hips=True)
    if v=="e":
        k,kd,wood="#b98a5a","#9c7046","#5a3a2a"; b=Top(COAT[:-2]+[(.610,.196,.176,.023),(.568,.202,.182,.022),(.554,.192,.172,.022)],k); b.hem(kd,.574,.199,.179,.022,.013,.022); hood(k)
        b.patch("placket",kd,(.02,),lambda h:.009,.590,1.010,o=0,nu=4,nv=20,thick=.008)
        made("toggle_loops",wood,PT,"top",lambda bm:[sweep(bm,[b.on(u,h+.003*(i%2),.007+.001*i*(4-i)) for i,u in enumerate((-.36,-.17,.02,.21,.40))],[(math.sin(u),0,math.cos(u)) for u in(-.36,-.17,.02,.21,.40)],[.0058]*5,[.0058]*5,n=16,seg=8) for h in(.930,.840,.750)])
        made("toggles","#f0dcb0",PT,"top",lambda bm:[sweep(bm,[b.on(u,h,z) for u,z in((-.17,.017),(.02,.021),(.21,.017))],[(math.sin(u),0,math.cos(u)) for u in(-.17,.02,.21)],[.008,.0128,.008],[.008,.0128,.008],n=10,seg=10,under=1) for h in(.930,.840,.750)])
        b.patch("pockets",k,(-.72,.72),lambda h:.047,.615,.695); b.patch("pocket_flaps",kd,(-.72,.72),lambda h:.052,.684,.711,o=.008,nv=4)
        lower("#46414f","#46414f","#46414f","#6b3f2e","#3a2723",None,r=.82,hem=False)
    if v=="f":
        q,qd,cr,nv="#b4553b","#943f2b","#e9dcc0","#3f4f72"; b=Top([(1.066,.076,.074,.045),(1.045,.104,.094,.045),(1.005,.130,.112,.044),(.940,.146,.126,.041),(.850,.158,.138,.036),(.760,.164,.145,.031),(.688,.161,.141,.028),(.660,.145,.125,.027)],q,lambda a,y:1+.048*abs(math.sin((y-.660)*pi/.062))**.6-.028); stand_collar(q,"#e8c27a")
        b.patch("zip","#e8c27a",(0,),lambda h:.006,.676,1.000,o=.006,nu=4,nv=20,thick=.008); lower("#7d7352","#968a64",cr,nv,"#f0e2c0","#f0e2c0")
# ---------- arms: straight down from just under the neck, close to the body, the sleeve widening to the cuff ----------
UP,LO,SHO=.146,.166,(.082,.985,.045)
def sleeves(c,cuff,skin,fat=1.0,roll=1.05):
    rg=rig([(s,SHO,UP) for s in(-1,1)])
    for s in(-1,1): arm(s,SHO,UP,LO,(.040,.049,.053*fat,.056*fat,.058*fat,.060),.055,c,cuff,.058,skin,rg,seg=22,step=.009,plump=roll,beta=1.08)
# ---------- hair in big soft pieces ----------
def slab(bm,root,end,s0,s1,T=.034,o=.0,ease=lambda v:v,corner=.34,drop=.10,tips=0,dip=0,cuts=(),bend=lambda a,s,v:0,nu=36,nv=30,keep=.0,inner=None,pinch=None,sway=None):
    """one thick piece lying on the head: from the angles `root` at height s0 to the angles `end` at s1, round corners, round edges"""
    s1f=s1 if callable(s1) else (lambda u:s1); G=[]; H=[]
    for i in range(nv+1):
        v=1-(1-i/nv)**1.35; g=[]; h=[]
        for j in range(nu+1):
            u=.5-.5*math.cos(pi*j/nu); w=abs(2*u-1); c=min(1,max(0,(w-(1-corner))/corner)); z=s1f(u)-drop*(1-math.sqrt(max(0,1-c*c)))
            q=1-abs(math.sin(pi*tips*u))**.75 if tips else 0; z-=dip*q; s=s0+(z-s0)*v; e=ease(v); e=e if not inner else e+(inner[1](v)-e)*smooth(u if inner[0] else 1-u); a=(root[0]+(root[1]-root[0])*u)*(1-e)+(end[0]+(end[1]-end[0])*u)*e
            if pinch: a+=math.copysign(1,end[1]-end[0])*(pinch[0]*(1-u)*pinch[1](v)-pinch[2]*u*pinch[3](v)) # each edge draws in towards the tip: a thin gap to the next strand
            if sway: a+=sway(a,s)
            f=math.sqrt(max(0,1-w**7))*math.sqrt(max(0,1-max(0,(v-.86)/.14)**2.6)); f*=keep+(1-keep)*smooth(v/.22); d=sum(.010*math.exp(-((u-k)/.028)**2) for k in cuts)*smooth(v*1.6)+(.012*q**3*smooth((v-.25)/.6) if tips else 0); b=o+bend(a,s,v)
            g.append(bm.verts.new(P(hq(a,max(.015,s),b+max(0,T*f-d*f))))); h.append(bm.verts.new(P(hq(a,max(.015,s),b-.020*(1-.75*max(w**7,max(0,(v-.86)/.14)**2.6))))))
        G.append(g); H.append(h)
    for A,k in((G,1),(H,-1)):
        for x,y in zip(A,A[1:]):
            for j in range(nu): bm.faces.new((x[j],y[j],y[j+1],x[j+1])[::k])
    B=[(i,0) for i in range(nv+1)]+[(nv,j) for j in range(1,nu+1)]+[(i,nu) for i in range(nv-1,-1,-1)]+[(0,j) for j in range(nu-1,0,-1)]
    for (i,j),(k,l) in zip(B,B[1:]+B[:1]): bm.faces.new((G[i][j],H[i][j],H[k][l],G[k][l]))
def opens(s0,s1,at,k=1.1):
    """an edge that stays shut down to the height `at`, then swings open in a straight line: the pointed gap of a parting"""
    v0=(at-s0)/(s1-s0); return lambda v:max(0,(v-v0)/(1-v0))**k
def flip_(e,inn=.058,out=.068,at=1.12): return lambda a,s,e2:0 if e2<1.25 else -inn*smooth((s-at)/.30)+out*smooth((s-e2+.27)/.27)**1.2
def h_flick(c):
    """1: two thick pieces of fringe, soft ends turned out"""
    B=sym([(1.00,1.62,1.50,.07,.006),(1.62,2.28,1.56,.08,.000),(2.28,2.86,1.58,.08,.006)],[(-1.00,1.00,.84,0,0),(2.86,3.4232,1.58,.08,.000)]); B=[b for b in B if b[0]>=-2.87]
    made("hair",c,NK,"head",lambda bm:mane(bm,B,D=.012,skew=.5,thick=.040,F=flip_(0)))
    lock=lambda a,s,v:-.052*smooth((s-1.10)/.30)+.056*smooth((v-.74)/.26)**1.2
    def fr(bm):
        slab(bm,(-.34,-.03),(-.80,-.17),.16,1.065,drop=.07,corner=.36); slab(bm,(.0,.36),(-.10,.80),.16,1.065,drop=.07,corner=.24,cuts=(.36,))
        for s in(-1,1): slab(bm,(s*.42,s*.95),(s*.80,s*1.26),.30,1.50,T=.030,o=.004,ease=lambda v:min(1,v*1.7)**.8,drop=.16,corner=.8,bend=lock,cuts=(.55,))
    made("hair_front",c,NK,"head",fr)
def h_braid(c,tie):
    """2: one straight fringe, two braids of three round parts"""
    B=sym([(.70,1.24,1.16,.13,.004),(1.24,1.66,.98,.02,0),(1.66,2.05,1.24,.06,.004),(2.05,2.60,1.40,.015,.000),(2.60,3.1416,1.40,.015,0)],[(-.70,.70,lambda a:.84+.20*smooth((abs(a)-.40)/.28),0,0)])
    made("hair",c,NK,"head",lambda bm:mane(bm,B,D=.011,skew=.82,thick=.028,F=lambda a,s,e:-.050*smooth((s-1.10)/.32)))
    made("hair_front",c,NK,"head",lambda bm:slab(bm,(-.40,.40),(-.74,.74),.16,1.055,drop=.06,corner=.16,cuts=(.36,.66)))
    for s in(-1,1):
        n=side(s); q=lambda x,y,z:(s*x,y,z)
        part("braid_"+n,[ell(q(.232,1.150,-.060),(.050,.050,.050)),ell(q(.268,1.092,-.036),(.051,.046,.049)),ell(q(.295,1.030,-.014),(.046,.042,.045))],c,NK,"head",voxel=.007,tris=1800,smooth=3)
        made("hair_tie_"+n,tie,NK,"head",lambda bm:sweep(bm,[q(.305,1.002,-.004),q(.309,.988,-.001),q(.313,.974,.001)],[(0,.1,1)]*3,[.030,.034,.030],[.029,.033,.029],n=8,seg=16,under=1))
        made("braid_end_"+n,c,NK,"head",lambda bm:sweep(bm,[q(.309,.993,-.001),q(.315,.962,.003),q(.322,.930,.007),q(.327,.904,.010),q(.329,.895,.011)],[(0,.1,1)]*5,[.018,.034,.050,.056,.046],[.018,.030,.038,.040,.030],n=20,seg=18,under=1))
def h_side(c):
    """3: short, one big piece thrown over from the side parting"""
    B=sym([(1.00,1.34,1.20,.06,.004),(1.34,1.68,1.02,.02,0),(1.68,2.12,1.30,.08,.004),(2.12,2.62,1.42,.09,.000),(2.62,3.1416,1.45,.09,.005)],[(-1.00,1.00,lambda a:.60+(.42*smooth((a-.62)/.34) if a>.62 else .40*smooth((.44-a)/.60)),0,0)])
    made("hair",c,NK,"head",lambda bm:mane(bm,B,D=.013,skew=.5,thick=.030,F=lambda a,s,e:-.052*smooth((s-1.10)/.34)))
    def fr(bm):
        slab(bm,(.50,.84),(.75,1.32),.10,1.19,T=.032,inner=(0,opens(.10,1.19,.855)),ease=lambda v:v**2.0,drop=.16,corner=.7,cuts=(.5,))
        slab(bm,(-.60,.54),(-1.34,.14),.08,lambda u:1.125-.085*u,T=.040,o=.002,inner=(1,opens(.08,1.04,.855)),ease=lambda v:v**2.0,drop=.07,corner=.24,tips=3,dip=.085)
    made("hair_front",c,NK,"head",fr)
def h_bun(c,tie,v=""):
    """4: a big round bun, a fringe of four thick blunt strands spread like a fan, parted a little in the middle, a longer strand at each temple"""
    N_=along(((1.60,.99),(1.95,1.13),(2.45,1.27),(3.15,1.34))); B=sym([(.95,1.34,1.19,0,0),(1.34,1.66,.99,0,0),(1.66,2.10,N_,0,0),(2.10,2.62,N_,0,0),(2.62,3.1416,N_,0,0)],[(-.95,.95,lambda a:(.70 if v!="r" else .74)+.14*smooth((abs(a)-.06)/.12)+.35*smooth((abs(a)-.62)/.28),0,0)])
    B=[(a,b,(lambda f:lambda x:f(abs(x)))(e) if callable(e) else e,T,l) for a,b,e,T,l in B]
    made("hair",c,NK,"head",lambda bm:mane(bm,B,D=.009,thick=.024,F=lambda a,s,e:-.004-.018*smooth((s-e+.3)/.3)-.036*smooth((s-1.05)/.35)))
    def fr(bm):
        m,top,wide=(.03,.79,.062) if v!="r" else (.03,.87,.036); F=lambda v:v**.92 # where the fringe parts, how high up, how wide at the tips
        for s in(-1,1):
            slab(bm,(s*.32,s*.66),(s*.60,s*1.12),.13,lambda u:1.165+.145*u,T=.031,o=-.002,ease=F,drop=.04,corner=.20,nu=30,bend=lambda a,z,v:-.036*smooth((z-1.08)/.28))
            slab(bm,(s*.16,s*.34),(s*.30,s*.62),.12,1.062,T=.036,o=.002,ease=F,drop=.028,corner=.20,nu=30,pinch=(.028,opens(.12,1.062,.87,1),.030,opens(.12,1.062,.87,1)))
            slab(bm,(m*.4,s*.17),(m,s*.31),.12,1.045,T=.038,o=.004,ease=F,drop=.028,corner=.20,nu=30,pinch=(wide,opens(.12,1.045,top,1),.028,opens(.12,1.045,.87,1)))
    made("hair_front",c,NK,"head",fr)
    q=(0,1.782,-.035); made("hair_bun",c,NK,"head",lambda bm:knot(bm,q,(.132,.116,.128),k=2,tw=3.2,deep=.13,n=96,rows=36)); made("hair_tie",tie,NK,"head",lambda bm:band(bm,1.690,.088,.086,q[2],.024,.022,n=30))
def h_curl(c,soft=8,wob=.85):
    """5: the round curly head: same outline, same curls hanging over the forehead, but every curl is a plain soft lump melting into the next: no swirls, no holes"""
    N=96; lim=along(((0,.93),(.5,.94),(.85,1.00),(1.12,1.17),(1.30,1.10),(1.46,.95),(1.68,.95),(1.92,1.14),(2.2,1.27),(3.15,1.33))); Q=[ell((HD[0],HD[1]+.02,HD[2]),(.262,.236,.244))]; B=[(-pi+pi*i/8,-pi+pi*(i+1)/8,lambda a:lim(a)-.06,0,0) for i in range(16)]
    made("hair_base",c,NK,"head",lambda bm:mane(bm,B,D=.0,F=lambda a,s,e:-.010-.030*smooth((s-1.02)/.35)))
    for i in range(N):
        s=math.acos(1-1.62*(i+.5)/N)/(pi/2); a=(i*2.39996)%6.28319-pi
        if s>1: s=1+(s-1)*1.05
        if s>lim(a): continue
        v=1-.55*smooth((s-.55)/.5); k=((i*7)%5)/4; h=.004+.050*v*(.6+.4*((i*3)%4)/3); R=(.071+.016*k*v)*1.2
        if lim(a)-s>.20: a+=wob*.11*math.sin(i*5.1)/max(.35,math.sin(min(s,1)*pi/2)); s+=wob*.035*math.sin(i*3.7); R*=.93+wob*.12*math.sin(i*2.3)
        elif abs(a)<1.0: R*=.93
        o=Vector(hq(a,s,h-.040*smooth((s-1.02)/.35))); Q.append(ell(tuple(o+Vector(hm(a,s))*(.046-R)),R))
    part("hair",Q,c,NK,"head",voxel=.0085,tris=14000,smooth=soft)
def lock(bm,k,W,T,n=60,seg=18,under=.75):
    """a thick smooth lock through (angle, height, away from the head): lies flat on the head, hangs freely below it"""
    sweep(bm,[hq(*q) for q in k],[hm(q[0],min(q[1],1)) for q in k],W,T,n=n,seg=seg,under=under)
def h_wave(c):
    """6: long loose waves: flat at the crown, swinging wider towards the ends; locks of different width, length and rhythm lie over each other"""
    amp=lambda s:smooth((s-.84)/.46); q=lambda s:2*pi*(2.45*(s-1)+.25*(s-1)**2); ph=lambda a:.65*math.sin(1.3*a+.5)+.35*math.cos(2.3*a)
    sw_=lambda a,s,d=0:.112*amp(s)*math.sin(q(s)+ph(a)+d)
    out=lambda a,s,d=0:amp(s)*(.011+.013*abs(math.sin(a)))*math.sin(q(s)+ph(a)+d+1.25)-.036*smooth((s-1.04)/.55)+.014*smooth((s-1.60)/.35)
    W=((1.12,1.44,1.74),(1.44,1.86,1.83),(1.86,2.16,1.86),(2.16,2.62,1.92),(2.62,2.93,1.92)); B=[(a,b,e,.045,.003*(k%2)) for k,(a,b,e) in enumerate(W)]
    B=sym(B,[(-1.12,1.12,lambda a:.60+(.37*smooth((a-.42)/.45) if a>-.28 else .28*smooth((-.46-a)/.36)),0,0),(2.93,3.3532,1.95,.045,.004)]); B=[(-2.93,)+b[1:] if b[0]==-2.93 else b for b in B]
    made("hair",c,NK,"head",lambda bm:mane(bm,B,D=.016,skew=.62,thick=.034,rows=80,F=lambda a,s,e:.010*bump(s,.55,.4)+(0 if e<1.2 else out(a,s)-.018*smooth((s-e+.18)/.18)),sw=lambda a,s:sw_(a,s)*(0 if abs(a)<1.12 else 1)))
    def piece(bm,root,end,s0,s1,T,o,lead=None,d=0,tip=.22,at=.40,curl=0,cuts=(.5,),k=1,hug=0):
        S_=lambda v:s0+(s1-s0)*v; g=lambda v:smooth((S_(v)-.45)/.72); w=abs(end[1]-end[0]); tp=lambda v:smooth((S_(v)-(s1-at))/at)**1.5
        slab(bm,root,end,s0,s1,T=T,o=o,ease=g,inner=lead and (0,lambda v:smooth((S_(v)-lead[0])/lead[1])**lead[2]),drop=.085,corner=.95,nu=24,nv=70,bend=lambda a,s,v:out(a,s,d),sway=lambda a,s:k*sw_(a,s,d)-math.copysign(hug,a)*bump(s,1.40,.20)+curl*smooth((s-s1+.34)/.34)**1.5,pinch=(tip*w,tp,tip*w,tp),cuts=cuts)
    def back(bm):
        for n in(-1,1):
            for a,w,s1,d,k in((1.66,.64,1.88,.22,.06),(2.14,.62,1.98,-.16,-.04),(2.58,.62,1.93,.22,.05)): piece(bm,(n*(a-w*.42),n*(a+w*.42)),(n*(a-w/2),n*(a+w/2)),.50,s1,.022,.004,d=d+.25*n,curl=n*k,tip=.17)
        piece(bm,(2.92,3.30),(2.82,3.46),.50,2.00,.024,.004,d=-.2,curl=.08,tip=.17)
    made("hair_locks",c,NK,"head",back)
    def fr(bm):
        piece(bm,(.36,1.24),(1.02,1.62),.12,1.78,.028,.004,d=.34,curl=-.05,cuts=(.45,))
        piece(bm,(-.40,.66),(.74,1.40),.10,1.88,.036,.006,lead=(.865,.40,.80),curl=.06,k=.72,hug=.085,cuts=(.36,.68))
        piece(bm,(-.66,-1.24),(-1.02,-1.62),.12,1.80,.028,.004,d=-.32,curl=.05,cuts=(.45,))
        piece(bm,(-.36,-.86),(-.77,-1.40),.10,1.84,.034,.005,lead=(.865,.34,.80),curl=-.06,k=.72,hug=.085,cuts=(.5,))
        lock(bm,[(-.35,.62,.022),(-.27,.80,.040),(-.12,.94,.046),(.00,1.04,.042),(.04,1.10,.034),(.01,1.14,.028)],[.006,.016,.017,.014,.009,.003],[.006,.014,.015,.013,.009,.003],n=40,seg=12)
    made("hair_front",c,NK,"head",fr)
def h_beanie(c,hc,hd):
    """7: thick ends turned out from under a beanie"""
    B=sym([(.86,1.46,1.42,.08,.008),(1.46,2.16,1.50,.08,.000),(2.16,2.80,1.54,.08,.006)],[(-.86,.86,.90,0,0),(2.80,3.4832,1.54,.08,.000)])
    made("hair",c,NK,"head",lambda bm:mane(bm,B,D=.012,skew=.5,thick=.040,F=lambda a,s,e:-.010*(1-smooth((s-.80)/.25))+flip_(0)(a,s,e)))
    made("hair_front",c,NK,"head",lambda bm:slab(bm,(-.70,.62),(-.86,.80),.60,lambda u:1.10-.03*math.sin(pi*u),T=.030,o=-.006,drop=.08,corner=.16,tips=4,dip=.055,nu=60))
    hat_beanie(hc,hd)
def h_tuft(c):
    """8: short, big soft tufts growing out of the crown, all blown the same way"""
    B=sym([(.95,1.34,1.18,.07,.004),(1.34,1.68,1.01,.02,0),(1.68,2.14,1.28,.09,.004),(2.14,2.64,1.40,.10,.000),(2.64,3.1416,1.42,.10,.006)],[(-.95,.95,.92,0,0)])
    made("hair",c,NK,"head",lambda bm:mane(bm,B,D=.013,skew=.5,thick=.030,F=lambda a,s,e:-.052*smooth((s-1.10)/.34)))
    made("hair_front",c,NK,"head",lambda bm:slab(bm,(-.50,.50),(-1.22,1.16),.16,lambda u:1.13-.045*math.sin(pi*u),T=.040,drop=.05,corner=.14,tips=5,dip=.115,nu=80,ease=lambda v:v**.9))
    Q=[ell(HC,(HR[0]-.012,HR[1]-.012,HR[2]-.012))]
    for x,z,k in((-.150,.02,.85),(-.080,.10,.95),(.050,.09,1.05),(.140,.01,.95),(-.02,-.05,1.10),(.10,-.13,.95),(-.12,-.13,.85),(.0,-.18,.80)):
        h=math.sqrt(max(.05,1-(x/HR[0])**2-(z/HR[2])**2)); b=Vector((HC[0]+x,HC[1]+HR[1]*h,HC[2]+z)); n=Vector((x/HR[0]**2,h/HR[1],z/HR[2]**2)).normalized(); w=Vector((.050,.004,.012))
        Q+=path([tuple(b-n*.070),tuple(b-n*.018),tuple(b+n*.026*k+w*.45*k),tuple(b+n*.046*k+w*1.25*k)],[.092*k,.080*k,.052*k,.020])
    part("hair_top",Q,c,NK,"head",cut=[ell((0,1.26,.04),(.60,.235,.60))],voxel=.0085,tris=7000,smooth=8)
# ---------- the eight ----------
def person(v):
    light,mid_,tan="#e9c59b","#dcae82","#c58f66"
    if which[-1] in "bc":
        f0=globals()["face"]
        def face(skin,ears=True):
            f0(skin,ears); x,y,z=HD; f=surface(bpy.data.objects["head"])
            for s in(-1,1): paint("brow_"+side(s),[{"3":"#5a4038","4":"#8a4a2e","6":"#5f382e"}[v]],f,(s*.126,y-.020,z+.250),*((.0270,.0066,"head") if which[-1]=="b" else (.0300,.0066,"head",0,.0009,40,.0125)))
    else: face=globals()["face"]
    if v=="1": wear("b",("#e6dcc4","#cdbf9e")); face(light,False); h_flick("#c06a3c"); sleeves("#e6dcc4","#cdbf9e",light)
    if v=="2": wear("a",("#7d8f6a","#5f7050","#92a37e","#f0e2c0","#ecbc6c")); face(light); h_braid("#4a3029","#d9574a"); sleeves("#7d8f6a","#92a37e",light)
    if v=="3": wear("a"); face(light); h_side("#5a4038"); sleeves("#5a6f94","#6c82a8",light)
    if v=="4": wear("d"); face(light); h_bun("#a85c38","#c9503f",which[8:]); sleeves("#f0dcc0","#dcc29c",light); straps("#5b77a1")
    if v=="5": wear("c"); face(tan); h_curl("#473a39"); sleeves("#d8c7a4","#c2ae88",tan)
    if v=="6": wear("e"); face(mid_,False); h_wave("#74463a"); sleeves("#b98a5a","#9c7046",mid_)
    if v=="7": wear("f"); face(light,False); h_beanie("#85573b","#3f4f72","#51648c"); sleeves("#e9dcc0","#3f4f72",light)
    if v=="8":
        t,td="#4f7a78","#3c5f5d"; b=Top(KNIT,t); b.hem(td,.679,.150,.131,.028,.014,.025); turtleneck(t); made("top_stripes","#f0e2c0",PT,"top",lambda bm:[shell(bm,[(y0+.020,r-.004,q-.004,z),(y0+.018,r+.0035,q+.0035,z),(y0-.018,r+.0055,q+.0055,z),(y0-.020,r-.003,q-.003,z)],rows=9) for y0,r,q,z in((.868,.1435,.1235,.0375),(.788,.1530,.1335,.0325))])
        lower("#b59a72","#cbb38c","#f0e2c0","#4a4550","#f0e2c0","#f0e2c0"); face(light); h_tuft("#c9994b"); sleeves(t,td,light)
# ---------- the bear's head: skull, ears, muzzle and nose are one unbroken skin ----------
import numpy as np
BH=dict(muz=(.224,.156,.150),muz_z=.360,k_muz=.110,k_ear=.045,ear=(.140,.140,.092),dish=.036,nose_z=.476,k_nose=.030)
def bear_skin(o):
    """returns d(points): how far each point is from the skin (minus = inside)"""
    def el(p,c,r):
        q=p-np.array(c); r=np.array(r); a=np.linalg.norm(q/r,axis=1); b=np.linalg.norm(q/r**2,axis=1); return a*(a-1)/np.maximum(b,1e-9)
    def join(a,b,k): h=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*h*k/6
    def carve(a,b,k): return -join(-a,b,k)
    def d(p):
        q=p*np.array([1,1,1.]); q[:,0]=np.abs(q[:,0])
        f=el(q,(0,2.02,.03),(.456,.400,.4085)); e=el(q,EAR,o["ear"]); e=carve(e,el(q,(EAR_IN[0],EAR_IN[1],EAR[2]+o["ear"][2]+.050),(.092,.092,.050+o["dish"])),.035)
        f=join(f,e,o["k_ear"]); f=join(f,el(q,(0,1.90,o["muz_z"]),o["muz"]),o["k_muz"]); return join(f,el(q,(0,1.977,o["nose_z"]),(.073,.047,.060)),o["k_nose"])
    return d
EAR=(.330,2.350,.0); EAR_IN=(.333,2.353)
def slope(d,p,e=2e-4):
    g=np.stack([(d(p+e*a)-d(p-e*a))/(2*e) for a in np.eye(3)],1); return g
def onto(d,p,n=8):
    for _ in range(n): g=slope(d,p); p=p-(d(p)/np.maximum((g*g).sum(1),.2))[:,None]*g
    return p
def bear_head(fur,cream,dark,ear,N,o=BH,voxel=.0165,tris=8000):
    d=bear_skin(o); q=raw("head",[ell((0,2.02,.03),(.456,.400,.4085)),ell((0,1.90,o["muz_z"]),o["muz"]),ell((0,1.975,o["nose_z"]),(.08,.052,.06)),*both(lambda s:[ell((s*EAR[0],EAR[1],EAR[2]),o["ear"])])])
    r=q.modifiers.new("r","REMESH"); r.mode="VOXEL"; r.voxel_size=voxel; dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(q.evaluated_get(dg)); bpy.data.objects.remove(q,do_unlink=True)
    bm=bmesh.new(); bm.from_mesh(me); get=lambda:np.array([(v.co.x,v.co.z,-v.co.y) for v in bm.verts])
    def put(a):
        for v,c in zip(bm.verts,a): v.co=P(c)
    near=[[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]; p=onto(d,get())
    for _ in range(14): p=onto(d,p+.5*(np.array([p[n].mean(0) for n in near])-p),3)          # spread the points evenly along the skin
    put(p); bmesh.ops.triangulate(bm,faces=bm.faces); bm.to_mesh(me); q=bpy.data.objects.new("thin",me); bpy.context.scene.collection.objects.link(q); r=q.modifiers.new("d","DECIMATE"); r.ratio=tris/len(bm.faces)
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(q.evaluated_get(dg)); bpy.data.objects.remove(q,do_unlink=True); bm.clear(); bm.from_mesh(me); put(onto(d,get()))
    # where one colour ends and the next begins: (name, distance to the border, side)
    oval=lambda p,c,r,n=2: ((np.abs((p[:,0]-c[0])/r[0])**n+np.abs((p[:,1]-c[1])/r[1])**n)**(1/n)-1)*min(r)
    M=lambda p:np.where(p[:,2]>.1,oval(p,(0,1.893),(.226,.158)),1)
    NO=lambda p:np.where(p[:,2]>.3,oval(np.stack([p[:,0]/(1+2.4*(p[:,1]-1.978)),p[:,1]],1),(0,1.978),(.074,.047)),1)      # a little wider at the top
    E=lambda p:np.linalg.norm((np.stack([np.abs(p[:,0]),p[:,1],p[:,2]],1)-np.array([*EAR_IN,EAR[2]+.050]))/np.array([1,1,.75]),axis=1)-.080
    rim=lambda p:np.where(p[:,1]>2.15,(np.linalg.norm((p-np.array((0,2.02,.03)))/np.array((.456,.400,.4085)),axis=1)-1)*.42,-1)      # the ears are a little darker; the change is spread over the bend
    for g in(M,NO,E,*(lambda p,c=c:rim(p)-c for c in(.004,.012,.020,.028))):
        a=g(get()); bm.verts.index_update(); bm.edges.ensure_lookup_table()
        bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if g in(M,NO,E) and e.calc_length()>.018 and min(abs(a[v.index]) for v in e.verts)<.022],cuts=1); bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3]); put(onto(d,get(),4))
        bm.verts.ensure_lookup_table(); p=get(); a=g(p); t=np.stack([(g(p+1e-4*x)-g(p-1e-4*x))/2e-4 for x in np.eye(3)],1); m=slope(d,p); m/=np.linalg.norm(m,axis=1)[:,None]; t=t-(t*m).sum(1)[:,None]*m; L=np.maximum((t*t).sum(1),1e-6); close=np.abs(a)/np.sqrt(L)<(voxel*.30 if g in(M,NO,E) else 0)
        p[close]=onto(d,p[close]-(a/L)[close][:,None]*t[close],3); put(p); a=g(p); a[close]=0; bm.verts.index_update(); val={v:a[v.index] for v in bm.verts}; new=set(v for v in bm.verts if val[v]==0)
        for e in list(bm.edges):
            u,v=e.verts
            if val[u]*val[v]<0: _,w=bmesh.utils.edge_split(e,u,val[u]/(val[u]-val[v])); val[w]=0; new.add(w)
        for f in list(bm.faces):
            z=[v for v in f.verts if v in new]
            if len(z)==2 and len(f.verts)>3 and not any(e.other_vert(z[0])==z[1] for e in z[0].link_edges if e in f.edges): bmesh.utils.face_split(f,z[0],z[1])
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3]); p=get(); put(onto(d,p,3))
    mid=np.array([(lambda c:(c.x,c.z,-c.y))(f.calc_center_median()) for f in bm.faces]); im,ino,ie=M(mid)<0,NO(mid)<0,E(mid)<0
    tone=sum((rim(mid)>c).astype(int) for c in(.004,.012,.020,.028))
    for f,x,y,z,c in zip(bm.faces,im,ino,ie,tone): f.material_index=2 if y else 1 if x or z else 0 if c==0 else 2+int(c)
    p=get(); n=slope(d,p); n/=np.linalg.norm(n,axis=1)[:,None]; bm.transform(Matrix.Translation(-P(N))); me=bpy.data.meshes.new("head"); bm.to_mesh(me); bm.free(); [me.materials.append(mat(c)) for c in(fur,cream,dark,*fade(ear,fur,4)[1:],ear)]
    me.polygons.foreach_set("use_smooth",[True]*len(me.polygons)); me.normals_split_custom_set_from_vertices([tuple(P(x)) for x in n]); q=bpy.data.objects.new("head",me); bpy.context.scene.collection.objects.link(q); q.name="head"; PV["head"]=N; q.parent=bpy.data.objects[ROOT]; q.location=P(N)-P(PV[ROOT]); return d
def spot(name,color,d,at,ra,rb,tilt=0,shape=lambda c,s:(c,s),lift=.0012,seg=28,rings=4,rise=0):
    """a mark painted on the skin: follows its curve and takes its light"""
    C=onto(d,np.array([at],float))[0]; n=slope(d,C[None])[0]; n/=np.linalg.norm(n); u=np.cross([0,1,0],n); u/=np.linalg.norm(u); v=np.cross(n,u); u,v=u*math.cos(tilt)+v*math.sin(tilt),v*math.cos(tilt)-u*math.sin(tilt)
    pts=[(0,0)]+[(shape(math.cos(a),math.sin(a))[0]*r/rings*ra,shape(math.cos(a),math.sin(a))[1]*r/rings*rb) for r in range(1,rings+1) for a in(6.28319*k/seg for k in range(seg))]
    p=np.array([C+u*x+v*y for x,y in pts])
    for _ in range(12): g=slope(d,p); p=p-(d(p)/np.maximum(g@n,.2))[:,None]*n        # straight in along the view of the mark
    g=slope(d,p); g/=np.linalg.norm(g,axis=1)[:,None]; q=np.array(pts)/np.array([ra,rb]); r=(q*q).sum(1); p=p+g*(lift+rise*(1-r**1.25))[:,None]
    g=g+(q[:,:1]/ra*u+q[:,1:]/rb*v)*(2.5*rise*r**.25)[:,None]; g/=np.linalg.norm(g,axis=1)[:,None]; F=np.stack([u,v,n]); loc=(p-C)@F.T; nor=g@F.T       # own axes: x along, y up, z out
    bm=bmesh.new(); V=[bm.verts.new(P(c)) for c in loc]; ring=lambda i:V[1+(i-1)*seg:1+i*seg]
    for k in range(seg): bm.faces.new((V[0],ring(1)[k],ring(1)[(k+1)%seg]))
    for i in range(1,rings):
        a,b=ring(i),ring(i+1)
        for k in range(seg): bm.faces.new((a[k],b[k],b[(k+1)%seg],a[(k+1)%seg]))
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat(color)); me.polygons.foreach_set("use_smooth",[True]*len(me.polygons)); me.normals_split_custom_set_from_vertices([tuple(P(c)) for c in nor])
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.name=name; o.parent=bpy.data.objects["head"]; o.location=P(C)-P(PV["head"]); X,Y,Z=[P(c) for c in(u,v,n)]; o.rotation_euler=Matrix((X,-Z,Y)).transposed().to_euler(); PV[name]=tuple(C); return o
def reach_pose(rg,s,to,out,A,B):
    """the same sum the page does: puts a hand on a point and bends the arm there"""
    from mathutils import Quaternion as Qt
    n=side(s); a,e,f,c,h=[rg.pose.bones[b+n] for b in("arm_","elbow_","fore_","clav_","sh_")]; j=a.bone.head_local; v=Vector(to)-Vector((j.x,j.z,-j.y)); d=min(v.length,A+B-.004); v.normalize(); x=(A*A-B*B+d*d)/(2*d); y=math.sqrt(max(0,A*A-x*x)); o=Vector(out).normalized()
    el=(o-v*o.dot(v)).normalized()*y+v*x; w=(v*d-el).normalized(); D=Vector((0,-1,0)); qa=D.rotation_difference(el.normalized()); qf=D.rotation_difference(qa.inverted()@w); tw=Qt((qa.w,qa.x,0,0)).normalized(); qc=Qt().slerp(qa@tw.inverted(),.75)@Qt().slerp(tw,.6)
    for b,q in((a,qa),(f,qf),(e,Qt().slerp(qf,.5)),(c,qc),(h,qc.slerp(qa,.5))): b.rotation_mode="QUATERNION"; b.rotation_quaternion=q
def under_scarf(p):
    """keeps the jumper below the scarf, all the way round the neck (points in Blender's axes)"""
    r=np.hypot(p[:,0],(p[:,1]+.02)*1.04); top=1.645-.45*np.maximum(r-.35,0); over=np.maximum(p[:,2]-top,0)*np.clip((.47-r)/.10,0,1); q=p.copy(); q[:,2]-=np.where(over<.02,over*over/.04,over-.01); return q
def bear_shoulders(pose=((.838,.95,.499),(1,-.3,-.2)),k=.18,A=.38,B=.42,r0=-.24,r1=.06,low=-.10,high=.70,soft=14,back=.4):
    """melts the root of each sleeve into the chest: over the shoulder and behind it lies on the jumper and fades out there; in front and under the arm, where cloth folds, it goes straight in.
    shaped with the arms held a little out, then carried back to the hanging arm the skeleton rests in"""
    rg=bpy.data.objects["rig"]; body=bpy.data.objects["body"]; bpy.context.view_layer.objects.active=rg; bpy.ops.object.mode_set(mode="EDIT"); e=rg.data.edit_bones.new("chest"); e.head=P((0,.45,0)); e.tail=P((0,.50,0)); bpy.ops.object.mode_set(mode="OBJECT")
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc
    o1=np.array(P(PV["body"])); low_=under_scarf(np.array([tuple(v.co) for v in body.data.vertices])+o1)-o1
    for v,q in zip(body.data.vertices,low_): v.co=q
    body.data.update(); bm=bmesh.new(); bm.from_mesh(body.data); bm.transform(Matrix.Translation(P(PV["body"]))); bmesh.ops.triangulate(bm,faces=bm.faces); bm.normal_update(); bm.faces.ensure_lookup_table(); tree=BVHTree.FromBMesh(bm); ss=lambda v:(lambda c:c*c*(3-2*c))(np.clip(v,0,1))
    def chest(p):
        """distance to the jumper (minus = inside), the nearest point on it and its soft normal"""
        T,C,N=[],[],[]
        for x in p:
            c,g,i,h=tree.find_nearest(Vector(x)); v=bm.faces[i].verts; w=poly_3d_calc([q.co for q in v],c); n=sum((q.normal*a for q,a in zip(v,w)),Vector()).normalized(); T.append(h if (Vector(x)-c).dot(g)>0 else -h); C.append(tuple(c)); N.append(tuple(n))
        return np.array(T),np.array(C),np.array(N)
    G=["clav_","sh_","arm_","elbow_","fore_"]; unit=lambda a:a/np.maximum(np.linalg.norm(a,axis=1),1e-9)[:,None]
    for s in(-1,1):
        n=side(s); ob=bpy.data.objects["sleeve_"+n]; me=ob.data; o0=np.array(ob.location); p=np.array([tuple(v.co) for v in me.vertices])+o0; F=[tuple(f.vertices) for f in me.polygons]; X=np.zeros((len(p),6)); near=[set() for _ in p]
        for v in me.vertices:
            for g in v.groups: X[v.index,g.group]=g.weight
        for f in F:
            for a,b in zip(f,f[1:]+f[:1]): near[a].add(b); near[b].add(a)
        near=[list(a) for a in near]; seg=len(F[-1]); ring=np.arange(len(p))//seg; mid=np.array([p[ring==i].mean(0) for i in range(ring.max()+1)]); J=np.array(rg.data.bones["arm_"+n].head_local); run=np.r_[0,np.cumsum(np.linalg.norm(np.diff(mid,axis=0),axis=1))]; run-=run[np.argmin(np.linalg.norm(mid-J,axis=1))]; u=run[ring]
        still=1-ss((u-r0)/(r1-r0)); X[:,:5]*=(1-still)[:,None]; X[:,5]=still                                        # the root belongs to the chest, not to the arm
        reach_pose(rg,s,(pose[0][0]*s,*pose[0][1:]),(s*pose[1][0],*pose[1][1:]),A,B); bpy.context.view_layer.update(); M=np.array([*[np.array(rg.pose.bones[g+n].matrix@rg.pose.bones[g+n].bone.matrix_local.inverted()) for g in G],np.eye(4)])
        for b in rg.pose.bones: b.rotation_quaternion=(1,0,0,0)
        carry=lambda X,p:np.einsum("ikl,il->ik",np.einsum("ij,jkl->ikl",X,M),np.c_[p,np.ones(len(p))])[:,:3]
        def normals(y):
            N=np.zeros_like(y)
            for f in F[:-2]: a=np.cross(y[f[2]]-y[f[0]],y[f[3]]-y[f[1]]); N[list(f)]+=a
            for f in F[-2:]: N[list(f)]+=np.cross(y[f[seg//3]]-y[f[0]],y[f[2*seg//3]]-y[f[0]])*.2
            return unit(N)
        y=carry(X,p); m=normals(y); sign=np.sign(((y-np.array([y[ring==i].mean(0) for i in range(ring.max()+1)])[ring])*m).sum(1).mean()); m*=sign
        t,c,nt=chest(y); up_=np.where(u<.30,1,0)*ss((m[:,2]+back*m[:,1]-low)/(high-low)); h=np.clip(1-np.abs(t)/k,0,1); swell=k*h**3/6*ss((np.abs(y[:,0])-.15)/.17); mix=np.clip(.5-t/(2*k),0,1)[:,None]; aim=unit(m*(1-mix)+nt*mix)
        on=y+aim*swell[:,None]; lying=c+nt*(swell+.0015)[:,None]; deep=ss((-t-.75*k)/(.5*k)); sunk=c-nt*(.03+0*t)[:,None]; z=np.where((t<0)[:,None],lying*(1-deep)[:,None]+sunk*deep[:,None],on); z=y+(z-y)*up_[:,None]; neck=((1-ss((np.abs(y[:,0])-.19)/.10))*(u<.1))[:,None]; z=z+(np.where((t>-.035)[:,None],c-nt*.035,z)-z)*neck      # nothing shows at the scarf
        zone=(up_*np.clip(1.15-np.abs(t)/k,0,1)*(t>-.7*k))[:,None]
        for _ in range(soft): z=z+.5*zone*(np.array([z[a].mean(0) for a in near])-z)
        z=under_scarf(z); rim=up_*ss((-t-.05*k)/(.70*k)); X[:,:5]*=(1-rim)[:,None]; X[:,5]=1-(1-X[:,5])*(1-rim)
        X[X<np.sort(X,1)[:,[-4]]]=0; X[X<.002]=0; X/=X.sum(1)[:,None]
        m=normals(z)*sign; f_=(up_*ss((-t+.15*k)/(.75*k)))[:,None]; m=unit(m*(1-f_)+nt*f_)
        inv=np.linalg.inv(np.einsum("ij,jkl->ikl",X,M)); r=np.einsum("ikl,il->ik",inv,np.c_[z,np.ones(len(z))])[:,:3]; nr=unit(np.einsum("ikl,il->ik",inv[:,:3,:3],m))
        for v,q in zip(me.vertices,r-o0): v.co=q
        ob.vertex_groups.clear(); gs=[ob.vertex_groups.new(name=g+n) for g in G]+[ob.vertex_groups.new(name="chest")]
        for i in range(len(p)): [gs[j].add([i],float(X[i,j]),"REPLACE") for j in range(6) if X[i,j]>0]
        me.update(); me.normals_split_custom_set_from_vertices([tuple(q) for q in nr])
    bm.free(); rg.parent=body; rg.location=-P(PV["body"])        # the sleeves breathe with the chest
def bear_scarf(bm,N=72,K=20):
    """one soft roll of cloth round the neck"""
    R=[]
    for a in(6.28319*i/N for i in range(N)):
        w=.004*math.sin(3*a+.6)+.003*math.sin(5*a+2); R.append([bm.verts.new(P((math.sin(a)*(.275+(.088+w)*math.cos(b)),1.675+(.084+w)*math.sin(b)+.006*math.sin(2*a+1),.02+math.cos(a)*(.265+(.088+w)*math.cos(b))))) for b in(6.28319*k/K for k in range(K))])
    for u,v in zip(R,R[1:]+R[:1]):
        for k in range(K): bm.faces.new((u[k],u[(k+1)%K],v[(k+1)%K],v[k]))
def bear_face(d,cream):
    for s in(-1,1):
        n=side(s); spot("eye_"+n,"#1b1012",d,(s*.170,2.043,.42),.043,.041,lift=.0030); spot("brow_"+n,cream,d,(s*.172,2.158,.40),.106,.038,-s*.40,seg=36,rings=7,rise=.026)
    spot("mouth","#43261f",d,(0,1.858,.52),.046,.0095,shape=lambda c,s:(math.copysign(abs(c)**.8,c),math.copysign(abs(s)**.6,s)),lift=.0016,seg=24,rings=3)
if which.startswith("person_"): ROOT="guest"; root(ROOT); person(which[7]); settle(); (sit_down() if SEAT else None); print("SETTLED",which,SETTLED)
elif which=="bear_arms": ROOT="arms"; root(ROOT); bear_arms(True)
elif which=="guest_arms": ROOT="arms"; root(ROOT); guest_arms2(True)
elif which=="bear":
    ROOT="bear"; root(ROOT); fur,furD,cream,knit="#7c5a45","#664838","#dcc19a","#4d5f55"
    part("body",[ell((0,1.0,0),(.62,.744,.496)),*both(lambda s:path([(s*.14,1.59,.0),(s*.29,1.475,.0),(s*.39,1.32,.0)],[.170,.196,.20]))],knit,(0,.45,0),ROOT,voxel=.016,tris=7000,smooth=10)
    made("scarf","#b4553b",(0,.45,0),"body",bear_scarf)
    N=(0,1.72,.0)
    skin=bear_head(fur,cream,DARK,furD,N); bear_face(skin,cream)
    for s in(-1,1):
        n=side(s); part("leg_"+n,path([(s*.23,.44,0),(s*.24,.13,.0)],[.20,.155])+[ell((s*.24,.085,.075),(.150,.085,.205))],fur,(s*.23,.50,0),ROOT,voxel=.014,tris=1500,smooth=9)
    bear_clothes(); bear_arms(); bear_shoulders()
elif which=="guest": ROOT="guest"; root(ROOT); guest()
elif which=="fork":   # like the spoon: held at the origin, the end that touches the food towards -z
    ROOT="fork"; root(ROOT); tine=lambda x: path([(x*.75,-.004,-.212),(x,-.007,-.262),(x*.96,.002,-.325)],[.0078,.0078,.0058])
    part("fork_body",path([(0,0,.125),(0,0,-.05),(0,.004,-.195)],[.0125,.0100,.0090])+[ell((0,-.002,-.212),(.036,.0085,.026))]+tine(-.029)+tine(0)+tine(.029),"#cfd4d2",(0,0,0),ROOT,voxel=.0034,smooth=2,tris=1400)
elif which=="chopsticks":
    ROOT="chopsticks"; root(ROOT)
    for s in(-1,1): part("stick_"+side(s),path([(s*.031,0,.170),(s*.021,0,-.08),(s*.0095,0,-.335)],[.0112,.0098,.0066]),"#8a4a2c",(0,0,0),ROOT,voxel=.0034,smooth=2,tris=500)
else:   # spoon: held at the origin, bowl towards -z
    ROOT="spoon"; root(ROOT); part("spoon_body",path([(0,0,.125),(0,0,-.05),(0,.004,-.235)],[.0105,.0105,.0095])+[ell((0,-.002,-.285),(.038,.014,.052))],"#d9a25a",(0,0,0),ROOT,voxel=.0034,smooth=2,tris=1400,cut=[ell((0,.012,-.287),(.032,.017,.045))])
    part("spoon_well",[ell((0,-.0052,-.287),(.0275,.0035,.0395))],"#a5673a",(0,0,0),"spoon_body",voxel=.0034,smooth=1,tris=300)
bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=out,compress=True)
print("BUILT",which,"parts",len(bpy.data.objects),"tris",sum(len(p.vertices)-2 for o in bpy.data.objects if o.type=="MESH" for p in o.data.polygons))
