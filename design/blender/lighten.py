"""게임에 넣을 수 있게 면 수를 줄인다. 쓰는 법은 characters.py에 있다."""
import bpy,sys
src,out=sys.argv[-2:]; bpy.ops.wm.open_mainfile(filepath=src)
T=lambda o:sum(len(p.vertices)-2 for p in o.data.polygons)
M=[o for o in bpy.data.objects if o.type=="MESH"]; before=sum(map(T,M)); hair=[o for o in M if o.name.startswith(("hair","hat"))]; H=sum(map(T,hair))
for o in M:
    t=T(o)
    if o.name.startswith(("eye","cheek","mouth","nose","brow","sleeve","head")) and o.name!="head": continue      # the face is painted on, the sleeves carry the bones
    goal=max(400,7000*t/H) if o in hair else 5200 if o.name=="head" else 2600 if o.name in("bottom","top","scarf","hood") else 160 if o.name.startswith("button") else 500 if o.name.startswith(("shoe","collar","braid","bottom_hem","top_hem")) else 320
    if o.name=="head" or t<=goal*1.1: continue
    m=o.modifiers.new("light","DECIMATE"); m.ratio=goal/t
    with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o]): bpy.ops.object.modifier_apply(modifier="light")
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=out,compress=True); print("LIGHT",out.split("/")[-1],before,"->",sum(map(T,M)),"hair",H,"->",sum(map(T,hair)))
