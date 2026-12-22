"""Shared dog builder. Sculpt and rig tables use millimetres, Blender uses metres."""
from pathlib import Path
import math
from math import sin, cos, pi
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[2]
scene = bpy.context.scene
V = Vector


def start(breed):
    global work, target
    work = ROOT / 'concepts' / breed / 'work'
    work.mkdir(exist_ok=True, parents=True)
    target = ROOT / 'public/assets/models' / (breed + '.glb')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'


def select(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def mesh(name, points, faces, mat=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(np.asarray(points)*.001, [], faces)
    data.update()
    o = bpy.data.objects.new(name, data)
    scene.collection.objects.link(o)
    if mat:
        data.materials.append(mat)
        data.polygons.foreach_set('use_smooth', np.ones(len(data.polygons), bool))
    return o


def orient(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(o.data)
    bm.free()


def apply(o, kind, **kwargs):
    select(o)
    m = o.modifiers.new(kind, kind)
    for k,v in kwargs.items():
        setattr(m,k,v)
    bpy.ops.object.modifier_apply(modifier=m.name)


def smooth_min(a,b,k):
    return np.minimum(a,b) - np.maximum(k-np.abs(a-b),0)**2/(4*k)


class Clay:
    """Local implicit primitives with polynomial fillets. Surface nets put one
    vertex per crossed cell at the mean of its edge intersections."""
    def __init__(self, low, high, pitch):
        self.low = np.array(low)
        self.pitch = pitch
        self.field = np.full(np.ceil((np.array(high)-low)/pitch).astype(int), 1000, 'f')

    def dab(self, center, radii, blend=5, angle=0, cut=False, tilt=0):
        a,b = np.radians([angle,tilt])
        rot = np.array([[cos(b),-sin(b),0],[sin(b),cos(b),0],[0,0,1]]) @ np.array(
            [[1,0,0],[0,cos(a),-sin(a)],[0,sin(a),cos(a)]])
        extent = np.abs(rot) @ (np.array(radii)*(1+(blend+3*self.pitch)/min(radii)))
        lo = np.maximum(0, np.floor((center-extent-self.low)/self.pitch).astype(int))
        hi = np.minimum(self.field.shape, np.ceil((center+extent-self.low)/self.pitch).astype(int))
        region = tuple(map(slice,lo,hi))
        xyz = np.ix_(*[np.arange(i,j,dtype='f')*self.pitch+l-c
                       for i,j,l,c in zip(lo,hi,self.low,center)])
        d = 0
        for axis,r in zip(rot.T,radii):
            t = sum(p*float(v) for p,v in zip(xyz,axis) if v)
            d = d + (t/float(r))**2
        d = (np.sqrt(d)-1)*float(min(radii))
        f = self.field[region]
        f[:] = -smooth_min(-f,d,blend) if cut else smooth_min(f,d,blend)

    def surface(self,name,mat,limit=0,smoothing=3):
        f = self.field
        # Diagonally touching solids on a grid face would share a non-manifold
        # edge in the dual. Erode the shallower negative sample in each tie.
        for _ in range(12):
            inside = f < 0
            changed=False
            for i in range(3):
                plane=np.moveaxis(inside,i,0)
                a,b=plane[:,:-1,:-1],plane[:,1:,1:]
                c,d=plane[:,:-1,1:],plane[:,1:,:-1]
                ambiguous=np.argwhere((a==b)&(c==d)&(a!=c))
                field=np.moveaxis(f,i,0)
                for u,v,w in ambiguous:
                    square=field[u,v:v+2,w:w+2]
                    if ((square<0).sum()==2 and (square[0,0]<0)==(square[1,1]<0)):
                        j,k=np.unravel_index(np.where(square<0,square,-np.inf).argmax(),(2,2))
                        square[j,k]=self.pitch*.12
                        changed=True
            if not changed:
                break
        else:
            raise ValueError('Unresolved ambiguous voxels')
        edges = []
        # Four incident cells, wound around each axis.
        offsets = np.array([[0,0,0],[0,-1,0],[0,-1,-1],[0,0,-1]])
        for i in range(3):
            a,b = [tuple(slice(v,None if v else -1) if j==i else slice(None)
                         for j in range(3)) for v in (0,1)]
            ijk = np.array(np.nonzero(inside[a]!=inside[b])).T
            q = ijk[:,None,:]+np.roll(offsets,i,axis=1)
            idx = tuple(ijk.T)
            left,right = f[a][idx], f[b][idx]
            q[left>0] = q[left>0,::-1]
            p = ijk.astype(float)
            p[:,i] += left/(left-right)
            edges.append((np.ravel_multi_index(tuple(q.transpose(2,0,1)),f.shape),p))
        ids,inv = np.unique(np.concatenate([e[0] for e in edges]).ravel(),return_inverse=True)
        p = np.concatenate([e[1] for e in edges])
        pts = np.array([np.bincount(inv,np.repeat(v,4)) for v in p.T]).T / np.bincount(inv)[:,None]
        o = mesh(name,pts*self.pitch+self.low,inv.reshape(-1,4),mat)
        if smoothing:
            apply(o,'SMOOTH',factor=.64,iterations=smoothing)
        if limit and len(o.data.polygons)>limit:
            apply(o,'DECIMATE',ratio=limit/len(o.data.polygons),use_collapse_triangulate=True)
        return o


def loft(name,rings,mat=None):
    n = len(rings[0])
    faces = [(j+i,j+(i+1)%n,j+n+(i+1)%n,j+n+i)
             for j in range(0,(len(rings)-1)*n,n) for i in range(n)]
    faces += [tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))]
    o = mesh(name,np.reshape(rings,(-1,3)),faces,mat)
    orient(o)
    return o


def ellipse(center,radii,n=16):
    x,y,z = center
    a,b = radii
    return [(x+a*cos(t*2*pi/n),y+b*sin(t*2*pi/n),z) for t in range(n)]


def oval(name,center,radii,mat,n=20,m=12,angle=0):
    a,b,c = radii
    r = Matrix.Rotation(math.radians(angle),3,'X')
    return loft(name,[[V(center)+r@V(p) for p in ellipse((0,0,c*sin(t)),(a*cos(t),b*cos(t)),n)]
                      for t in np.linspace(-1.52,1.52,m)],mat)


def join(parts,name):
    select(parts[0])
    for o in parts:
        o.select_set(True)
    bpy.ops.object.join()
    parts[0].name = name
    return parts[0]


def material(name,color,rough=.65):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*color,1)
    bs.inputs['Roughness'].default_value = rough
    return m


def colors(o,values):
    c = o.data.color_attributes.new(name='Paint',type='FLOAT_COLOR',domain='POINT')
    c.data.foreach_set('color',np.column_stack((values,np.ones(len(values)))).astype('f').ravel())
    m = o.data.materials[0]
    nt = m.node_tree
    if not nt.nodes.get('Paint'):
        v = nt.nodes.new('ShaderNodeVertexColor')
        v.name = v.layer_name = 'Paint'
        nt.links.new(v.outputs[0],nt.nodes.get('Principled BSDF').inputs['Base Color'])


def points(o):
    p = np.empty(len(o.data.vertices)*3,'f')
    o.data.vertices.foreach_get('co',p)
    return p.reshape(-1,3)*1000


def armature(joints):
    global rig
    data = bpy.data.armatures.new('Skeleton')
    rig = bpy.data.objects.new('Dog',data)
    scene.collection.objects.link(rig)
    select(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    def chain(parent, names, path):
        for name,start,end in zip(names,path,path[1:]):
            bone = data.edit_bones.new(name)
            bone.head, bone.tail = V(start)*.001,V(end)*.001
            if parent:
                bone.parent = data.edit_bones[parent]
            parent = name
    chain(None,['root'],[(0,0,0),(0,0,90)])
    chain('root',['pelvis'],joints['pelvis'])
    chain('pelvis',['spine','chest','neck','head'],joints['body'])
    chain('head',['jaw','tongue'],joints['jaw'])
    chain('pelvis',[f'tail_{i+1}' for i in range(6)],joints['tail'])
    for s,side in [(1,'l'),(-1,'r')]:
        for part,parent in [('ear','head'),('eye','head'),('front','root'),('hind','root')]:
            path = np.array(joints[part])*[s,1,1]
            names = [f'{part}_{side}_{i+1}' for i in range(len(path)-1)]
            chain(parent,[f'eye_{side}'] if part=='eye' else names,path)
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig


def skin(o,weights):
    if isinstance(weights,str):
        o.vertex_groups.new(name=weights).add(list(range(len(o.data.vertices))),1,'REPLACE')
    else:
        groups = [o.vertex_groups.new(name=name) for name in weights]
        w = np.array(list(weights.values())).T
        top = np.argsort(-w,axis=1)[:,:4]
        w = np.take_along_axis(w,top,axis=1)
        w /= w.sum(axis=1,keepdims=True)
        for i,(bones,values) in enumerate(zip(top.tolist(),w.tolist())):
            for b,value in zip(bones,values):
                if value>0:
                    groups[b].add([i],value,'REPLACE')
    o.parent = rig
    o.modifiers.new('Skin','ARMATURE').object = rig
    return o


def ramp(x,a,b):
    t = np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


def split(w,parent,child,mask):
    w[child] = w[parent]*mask
    w[parent] = w[parent]*(1-mask)


def leg_weights(w,joints,z,leg,side,mask,knee_width,ankle_width):
    """Blend the shoulder or hip only inside a breed-specific mask. Lower
    legs are independent of the spine and pelvis, even when the dog leans.
    """
    prefix=leg+'_'+side+'_'
    split(w,'trunk',prefix+'1',mask)
    for i,width in [(1,knee_width),(2,ankle_width)]:
        height=joints[leg][i][2]
        split(w,prefix+str(i),prefix+str(i+1),ramp(z,height+width,height-width))


def tail_weights(w,joints,p):
    """Blend over four neighbouring bones to avoid creasing a thick plume.
    Use transverse slices for a hanging tail, local projections for a curl.
    """
    path=np.array(joints['tail'],float)
    axis=path[-1]-path[0]
    stops=path@axis
    if np.all(np.diff(stops)>0):
        along=np.interp(p@axis,stops,np.arange(7))
    else:
        distance=np.full(len(p),np.inf)
        along=np.zeros(len(p))
        for i,(start,end) in enumerate(zip(path,path[1:])):
            axis=end-start
            t=np.clip(((p-start)@axis)/(axis@axis),0,1)
            d=np.sum((p-start-t[:,None]*axis)**2,axis=1)
            along=np.where(d<distance,i+t,along)
            distance=np.minimum(d,distance)
    # Uniform cubic B-spline, extending the first and last weights to the ends.
    for i in range(-2,8):
        d=np.abs(along-.5-i)
        f=np.where(d<1,4-6*d*d+3*d**3,np.maximum(0,2-d)**3)/6
        bone='tail_'+str(min(6,max(1,i+1)))
        w[bone]=w.get(bone,0)+w['tail']*f
    del w['tail']


def shapes(o,changes):
    o.shape_key_add(name='Basis')
    base = np.empty(len(o.data.vertices)*3,'f')
    o.data.vertices.foreach_get('co',base)
    rest = points(o)
    for name,xyz in zip(('blink','soft','worry'),changes):
        k = o.shape_key_add(name=name,from_mix=False)
        k.value=0
        k.data.foreach_set('co',base+((xyz-rest)*.001).astype('f').ravel())


def zone(name,bone,parts):
    o = join(parts,'zone_'+name) if len(parts)>1 else parts[0]
    o.name = 'zone_'+name
    o.parent = rig
    o.parent_type = 'BONE'
    o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = Matrix.Identity(4)
    o.hide_render = True
    return o


def export():
    bpy.ops.object.select_all(action='SELECT')
    # Blender 5.3's default position quantization collapses small faces
    # around the eyes, claws and lips. Preserve sub-micron detail.
    from io_scene_gltf2.io.exp import meshopt
    from unittest.mock import patch
    with patch.object(meshopt,'EXP_FILTER_BITS',22):
        bpy.ops.export_scene.gltf(
            filepath=str(work/target.name),export_animations=False,
            export_meshopt_compression_enable=True,export_morph_normal=True,
            export_try_sparse_sk=True,export_image_format='WEBP',
            export_vertex_color='ACTIVE',export_yup=True)
    check(work/target.name)
    (work/target.name).replace(target)
    print('Exported',target,target.stat().st_size,flush=True)


def rotate(name,angle,axis):
    b=rig.pose.bones[name]
    basis=b.bone.matrix_local.to_3x3()
    b.rotation_quaternion=(basis.inverted()@Matrix.Rotation(math.radians(angle),3,axis)@basis).to_quaternion()


def contact(coat,face,body,height,draft=False,wag=(35,15,20)):
    scene.render.resolution_percentage=100
    size=330 if draft else 620
    scene.render.resolution_x=scene.render.resolution_y=size
    scene.cycles.samples=2 if draft else 10
    scene.cycles.max_bounces=3
    scene.cycles.use_denoising=True
    scene.world.color=(.11,.12,.15)
    scene.world.use_nodes=False
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.001))
    floor=bpy.context.object
    slate=material('Slate',(.004,.005,.007))
    slate_bs=slate.node_tree.nodes.get('Principled BSDF')
    slate_bs.inputs['Emission Color'].default_value=(.023,.026,.032,1)
    slate_bs.inputs['Emission Strength'].default_value=.6
    slate_bs.inputs['Specular IOR Level'].default_value=.22
    floor.data.materials.append(slate)
    def light(loc,power,color,width):
        bpy.ops.object.light_add(type='AREA',location=loc)
        l=bpy.context.object
        l.rotation_euler=(V((0,0,.5))-l.location).to_track_quat('-Z','Y').to_euler()
        l.data.energy=power
        l.data.color=color
        l.data.shape='DISK'
        l.data.size=width
    light((1,-1.65,2.1),72,(1,.87,.73),1.35)
    light((-1.2,-1.4,1),25,(.76,.85,1),1)
    light((-.8,1.4,1.6),77,(.77,.85,1),1)
    light((.5,-1.3,1.55),11,(1,.99,.95),.24)
    bpy.ops.object.camera_add()
    camera=scene.camera=bpy.context.object
    camera.data.type='ORTHO'
    sheet=np.zeros((2*size,5*size,4),'f')
    for i,(angle,elev,scale) in enumerate([(0,6,1.11),(86,6,1.29),(138,10,1.23),
                        (55,7,1.19),(65,12,1.37),(28,5,.407),(22,5,.407),(22,5,.407),(22,5,.407),(51,4,.42)]):
        for k in coat.data.shape_keys.key_blocks[1:]:
            k.value=0
        if i in (6,7,8):
            coat.data.shape_keys.key_blocks[i-5].value=1
        rotate('jaw',25 if i==9 else 0,'X')
        # Same model-space lift and travelling sideways wave used in Dog.ts.
        lift,curl,amplitude=wag
        for j in range(6):
            name=f'tail_{j+1}'
            b=rig.pose.bones[name]
            basis=b.bone.matrix_local.to_3x3()
            raised=Matrix.Rotation(math.radians(curl if j else lift),3,'X')
            axis=V((1,0,0)).cross(raised@b.bone.vector).normalized()
            swing=amplitude*sin(1.5-j*.42)*(.3 if j else 1)
            rotation=Matrix.Rotation(math.radians(swing),3,axis)@raised
            b.rotation_quaternion=((basis.inverted()@rotation@basis).to_quaternion()
                                   if i==4 else (1,0,0,0))
        a,e=map(math.radians,(angle,elev))
        v=V((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
        camera.location=V(face if i>=5 else body)+v*4
        camera.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale=height*scale
        file=work/f'view{i}.png'
        scene.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
        im=bpy.data.images.load(str(file),check_existing=False)
        sheet[(1-i//5)*size:(2-i//5)*size,i%5*size:(i%5+1)*size]=np.asarray(im.pixels[:]).reshape(size,size,4)
        bpy.data.images.remove(im)
    im=bpy.data.images.new('Contact',size*5,size*2)
    im.pixels.foreach_set(sheet.ravel())
    im.filepath_raw=str(work/'draft.png' if draft else work.parent/'plain-contact.png')
    im.file_format='PNG'
    im.save()


def unwrap(o):
    select(o)
    o.data.uv_layers.new(name='Atlas')
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(63),island_margin=.0025,
                             margin_method='FRACTION',scale_to_bounds=True)
    bpy.ops.object.mode_set(mode='OBJECT')


def detail_copy(low, levels=1):
    """Start a static detail sculpt before rigging the game mesh."""
    high=low.copy()
    high.data=low.data.copy()
    for i,m in enumerate(high.data.materials):
        high.data.materials[i]=m.copy()
    scene.collection.objects.link(high)
    high.name='Detail'
    if levels:
        apply(high,'SUBSURF',levels=levels)
    return high


def coat_maps(low,high=None,size=2048,distance=.016):
    """Use an independent textured source for selected-to-active baking.
    With no detail sculpt, supply flat maps and retain the painted vertices.
    The high object must have its own materials, independent of low.
    """
    mat=low.data.materials[0]
    nt=mat.node_tree
    bs=nt.nodes.get('Principled BSDF')
    baking=high is not None
    if baking:
        scene.cycles.samples=2
        select(low)
        high.select_set(True)
    maps={}
    for channel,kind,flat in [('Base Color','DIFFUSE',(1,1,1)),('Normal','NORMAL',(.5,.5,1)),
                              ('Roughness','ROUGHNESS',(.72,.72,.72))]:
        im=bpy.data.images.new(channel,size,size)
        if kind!='DIFFUSE':
            im.colorspace_settings.name='Non-Color'
        im.generated_color=(*flat,1)
        node=nt.nodes.new('ShaderNodeTexImage')
        node.image=im
        nt.nodes.active=node
        maps[channel]=node
        if baking:
            bpy.ops.object.bake(type=kind,use_selected_to_active=True,
                cage_extrusion=distance,max_ray_distance=distance*2,
                pass_filter={'COLOR'},margin=max(2,size//512),normal_space='TANGENT')
        im.filepath_raw=str(work/(channel+'.png'))
        im.file_format='PNG'
        im.save()
    if baking:
        # Colour is baked into the map. Avoid multiplying it by the source
        # vertex colours again when exporting the low-resolution surface.
        for attr in list(low.data.color_attributes):
            low.data.color_attributes.remove(attr)
        bpy.data.objects.remove(high,do_unlink=True)
    for channel,node in maps.items():
        output=node.outputs[0]
        if channel=='Normal':
            normal=nt.nodes.new('ShaderNodeNormalMap')
            nt.links.new(output,normal.inputs['Color'])
            output=normal.outputs[0]
        if channel=='Base Color' and not baking:
            mix=nt.nodes.new('ShaderNodeMixRGB')
            mix.blend_type='MULTIPLY'
            mix.inputs[0].default_value=1
            nt.links.new(output,mix.inputs[1])
            nt.links.new(nt.nodes['Paint'].outputs[0],mix.inputs[2])
            output=mix.outputs[0]
        nt.links.new(output,bs.inputs[channel])


def topology(name,p,tri):
    # Weld UV and material seams before testing the directed edges of each shell.
    pos,remap=np.unique(p,axis=0,return_inverse=True)
    faces=remap.ravel()[tri]
    n=len(pos)
    a,b=faces.ravel(),np.roll(faces,1,axis=1).ravel()
    edges=np.unique(a*n+b)
    assert len(edges)==len(a) and np.array_equal(edges,np.sort(b*n+a)),name
    labels=np.arange(n)
    for _ in range(100):
        last=labels.copy()
        np.minimum.at(labels,a,labels[b])
        labels=labels[labels]
        if np.array_equal(last,labels):
            break
    _,island=np.unique(labels[faces[:,0]],return_inverse=True)
    A,B,C=pos[faces].astype(float).transpose(1,0,2)
    areas=np.cross(B-A,C-A)
    volumes=np.bincount(island,weights=np.sum(areas*A,axis=1))/6
    assert np.all(volumes>0) and np.all(np.linalg.norm(areas,axis=1)>0),name
    return len(volumes)


def check(path):
    """Read actual GLB bytes, including split UV vertices, in game coordinates."""
    import json,struct
    raw=path.read_bytes()
    magic,version,length,jslen=struct.unpack_from('<4sIII',raw)
    assert magic==b'glTF' and version==2 and length==len(raw)<=5_000_000
    d=json.loads(raw[20:20+jslen])
    nodes=d['nodes']
    parents={nodes[i]['name']:n['name'] for n in nodes for i in n.get('children',[])}
    joints=[nodes[i]['name'] for i in d['skins'][0]['joints']]
    assert len(d['skins'])==1 and len(joints)==32 and not d.get('animations')
    assert set(joints)==set(rig.data.bones.keys())
    for b in rig.data.bones:
        assert parents[b.name]==(b.parent.name if b.parent else rig.name)
    zones=dict(head='head',ears='head',chin='head',chest='chest',back='spine',rump='pelvis',
               belly='spine',paws='root',tail='tail_2')
    assert {k[5:]:v for k,v in parents.items() if k.startswith('zone_')}==zones
    from types import SimpleNamespace
    from io_scene_gltf2.io.imp.gltf2_io_binary_meshopt import MeshoptDecoder
    views=[SimpleNamespace(extensions=v.get('extensions',{})) for v in d['bufferViews']]
    binary=memoryview(raw)[28+jslen:]
    gltf=SimpleNamespace(data=SimpleNamespace(buffer_views=views),buffers={0:binary})
    def read(index):
        a=d['accessors'][index]
        v=d['bufferViews'][a['bufferView']]
        t={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        size={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        start=v.get('byteOffset',0)
        buf=binary[start:start+v['byteLength']]
        if 'EXT_meshopt_compression' in v.get('extensions',{}):
            buf=MeshoptDecoder.get_buffer_view(gltf,a['bufferView'])
        return np.frombuffer(buf,t,a['count']*size,a.get('byteOffset',0)).reshape(-1,size)
    total=0
    for node in nodes:
        if 'mesh' not in node:
            continue
        name=node['name']
        m=d['meshes'][node['mesh']]
        for prim in m['primitives']:
            attrs=prim['attributes']
            p=read(attrs['POSITION'])
            faces=read(prim['indices']).reshape(-1,3)
            assert np.isfinite(p).all() and len(np.unique(faces))==len(p)
            shells=topology(name,p,faces)
            if name.startswith('zone_'):
                assert len(faces)<=300 and 'material' not in prim and 'skin' not in node
                assert shells=={'zone_paws':4,'zone_ears':2}.get(name,1)
                continue
            total+=len(faces)
            assert node['skin']==0 and 'JOINTS_1' not in attrs
            ids=read(attrs['JOINTS_0'])
            w=read(attrs['WEIGHTS_0'])
            assert w.shape==(len(p),4) and np.allclose(w.sum(axis=1),1) and w.min()>=0
            assert ids.max()<32 and p[:,1].min()>=-1e-5
            mat=d['materials'][prim['material']]['name']
            if mat=='coat':
                assert m['extras']['targetNames']==['blink','soft','worry']
                assert len(prim['targets'])==3 and not any(m.get('weights',[]))
                assert 'TEXCOORD_0' in attrs
                for side in (-1,1):
                    for end in (-1,1):
                        assert abs(p[(p[:,0]*side>0)&(p[:,2]*end>0),1].min())<.001
            if mat=='eye' or name=='Tongue':
                bone='tongue' if mat!='eye' else ('eye_l' if p[:,0].mean()>0 else 'eye_r')
                assert np.all(ids[w>0]==joints.index(bone))
    assert not any(m['name'] not in ('eye','mouth','coat','claw','nose') for m in d['materials'])
    assert 80000<=total<=120000
    assert len(d['images'])>=3 and all(i['mimeType']=='image/webp' for i in d['images'])
    print('Checked',total,'triangles, 32 bones, 9 zones and three morphs.',flush=True)
