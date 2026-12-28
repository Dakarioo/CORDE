import bpy as b, sys, json
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[2]
sc=b.context.scene
def tint(h):
    return [((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in [1,3,5]]+[1]
def aim(o,t=(0,0,.4)):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(p,energy,size,height):
    b.ops.object.light_add(type='AREA',location=p)
    l=b.context.object;l.data.shape='RECTANGLE';l.data.size=size;l.data.size_y=height;l.data.energy=energy
    aim(l)
    return l
key=lamp((-1.4,-3,5.7),580,6,2.1)
rim=lamp((1.1,3.8,2.5),840,5.7,.65)
strip=lamp((1,0,4.35),620,4.5,.57)
fill=lamp((-5,0,1.3),240,2,2)
sc.world.color=(.28,.28,.28)
sc.render.engine='CYCLES'
try:
    prefs=b.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for dev in prefs.devices:dev.use=(dev.type=='OPTIX')
    if any(d.use for d in prefs.devices):sc.cycles.device='GPU'
except Exception as e: print(e)
sc.cycles.samples=16;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.render.resolution_x=1440;sc.render.resolution_y=824;sc.render.resolution_percentage=100
sc.render.film_transparent=True
sc.render.image_settings.color_mode='RGBA'
b.ops.object.camera_add()
cam=sc.camera=b.context.object
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.004))
floor=b.context.object;floor.is_shadow_catcher=True
for f in sorted((root/'directions').glob('*/direction.json')):
    d=json.loads(f.read_text(encoding='utf-8-sig'))
    i=d['id']
    if '--' in sys.argv and i not in sys.argv[sys.argv.index('--')+1:]: continue
    for name,h in zip(['Laque','Filet','Marque','Jante'],d['livery']):
        bs=b.data.materials[name].node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=tint(h)
        if name=='Laque':
            bs.inputs['Metallic'].default_value=d['metal'];bs.inputs['Roughness'].default_value=d['rough']
            bs.inputs['Coat Weight'].default_value=.36
    sign=1 if d['camera'][1]<0 else -1
    key.location.y=-3*sign;rim.location.y=3.8*sign;aim(key);aim(rim)
    rim.data.color=tint(dict(A='#ffdeb8',B='#d5e0ff',C='#ffdd98',D='#e9f2ff',E='#ff5a2a',F='#d4edff')[i])[:3]
    rim.data.energy=1550 if i in 'BCE' else 890
    key.data.energy={'A':690,'B':510,'C':540,'D':780,'E':540,'F':660}[i]
    if i=='F':
        floor.hide_render=True
        for o in sc.objects:
            if o.type!='EMPTY':continue
            n=o.name
            s=1 if n.endswith('D') else -1
            if n[:2] in ['AV','AR']:o.location.y+=s*.57
            if n.startswith('Ponton'):o.location+=Vector((0,s*.34,.26))
            if n.startswith('Train'):o.location.y+=s*.25
            o.location+=Vector(dict(AileAV=(-.59,0,0),AileAR=(.48,0,.51),Cockpit=(0,0,.56),Capot=(.28,0,.92),Nez=(-.19,0,.21)).get(n,(0,0,0)))
    cam.location=d['camera']
    aim(cam,(0,0,.65 if i=='F' else .42))
    cam.data.lens=48;cam.data.shift_x=cam.data.shift_y=0
    b.context.view_layer.update()
    points=[o.matrix_world@v.co for o in sc.objects if o.type=='MESH' and o!=floor for v in list(o.data.vertices)[::4]]
    def bounds():
        xy=[world_to_camera_view(sc,cam,p) for p in points]
        return [(min(a[j] for a in xy),max(a[j] for a in xy)) for j in [0,1]]
    (x,X),(y,Y)=bounds()
    cam.data.lens*=min(.935/(X-x),.896/(Y-y))
    (x,X),(y,Y)=bounds()
    cam.data.shift_x=(x+X-1)/2;cam.data.shift_y=(y+Y-1)*.5*824/1440
    sc.render.filepath=str(root/'.work'/f'{i}.png')
    b.ops.render.render(write_still=True)


