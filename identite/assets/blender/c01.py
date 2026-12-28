"""C01 · 1 unité = 1 m. Avant -X. Lancer dans un Blender vierge en mode background."""
import bpy as b, bmesh, sys, json, math
from math import sin,cos,pi,copysign
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parents[2]
args=sys.argv[sys.argv.index('--')+1:]
block='block' in args
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
sc.world=b.data.worlds.new("Atelier")
def linear(v):return ((v+.055)/1.055)**2.4 if v>.04045 else v/12.92
def color(h):return [linear(int(h[i:i+2],16)/255) for i in [0,2,4]]+[1]
def paint(m,h,metal,rough):
    m.diffuse_color=color(h)
    node=m.node_tree.nodes.get('Principled BSDF')
    for k,v in zip(['Base Color','Metallic','Roughness'],[color(h),metal,rough]):node.inputs[k].default_value=v
def mat(n,h,metal=.3,rough=.3):
    m=b.data.materials.new(n)
    m.use_nodes=True
    paint(m,h,metal,rough)
    return m
body=mat('Laque','353535',.65,.24)
trim=mat('Filet','e68a48',.6,.24)
ink=mat('Marque','fff3dd',.22,.3)
rub=mat('Slick','232326',.04,.56)
coal=mat('Carbone','181a1d',.5,.35)
dark=mat('Ombre','09090a',.07,.62)
alloy=mat('Alu','898d90',.88,.21)
rim=mat('Jante','373538',.8,.26)
groups={}
def group(n,o):
    global g
    g=b.data.objects.new(n,None)
    sc.collection.objects.link(g)
    g.location=o
    g.empty_display_size=.06
    groups[n]=g
def obj(name,verts,faces,m,smooth=True,sub=0,bev=0):
    mesh=b.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    o=b.data.objects.new(name,mesh);sc.collection.objects.link(o)
    o.parent=g;o.location=-g.location
    mesh.materials.append(m)
    for p in mesh.polygons:p.use_smooth=smooth
    if sub:
        mod=o.modifiers.new('Profil','SUBSURF');mod.levels=mod.render_levels=sub
    if bev:
        mod=o.modifiers.new('Rayon','BEVEL');mod.width=bev;mod.segments=2
        o.modifiers.new('Normales','WEIGHTED_NORMAL')
    return o
def rings(n,rows,m,closed=False,**kw):
    k=len(rows[0]);l=len(rows)
    f=[(i*k+j,i*k+(j+1)%k,((i+1)%l)*k+(j+1)%k,((i+1)%l)*k+j) for i in range(l if closed else l-1) for j in range(k)]
    if not closed:f.extend([list(reversed(range(k))),list(range(k*(l-1),k*l))])
    return obj(n,sum(rows,[]),f,m,**kw)
def ang(k):return [j*2*pi/k for j in range(k)]
def powr(a,p):return copysign(abs(a)**p,a)
def loft(n,sections,m,p=.57,k=16,sub=2):
    rows=[]
    for x,w,lo,hi,*cy in sections:
        rows.append([(x,(cy or [0])[0]+w*powr(cos(t),p),(lo+hi)/2+(hi-lo)*.5*powr(sin(t),p)) for t in ang(k)])
    return rings(n,rows,m,sub=sub)
def rod(a,d,r,m,k=10,name='Tirant',flat=1):
    v=(Vector(d)-Vector(a)).normalized()
    u=v.orthogonal().normalized();w=u.cross(v)
    return rings(name,[[Vector(pt)+r*(cos(t)*u+sin(t)*w*flat) for t in ang(k)] for pt in [a,d]],m)
def box(n,x,y,z,l,w,h,m,be=.006,rot=0):
    return rings(n,[[(x+dx*cos(rot)-dz*sin(rot),y+dy,z+dx*sin(rot)+dz*cos(rot)) for dx,dz in [(-l/2,-h/2),(l/2,-h/2),(l/2,h/2),(-l/2,h/2)]] for dy in [-w/2,w/2]],m,smooth=False,bev=be)
def wheel(x,y,s,w):
    group(('AV' if x<0 else 'AR')+('G' if s<0 else 'D'),(x,y,.36))
    def lathe(n,p,m,k=64):
        rings(n,[[(x+r*cos(a),y+s*d,.36+r*sin(a)) for a in ang(k)] for r,d in p],m,True)
    h=w/2
    lathe('Pneumatique',[(.224,-h),(.29,-h-.008),(.33,-h),(.352,-h+.017),(.36,-h+.04),(.36,h-.04),(.352,h-.017),(.33,h),(.295,h+.009),(.25,h+.006),(.224,h)],rub)
    rod((x,y-s*h,.36),(x,y+s*(h-.02),.36),.226,rim,48,'Voile')
    if not block:details_wheel(x,y,s,h,lathe)
def main():
    group('Cellule',(0,0,.26))
    loft('Monocoque',[(-1.72,.13,.26,.51),(-1.65,.164,.25,.534),(-1.23,.235,.18,.59),(-.78,.31,.095,.64),(-.46,.353,.085,.625),(.18,.355,.072,.59),(.69,.26,.115,.545),(1.72,.14,.18,.45),(2.05,.11,.21,.405)],body)
    loft('Plancher',[(-.92,.28,.09,.13),(-.74,.72,.066,.132),(-.63,.795,.057,.127),(1.27,.77,.06,.113),(1.44,.68,.07,.132),(1.48,.46,.092,.146),(2.22,.45,.151,.208)],coal,.25,16,1)
    group('Nez',(-1.675,0,.4))
    loft('Museau',[(-2.688,.063,.133,.208),(-2.66,.102,.127,.225),(-2.53,.115,.13,.254),(-2.21,.125,.17,.353),(-1.89,.144,.244,.496),(-1.7,.164,.25,.532),(-1.65,.164,.25,.532)],body)
    group('Capot',(.79,0,.47))
    loft('Dorsale',[(.034,.137,.5,.95),(.08,.174,.47,1.015),(.21,.195,.38,1.02),(.58,.235,.25,.919),(1.24,.155,.235,.687),(1.73,.109,.275,.51),(2.01,.082,.326,.488)],body,.8)
    for s in [-1,1]:
        group('Ponton'+('G' if s<0 else 'D'),(.3,s*.48,.32))
        loft('Flanc',[(-.435,.154,.364,.566,s*.476),(-.393,.224,.299,.595,s*.496),(-.195,.25,.163,.61,s*.526),(.18,.276,.14,.568,s*.505),(.62,.27,.15,.461,s*.45),(1.02,.224,.13,.32,s*.362),(1.5,.112,.129,.251,s*.226),(1.83,.08,.153,.236,s*.166)],body,.55)
        if not block:pod(s)
        for x,w in [(-1.59,.316),(1.82,.398)]:wheel(x,s*(1-w/2),s,w)
    group('AileAV',(-2.472,0,.14))
    for j in range(4):
        rows=[]
        for y in [-.985,-.94,-.82,-.6,-.36,-.18,0,.18,.36,.6,.82,.94,.985]:
            t=abs(y)
            x=-2.815+j*.136+.15*t*t
            z=.075+j*(.04+.026*sin(pi*t))+.025*t*t
            l=.242 if not j else .153
            rows.append([(x+u*l,y,z+v) for u,v in [(0,0),(.09,-.016),(.45,-.009),(1,.027+j*.007),(.99,.039+j*.007),(.45,.016),(.1,.013)]])
        rings('Volet',rows,trim if j==3 else coal,sub=1)
    for s in [-1,1]:box('Derive',-2.37,s*.974,.157,.503,.023,.228,body,.011,.045)
    group('AileAR',(2.17,0,.73))
    for s in [-1,1]:
        box('Flasque',2.245,s*.51,.755,.499,.035,.444,body,.016,.06)
        rod((1.96,s*.106,.35),(2.254,s*.106,.797),.044,coal,10,flat=.38)
    box('Plan',2.174,0,.787,.357,1.027,.049,coal,.022,.216)
    box('DRS',2.376,0,.915,.228,1.025,.051,body,.021,.513)
    if not block:detail()
def studio():
    b.ops.object.camera_add()
    cam=sc.camera=b.context.object
    cam.data.lens=60
    cam.location=(-5.7,-8.4,3.8)
    cam.rotation_euler=(Vector((0,0,.415))-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.resolution_x=960;sc.render.resolution_y=480;sc.render.resolution_percentage=100
    sc.render.engine='BLENDER_WORKBENCH'
    sc.display.shading.color_type='SINGLE' if block else 'MATERIAL'
    sc.display.shading.show_cavity=True
    sc.render.filepath=str(root/'.work'/('block.png' if block else 'study.png'))
    b.ops.render.render(write_still=True)
    b.data.objects.remove(cam,do_unlink=True)
def details_wheel(x,y,s,h,lathe):
    def hoop(r,d,w,m):
        lathe('Cerclage',[(r-w,d),(r-w,d+.003),(r+w,d+.003),(r+w,d)],m)
    hoop(.306,h+.008,.0055,trim);hoop(.326,h+.002,.0017,ink)
    hoop(.225,h+.005,.005,alloy);hoop(.211,h+.001,.005,rim)
    hoop(.162,h-.018,.017,alloy)
    for i in range(12):
        t=i*pi/6
        for offset in [-.075,.075]:
            rod((x+.05*cos(t),y+s*h,.36+.05*sin(t)),(x+.215*cos(t+offset),y+s*h,.36+.215*sin(t+offset)),.009,rim,6,'Rayon')
    for radius,dep,m in [(.071,.006,coal),(.046,.018,alloy),(.034,.024,trim),(.019,.026,dark)]:
        rod((x,y+s*(h-.02),.36),(x,y+s*(h+dep),.36),radius,m,12,'Moyeu')
    for t in (0,pi):
        for j in range(7):
            a=t+j*.082
            box('Repère',x+.27*cos(a),y+s*(h+.009),.36+.27*sin(a),.024,.003,.014,ink,.0007,a+.3)
def pod(s):
    loft('Admission',[(-.447,.127,.398,.535,s*.488),(-.425,.174,.379,.559,s*.494),(-.328,.185,.347,.571,s*.51)],dark,.51,12,1)
    loft('Lèvre',[(-.509,.172,.536,.557,s*.496),(-.42,.225,.553,.58,s*.49),(-.31,.221,.564,.599,s*.498)],trim,.42,12,1)
    for j in range(8):
        x=.17+.061*j
        box('Ouïe',x,s*(.528-.009*j),.567-.199*(x-.17),.025,.217,.015,coal,.005,-.208)
    loft('Bandeau',[(-.385,.004,.42,.45,.671*s),(-.237,.007,.443,.49,.765*s),(.04,.008,.427,.47,.791*s),(.356,.012,.37,.407,.767*s),(.805,.007,.268,.286,.661*s),(1.24,.006,.178,.192,.443*s)],trim,.55,8,1)
    badge('CORDE',.009,s*.793,.349,(pi/2,0,0 if s<0 else pi),.117,ink)
    box('Sabot',.321,s*.753,.118,1.868,.018,.052,coal)
    box('Liseré',.324,s*.764,.134,1.872,.009,.009,trim,.002)
    for j in range(3):box('Déflecteur',-.592+j*.059,s*(.73-j*.058),.178,.026,.057,.14,coal,.004,.35)
def badge(text,x,y,z,rot,size,m):
    cu=b.data.curves.new('Lettrage','FONT')
    cu.body=text;cu.align_x='CENTER';cu.align_y='CENTER';cu.shear=.19;cu.size=size;cu.space_character=1.19
    cu.resolution_u=4;cu.extrude=.0006;cu.materials.append(m)
    o=b.data.objects.new('Insigne',cu);sc.collection.objects.link(o)
    o.location=Vector((x,y,z))-g.location;o.rotation_euler=rot;o.parent=g
    b.context.view_layer.objects.active=o;o.select_set(True);b.ops.object.convert(target='MESH');o.select_set(False)
def detail():
    global g
    g=groups['AileAV']
    for s in [-1,1]:
        box('Arrête',-2.37,s*.974,.271,.501,.025,.014,trim,.005,.045)
        box('Semelle',-2.35,s*.991,.053,.477,.051,.019,coal)
        for j in range(3):box('Guide',-2.58+j*.118,s*.42,.105+j*.05,.044,.017,.089,coal,.005,.5)
    badge('C O R D E',-2.672,0,.104,(0,-.13,-pi/2),.052,ink)
    g=groups['AileAR']
    for s in [-1,1]:
        badge('01',2.24,s*.53,.794,(pi/2,0,0 if s<0 else pi),.276,ink)
        box('Accent',2.246,s*.53,.607,.495,.005,.03,trim,.002,.058)
    box('Bord',2.476,0,.972,.031,1.054,.031,trim)
    box('Traverse',2.171,0,.431,.204,.891,.034,coal,.009,.21)
    badge('C O R D E',2.354,0,.937,(0.51,0,pi/2),.167,ink)
    g=groups['Nez']
    for s in [-1,1]:
        loft('Ruban',[(-2.66,.011,.187,.212,s*.089),(-2.47,.014,.219,.26,s*.102),(-2.16,.014,.295,.355,s*.113),(-1.912,.014,.405,.48,s*.125),(-1.661,.012,.431,.513,s*.143)],trim,.7,8,1)
    badge('01',-2.267,0,.354,(0,-.365,-pi/2),.143,ink)
    g=groups['Capot']
    loft('Conduit',[(.017,.11,.804,.95),(.053,.151,.765,.977),(.152,.136,.823,.95)],dark,.8,16,1)
    loft('Aileron dorsal',[(.136,.018,.932,1.012),(.38,.022,.861,.998),(1.4,.016,.553,.768),(1.684,.011,.441,.674),(1.52,.012,.476,.554)],body,.36,8,1)
    rod((.29,0,1.001),(1.665,0,.667),.012,trim,8)
    for s in [-1,1]:

        for i in range(3):box('Chevron',.304+.068*i,.165*s,.749,.037,.016,.19,trim,.004,-.36)
    group('Cockpit',(-.25,0,.6))
    loft('Baquet',[(-.681,.098,.581,.642),(-.558,.223,.539,.685),(-.242,.273,.533,.689),(.03,.24,.55,.72),(.097,.168,.553,.769)],dark,.56)
    box('Appui',-.004,0,.715,.102,.299,.112,coal,.038)
    rod((-.602,0,.606),(-.543,0,.839),.027,body)
    path=[(.143,-.301,.571),(-.119,-.314,.778)]+[(-.122-.43*cos(t),.312*sin(t),.831+.014*cos(t)) for t in [i*pi/24 for i in range(-12,13)]]+[(-.119,.314,.778),(.143,.301,.571)]
    rows=[]
    for j,pt in enumerate(path):
        vec=(Vector(path[min(j+1,len(path)-1)])-Vector(path[max(0,j-1)])).normalized()
        u=vec.cross(Vector((0,0,1))).normalized();v=vec.cross(u)
        rows.append([Vector(pt)+.028*(cos(t)*u+sin(t)*v) for t in ang(10)])
    rings('Halo',rows,body,sub=1)
    for s in [-1,1]:
        rod((-.55,.251*s,.556),(-.41,.532*s,.705),.013,coal)
        box('Rétro',-.407,s*.553,.706,.087,.17,.061,trim,.021)
        box('Miroir',-.361,s*.553,.706,.006,.133,.041,alloy,.0015)
    group('Moteur',(1.13,0,.28))
    box('Carter',1.25,0,.307,1.158,.277,.233,rim,.039)
    for s in [-1,1]:
        for j in range(4):
            x=.789+j*.142
            rod((x,s*.072,.26),(x,s*.131,.431),.064,alloy,10)
            rod((x,s*.13,.392),(1.698,s*.096,.319),.031,coal,8)
        box('Culasse',1.009,s*.135,.442,.591,.097,.045,coal)
    rod((1.77,0,.43),(2.24,0,.452),.071,alloy,24)
    rod((2.24,0,.452),(2.245,0,.452),.059,dark,24)
    for s in [-1,1]:
        for x in [-1.59,1.82]:
            group(('TrainAV' if x<0 else 'TrainAR')+('G' if s<0 else 'D'),(x,s*.497,.347))
            for z in [.233,.477]:
                for j in [-1,1]:
                    rod((x+(.251 if x<0 else .222)*j,.125*s,z+.022),(x,.756*s,z),.026,coal,8,flat=.54)
            rod((x-.213,.151*s,.49),(x+.06,.725*s,.218),.018,alloy)
            rod((x+.05,.143*s,.363),(x,.735*s,.36),.021,coal)
            rod((x,.623*s,.36),(x,.711*s,.36),.139,coal,24)
            rod((x,.609*s,.36),(x,.649*s,.36),.094,alloy,20)
    g=groups['Cellule']
    for i in range(-3,4):box('Diffuseur',2.009,i*.123,.124,.502,.013,.141,coal,.004,.128)
    for i in range(3):rod((-1.021+.079*i,0,.563),(-1.001+.079*i,0,.734-.04*i),.006,coal,6)
def assemble():
    # Un maillage multi-matière par pivot pour le web.
    b.ops.object.select_all(action='DESELECT')
    for key,pivot in groups.items():
        parts=list(pivot.children)
        for ob in parts:ob.select_set(True)
        b.context.view_layer.objects.active=parts[0]
        b.ops.object.convert(target='MESH')
        if len(parts)>1:b.ops.object.join()
        ob=b.context.object
        ob.name='Surface_'+key
        b.ops.object.transform_apply(location=True,rotation=True,scale=True)
        b.ops.object.select_all(action='DESELECT')
    b.context.view_layer.update()
def export():
    glb=str(root/'assets/models/C01.glb')
    b.ops.wm.save_as_mainfile(filepath=str(root/'assets/blender/C01.blend'))
    b.ops.export_scene.gltf(filepath=glb,export_format='GLB',export_animations=False,export_texcoords=False)
    def audit():
        points=[o.matrix_world@v.co for o in sc.objects if o.type=='MESH' for v in o.data.vertices]
        return dict(dimensions=[round(max(p[i] for p in points)-min(p[i] for p in points),4) for i in range(3)],triangles=sum(len(p.vertices)-2 for o in sc.objects if o.type=='MESH' for p in o.data.polygons),pivots=sorted(o.name for o in sc.objects if o.type=='EMPTY'))
    original=audit()
    b.ops.object.select_all(action='SELECT');b.ops.object.delete()
    b.ops.import_scene.gltf(filepath=glb)
    b.context.view_layer.update()
    check=audit()
    (root/'comparisons/geometry.json').write_text(json.dumps([original,check],indent=2))
    print(original,check)
    assert original==check


main()
if not block:assemble()
if 'export' in args:export()
else:studio()




