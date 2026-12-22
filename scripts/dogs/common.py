"""One Blender process per breed, from the project root. Replace DOG with its id.
Quick preview: blender -b --factory-startup --python-exit-code 1 -P scripts/dogs/DOG.py -- --draft
Full asset:    blender -b --factory-startup --python-exit-code 1 -P scripts/dogs/DOG.py --

1. start(id), create materials and call armature(joints). Coordinates in mm,
   Z up, -Y forward. Give paths pelvis(2), body(5), jaw(3), tail(7), and
   left ear(3), eye(2), front(4), hind(4). Use resample for short tails.
2. Sculpt Clay.dab volumes. groomed(clay,coat,groom) calls your Fur callback
   (ray, lock, spiral or zero-depth engraving). Refine and reduce_body.
3. assemble_coat bakes your linear paint(points, body_count) and joins
   articulated extras. Set shapes and skin, then add face parts and zones.
4. export() checks, compresses and tests. contact() takes framing in metres.
   Skip export for --draft and contact for --quick. Each step can be replaced
   in the breed script. Intermediates live under concepts/<id>/work.
"""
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
    if not breed.isidentifier() or not breed.isascii():
        raise ValueError('Expected a single breed identifier')
    work = ROOT / 'concepts' / breed / 'work'
    work.mkdir(exist_ok=True, parents=True)
    target = ROOT / 'public/assets/models' / (breed + '.glb')
    target.parent.mkdir(parents=True,exist_ok=True)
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


def resample(path,segments=6):
    """Even spacing by arc length, including both endpoints."""
    path=np.asarray(path,float)
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    if arc[-1]<=0:
        raise ValueError('Zero length chain')
    return np.column_stack([np.interp(np.linspace(0,arc[-1],segments+1),arc,v) for v in path.T])


def chain_position(p,path):
    """Continuous bone index at the nearest point of a curved chain."""
    along=np.zeros(len(p))
    distance=np.full(len(p),np.inf)
    for i,(start,end) in enumerate(zip(path,path[1:])):
        axis=end-start
        t=np.clip(((p-start)@axis)/(axis@axis),0,1)
        d=np.sum((p-start-t[:,None]*axis)**2,axis=1)
        along=np.where(d<distance,i+t,along)
        distance=np.minimum(d,distance)
    return along


def ear_weights(w,joints,p,side,mask):
    """Use a part mask for hanging pinnae so nearby cheeks stay on head."""
    path=np.asarray(joints['ear'])*[1 if side=='l' else -1,1,1]
    a=chain_position(p,path)
    prefix='ear_'+side+'_'
    split(w,'head',prefix+'1',mask)
    split(w,prefix+'1',prefix+'2',ramp(a,.52,1.48))


def sweep(name,path,radii,mat=None,across=(1,0,0),steps=24):
    """Closed loft with transported section axes for floppy ears or tails.
    Supply one pair of half-widths per path sample and the first width axis.
    """
    tangent=np.gradient(np.asarray(path,float),axis=0)
    u=V(across)
    rings=[]
    for center,d,(a,b) in zip(path,tangent,radii,strict=True):
        n=V(d).normalized()
        u=(u-n*u.dot(n)).normalized()
        if u.length<.01:
            raise ValueError('Choose a transverse width axis')
        v=n.cross(u)
        rings.append([V(center)+a*cos(t)*u+b*sin(t)*v for t in np.arange(steps)*2*pi/steps])
    return loft(name,rings,mat)


def armature(joints):
    global rig
    for key,n in dict(pelvis=2,body=5,jaw=3,tail=7,ear=3,eye=2,front=4,hind=4).items():
        if len(joints[key])!=n or np.any(np.linalg.norm(np.diff(joints[key],axis=0),axis=1)<.1):
            raise ValueError(f'Expected {n} distinct consecutive points for {key}')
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


def leg_weights(w,joints,z,leg,side,mask,knee_width=None,ankle_width=None):
    """Blend the shoulder or hip only inside a breed-specific mask. Lower
    legs are independent of the spine and pelvis, even when the dog leans.
    """
    prefix=leg+'_'+side+'_'
    split(w,'trunk',prefix+'1',mask)
    for i,width in [(1,knee_width),(2,ankle_width)]:
        if width is None:
            width=.36*min(abs(joints[leg][k][2]-joints[leg][i][2]) for k in (i-1,i+1))
            width=max(.1,width)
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
        along=chain_position(p,path)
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
    import subprocess
    raw=work.parent/(target.stem+'.raw.glb')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(
        filepath=str(raw),export_animations=False,export_morph_normal=True,
        export_try_sparse_sk=True,export_image_format='WEBP',export_image_quality=81,
        export_vertex_color='ACTIVE',export_yup=True)
    check(raw)
    subprocess.run(['node','scripts/dogs/compress.mjs',target.stem],cwd=ROOT,check=True)
    assert target.stat().st_size<=5_000_000
    subprocess.run(['node','--test','tests/dogs.test.mjs'],cwd=ROOT,check=True)


def rotate(name,angle,axis):
    b=rig.pose.bones[name]
    basis=b.bone.matrix_local.to_3x3()
    b.rotation_quaternion=(basis.inverted()@Matrix.Rotation(math.radians(angle),3,axis)@basis).to_quaternion()


def contact(coat,face,body,height,draft=False,wag=(35,15,20),*,
            face_span=None,tongue_out=.028,pose=None):
    """Twelve square tiles. Optional pose(index,coat,rig) runs after defaults.
    Auto-fit long bodies in projection, including the posed plume."""

    scene.render.resolution_percentage=100
    size=580 if draft else 960
    scene.render.resolution_x=scene.render.resolution_y=size
    scene.cycles.samples=3 if draft else 10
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
    light((-1.2,-1.4,1),25,(.92,.93,1),1)
    light((-.8,1.4,1.6),77,(.93,.94,1),1)
    light((.5,-1.3,1.55),11,(1,.99,.95),.24)
    bpy.ops.object.camera_add()
    camera=scene.camera=bpy.context.object
    camera.data.type='ORTHO'
    sheet=np.zeros((2*size,6*size,4),'f')
    for i,(angle,elev,scale) in enumerate([(0,3,1.09),(86,5,1.28),(137,9,1.18),
                        (31,6,1.12),(55,9,1.18),(65,12,1.37),
                        (0,2,.423),(27,5,.423),(27,5,.423),(27,5,.423),(27,5,.423),(38,4,.43)]):
        for k in coat.data.shape_keys.key_blocks[1:]:
            k.value=0
        if i in (8,9,10):
            coat.data.shape_keys.key_blocks[i-7].value=1
        if i==11:
            coat.data.shape_keys.key_blocks['soft'].value=.54
        rotate('jaw',20 if i==11 else 0,'X')
        rotate('tongue',10 if i==11 else 0,'X')
        tongue=rig.pose.bones['tongue']
        tongue.location=tongue.bone.matrix_local.to_3x3().inverted()@V((0,-tongue_out if i==11 else 0,0))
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
                                   if i==5 else (1,0,0,0))
        if pose:
            pose(i,coat,rig)
        a,e=map(math.radians,(angle,elev))
        v=V((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
        camera.location=V(face if i>=6 else body)+v*4
        camera.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
        span=height*scale
        if i<6:
            bpy.context.view_layer.update()
            posed=coat.evaluated_get(bpy.context.evaluated_depsgraph_get())
            extent=(points(posed)*.001-np.array(body)) @ np.array(camera.rotation_euler.to_matrix())[:,:2]
            span=max(span,2.11*np.abs(extent).max())
        elif face_span is not None:
            span=face_span
        camera.data.ortho_scale=span
        file=work/f'view{i}.png'
        scene.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
        im=bpy.data.images.load(str(file),check_existing=False)
        sheet[(1-i//6)*size:(2-i//6)*size,i%6*size:(i%6+1)*size]=read_pixels(im)
        bpy.data.images.remove(im)
    im=bpy.data.images.new('Contact',size*6,size*2)
    im.pixels.foreach_set(sheet.ravel())
    im.filepath_raw=str(work/'draft.png' if draft else work.parent/'contact.png')
    im.file_format='PNG'
    im.save()


def unwrap(o):
    select(o)
    o.data.uv_layers.new(name='Atlas')
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(49),island_margin=.0016,
                             margin_method='FRACTION',scale_to_bounds=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    uv=o.data.uv_layers.active.uv
    buf=np.empty((len(uv),2),'f')
    uv.foreach_get('vector',buf.ravel())
    buf[:,1]*=.963
    uv.foreach_set('vector',buf.ravel())


def detail_copy(low, levels=1):
    """Start a static detail sculpt before rigging the game mesh."""
    high=low.copy()
    high.data=low.data.copy()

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
            print('Baking',kind,flush=True)
            bpy.ops.object.bake(type=kind,use_selected_to_active=True,
                cage_extrusion=distance,max_ray_distance=distance*2,
                pass_filter={'COLOR'},margin=max(2,size//512),normal_space='TANGENT')
        # Reserve a neutral atlas swatch for separately painted animated
        # parts. Do not cast normal-map rays between the blinking lids.
        rgba=read_pixels(im)
        rgba[-size//32:,:,:3]=flat
        im.pixels.foreach_set(rgba.ravel())
        im.filepath_raw=str(work/(channel+'.png'))
        im.file_format='PNG'
        im.save()
    if baking:
        # Colour is baked into the map. Avoid multiplying it by the source
        # vertex colours again when exporting the low-resolution surface.
        for attr in list(low.data.color_attributes):
            low.data.color_attributes.remove(attr)
        bpy.data.objects.remove(high,do_unlink=True)
        colors(low,np.ones((len(low.data.vertices),3)))
    for channel,node in maps.items():
        output=node.outputs[0]
        if channel=='Normal':
            normal=nt.nodes.new('ShaderNodeNormalMap')
            nt.links.new(output,normal.inputs['Color'])
            output=normal.outputs[0]
        if channel=='Base Color':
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
    assert magic==b'glTF' and version==2 and length==len(raw)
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
    binary=memoryview(raw)[28+jslen:]
    def read(index):
        a=d['accessors'][index]
        v=d['bufferViews'][a['bufferView']]
        t={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        size={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        start=v.get('byteOffset',0)
        buf=binary[start:start+v['byteLength']]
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


def read_pixels(im):
    buf=np.empty((im.size[1],im.size[0],4),'f')
    im.pixels.foreach_get(buf.ravel())
    return buf


def tint(a,b,t):
    t=np.asarray(t)[:,None]
    return (1-t)*np.asarray(a)+t*np.asarray(b)


class Fur:
    """A grooming map of curved tapered solids, in mm. Cast onto the unclothed
    body so subsequent rows never accidentally root in the previous row."""
    def __init__(self, clay, base, seed=72):
        from mathutils.bvhtree import BVHTree
        self.tree=BVHTree.FromPolygons(points(base).tolist(),[p.vertices[:] for p in base.data.polygons])
        self.clay=clay
        self.rng=np.random.default_rng(seed)
        self.locks=[]
        self.dark=np.zeros_like(clay.field,dtype='i1')
        # Index of the solid that won each sample of the smooth union.
        self.owner=np.zeros_like(clay.field,dtype='uint16')

    def ray(self,center,radial,flow,length,width,depth,lift,curl=0,variation=.11,reach=200):
        n=V(radial).normalized()
        hit,normal,_,_=self.tree.ray_cast(V(center)+n*reach,-n,reach*1.45)
        if hit is None:
            return
        self.lock(hit,n.lerp(normal,.56).normalized(),flow,length,width,depth,lift,curl,variation)

    def lock(self,center,normal,flow,length,width,depth,lift,curl=0,variation=.09):
        """Place a leaf by its shoulder, about 40% along its length.
        Curl is lateral sweep in mm. Zero depth engraves a groove instead."""
        n=V(normal).normalized()
        d=V(flow)
        d=(d-d.dot(n)*n).normalized()
        b=n.cross(d)
        jitter=self.rng.uniform(-variation,variation,6)
        d=(d+float(jitter[0])*b).normalized()
        b=n.cross(d)
        L,W,H,A=np.array((length,width,depth,lift))*(1+jitter[1:5])
        curl+=L*jitter[5]*.58
        self.locks.append((center,n,d,b,L,W,H,A,curl))

    def spiral(self,center,normal,flow,radius,width,depth,lift,turns=.82):
        """Tapered ringlet built of overlapping curved strokes in the tangent plane.
        The sign of turns controls handedness. Centre is on the bare surface."""
        n=V(normal).normalized()
        u=(V(flow)-n*n.dot(V(flow))).normalized()
        v=n.cross(u)
        steps=max(4,math.ceil(10*abs(turns)))
        def point(t):
            a=2*pi*turns*t
            return V(center)+radius*(1-.72*t)*(cos(a)*u+sin(a)*v)
        for i in range(steps):
            t=i/steps
            a,b=point(t),point(t+1/steps)
            self.lock(a.lerp(b,.45),n,b-a,(b-a).length*2.15,
                      width*(1-.32*t),depth,lift*(.6+.4*t),0,.025)

    def merge(self):
        clay=self.clay
        for key,(center,n,d,b,L,W,H,A,curl) in enumerate(self.locks,1):
            # Restrict each implicit stroke to its oriented bounding box.
            pad=clay.pitch*2+3
            extent=(np.abs(d)*(.52*L)+np.abs(b)*(.56*W+abs(curl))+
                    np.abs(n)*(H+abs(A)+6)+pad)
            origin=np.array(center)+.1*L*np.array(d)
            lo=np.maximum(0,np.floor((origin-extent-clay.low)/clay.pitch).astype(int))
            hi=np.minimum(clay.field.shape,np.ceil((origin+extent-clay.low)/clay.pitch).astype(int))
            if np.any(hi<=lo):
                continue
            region=tuple(map(slice,lo,hi))
            xyz=np.ix_(*[np.arange(i,j,dtype='f')*clay.pitch+float(l-c)
                         for i,j,l,c in zip(lo,hi,clay.low,center)])
            def dot(v):
                return sum(a*float(k) for a,k in zip(xyz,v))
            t=dot(d)/float(L)+.40
            s=np.clip(t,.001,.999)
            u=dot(b)-float(curl)*(s-.18)**2
            z=dot(n)
            f=clay.field[region]
            shade=self.dark[region]
            if H==0:
                cut=(float(W)*np.sin(s*np.pi)-abs(u))*float(A)/float(W)
                f[:]+=np.maximum(0,cut)*ramp(abs(z),11,4)
                shade[:]=np.minimum(shade,-np.clip(cut*41*ramp(abs(z),11,4),0,95).astype('i1'))
                continue
            profile=2*np.sqrt(s)*(1-s)**.81*1.18
            half=profile*float(W*.5)
            radius=profile*float(H)
            # The root rolls out of the coat, the tip lifts away from it.
            h=float(A)*s**1.5-5*(1-s)
            q=u/(half+1.4)
            ridge=np.exp(-q*q*32)*radius*.21
            grooves=(np.exp(-((u-half*(.25+.22*s))/1.65)**2)+
                     np.exp(-((u+half*(.56-.28*s))/1.55)**2)+
                     .68*np.exp(-((u-half*(.67-.06*s))/1.44)**2)*ramp(s,.77,.45))
            grooves*=np.sin(np.pi*s)**.7*ramp(half,3,9)
            top=z-h-ridge+grooves*float(min(3.6,H*.45))
            shape=(np.sqrt(q*q+(top/(radius+1.1))**2)-1)*(radius+1.1)
            shape=np.maximum(shape,np.maximum(-t,t-1)*float(L))
            tint=(self.rng.uniform(-14,14)+s**2*38+ridge*8-grooves*96-
                  ramp(abs(q),.64,1)*40-ramp(z-h,3,-2)*38)
            where=shape<f
            shade[where]=np.clip(tint[where],-106,75).astype('i1')
            self.owner[region][where]=key
            f[:]=smooth_min(f,shape,min(3.2,H*.55))
        print('Fur strokes',len(self.locks),flush=True)

    def pigment(self,p,base,root_paint=None):
        """Use one colour per sculpted lock. The optional root_paint callback
        receives (centres, directions, lengths). It returns linear RGB rows.
        Smooth skin and incised-only zones retain the per-point base colour.
        """
        if not self.locks:
            return base
        rgb=base.copy()
        if root_paint:
            centers,_,directions,_,lengths,*_=map(np.asarray,zip(*self.locks))
            palette=root_paint(centers,directions,lengths)
            # Interpolate the owners only within one cell of a paint boundary.
            # Nearest-neighbour IDs leave saw teeth along curved tips.
            coord=(p-self.clay.low)/self.clay.pitch
            cell=np.clip(np.floor(coord).astype(int),0,np.array(self.owner.shape)-2)
            frac=ramp(coord-cell,.08,.92)
            for step in np.ndindex(2,2,2):
                ids=self.owner[tuple((cell+step).T)]
                valid=ids>0
                blend=np.prod(np.where(step,frac,1-frac),axis=1)
                rgb[valid]+=blend[valid,None]*(palette[ids[valid]-1]-base[valid])
        value=self.light(p)
        # Umber in the cuts, warm chalk on the convex ridges.
        light=np.maximum(0,value-1)
        return (rgb*np.minimum(value,1)**np.array([1.22,1.49,1.7])
                +light*(.32*rgb+np.array([.089,.076,.06])))

    def light(self,p):
        coord=(p-self.clay.low)/self.clay.pitch
        i=np.clip(np.floor(coord).astype(int),0,np.array(self.dark.shape)-2)
        frac=np.clip(coord-i,0,1)
        value=np.zeros(len(p))
        for step in np.ndindex(2,2,2):
            value+=self.dark[tuple((i+step).T)]*np.prod(np.where(step,frac,1-frac),axis=1)
        return np.clip(1+value[:,None]*.012,.08,1.91)


def occlusion(clay,o,count):
    """Estimate ambient visibility by probing the solid at three radii.
    Cosine weights give more influence to occluders directly over a groove.
    """
    o.data.update()
    normals=np.empty((len(o.data.vertices),3),'f')
    o.data.vertices.foreach_get('normal',normals.ravel())
    p=points(o)[:count]
    v=normals[:count]
    frac=np.zeros(count)
    for i in range(22):
        z=1-(2*i+1)/22
        r=math.sqrt(1-z*z)
        a=i*2.399963
        d=np.array([r*cos(a),r*sin(a),z],'f')
        w=np.maximum(0,(v*d).sum(axis=1))
        hit=np.zeros(count)
        for dist,factor in [(5,1),(12,.82),(26,.56)]:
            coord=np.rint((p+dist*d-clay.low)/clay.pitch).astype(int)
            coord=np.clip(coord,0,np.array(clay.field.shape)-1)
            hit=np.maximum(hit,factor*ramp(clay.field[tuple(coord.T)],1.4,-1.4))
        frac+=hit*w
    return np.clip(1-frac*(.88*4/22),.34,1)


def painted_detail(high,col,visibility):
    """Source a multi-channel bake from colour and ambient visibility."""
    n=len(visibility)
    col[:n]*=visibility[:,None]
    high.data.materials[0]=high.data.materials[0].copy()
    colors(high,np.clip(col,0,1))
    nt=high.data.materials[0].node_tree
    attr=high.data.attributes.new('Matte','FLOAT','POINT')
    roughness=np.full(len(col),.69,'f')
    roughness[:n]=.83-.17*visibility+.04*col[:n,0]
    attr.data.foreach_set('value',roughness)
    prop=nt.nodes.new('ShaderNodeAttribute')
    prop.attribute_name='Matte'
    nt.links.new(prop.outputs['Fac'],nt.nodes.get('Principled BSDF').inputs['Roughness'])


def clean_solid(o):
    """Keep the exterior skin and close pinholes from near-tangent folds.
    Only used on a continuous sculpt, before adding articulated parts."""
    bm=bmesh.new()
    bm.from_mesh(o.data)
    def exterior():
        # A repair can separate an interior bubble from the main component.
        bm.verts.index_update()
        pairs=np.array([(e.verts[0].index,e.verts[1].index) for e in bm.edges])
        a,b=pairs.T
        ids=np.arange(len(bm.verts))
        for _ in range(100):
            last=ids.copy()
            np.minimum.at(ids,a,ids[b])
            np.minimum.at(ids,b,ids[a])
            ids=ids[ids]
            if np.array_equal(ids,last):
                break
        main=np.bincount(ids).argmax()
        discard=[v for v in bm.verts if ids[v.index]!=main]
        if discard:
            bmesh.ops.delete(bm,geom=discard,context='VERTS')
    exterior()
    for step in range(8):
        bad={v for v in bm.verts if not v.is_manifold or v.is_boundary}
        if not bad:
            break
        print('Repairing',len(bad),'non-manifold vertices',flush=True)
        # Remove pinched fans until the boundary is simple cycles.
        for _ in range(6):
            bmesh.ops.delete(bm,geom=list(bad),context='VERTS')
            bad={v for v in bm.verts if not v.is_manifold and
                 (not v.is_boundary or sum(e.is_boundary for e in v.link_edges)!=2)}
            if not bad:
                break
        rim={e for e in bm.edges if e.is_boundary}
        while rim:
            e=rim.pop()
            first,end=e.verts
            ring=[first,end]
            while end!=first:
                e=next(e for e in end.link_edges if e in rim)
                rim.remove(e)
                end=e.other_vert(end)
                if end!=first:
                    ring.append(end)
            # A separate centre avoids triangulating across an existing edge.
            center=bm.verts.new(sum((v.co for v in ring),V())/len(ring))
            for a,b in zip(ring,ring[1:]+ring[:1]):
                bm.faces.new((a,b,center))
    exterior()
    assert all(v.is_manifold and not v.is_boundary for v in bm.verts)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bm.calc_volume(signed=True)<0:
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def groomed(clay,coat,groom=None,seed=72):
    base=clay.surface('Form',coat,0,4)
    fur=Fur(clay,base,seed)
    bpy.data.objects.remove(base,do_unlink=True)
    if groom:
        groom(fur)
    fur.merge()
    return clay.surface('Body',coat,0,2),fur


def reduce_body(o,bake=True,triangles=87000):
    high=detail_copy(o,0) if bake else None
    ratio=min(1,triangles/sum(len(poly.vertices)-2 for poly in o.data.polygons))
    apply(o,'DECIMATE',ratio=ratio,use_collapse_triangulate=True)
    clean_solid(o)
    # Quadric simplification can push a sole a fraction below the ground.
    p=points(o)
    p[:,2]=np.maximum(0,p[:,2])
    o.data.vertices.foreach_set('co',(p*.001).ravel())
    o.data.update()
    return high


def assemble_coat(name,parts,high,fur,paint,size=2048,distance=.0022):
    '''Bake the continuous skin before attaching moving lids or ears.
    paint(p,body_count) receives the high body alone, then the joined mesh.
    '''
    o=parts[0]
    body_count=len(o.data.vertices)
    if high is not None:
        hp=points(high)
        painted_detail(high,paint(hp,len(hp)),occlusion(fur.clay,high,len(hp)))
        unwrap(o)
        coat_maps(o,high,size=size,distance=distance)
        for obj in parts[1:]:
            uv=obj.data.uv_layers.new(name='Atlas').uv
            uv.foreach_set('vector',np.tile(np.array([.5,.984],'f'),len(uv)))
    if len(parts)>1:
        join(parts,name)
    o.name=name
    p=points(o)
    col=paint(p,body_count)
    if high is not None:
        col[:body_count]=1
        o.data.color_attributes['Paint'].data.foreach_set('color',np.column_stack((col,np.ones(len(p)))).astype('f').ravel())
    else:
        colors(o,col)
    return o


def eye(side,center,radius,coat,eye_mat,palette,*,slant=.36,gaze_out=.257,tilt=.45):
    """Build a skinned globe and return (lid shell, three lid poses).
    Pass nine colours from pupil centre through iris and limbus to sclera.
    Centre is the actual signed point. Angles use direction sines.
    """
    s=1 if side=='l' else -1
    center=V(center)
    scale=radius/23
    front=math.sqrt(1-slant**2)
    out=V((slant*s,-front,0))
    across=V((front*s,slant,0))
    up=V((0,0,1))
    def pos(x,z,h):
        return center+scale*(x*across+z*up+h*out)
    # Concentric topology keeps the pupil and limbal ring circular at any gaze.
    gaze=V((gaze_out*s,-math.sqrt(1-gaze_out**2),.074)).normalized()
    u=gaze.cross(up).normalized()
    v=u.cross(gaze)
    angles=[.025,.118,.21,.249,.267,.288,.32,.36,.415,.45,.487,.516,.547,.565,.61,.68]
    angles.extend(np.linspace(.75,pi-.07,20))
    rings=[[center+radius*(cos(t)*gaze+sin(t)*(cos(a)*u+sin(a)*v))
            for a in np.arange(48)*pi/24] for t in angles]
    ball=loft('Eye '+side,rings,eye_mat)
    r=np.repeat(angles,48)
    iris=np.array([np.interp(r,[0,.245,.266,.317,.406,.469,.522,.61,1],v) for v in zip(*palette)]).T
    rel=(points(ball)-center[:])/scale
    glint=np.exp(-((rel[:,0]-4.8*s+3.6)**2+(rel[:,2]-5.2)**2)/3.3)*(rel[:,1]<0)
    colors(ball,tint(iris,(1,1,.98),np.minimum(1,glint*2)))
    skin(ball,'eye_'+side)
    # Concentric lid loops follow the globe, then turn into the brow and cheek.
    def lid(amount,worry):
        rings=[]
        for t in [-.18,-.09,0,.045,.12,.22,.34,.47,.6,.75,.9,1]:
            ring=[]
            for a in np.arange(64)*pi/32:
                u,v=cos(a),sin(a)
                f=max(t,0)
                x=(16+17*f)*u
                z=(1-f)*(tilt*u+(10.8 if v>0 else 8.6)*v*(1-.32*u*u)*(1-amount*1.015)-.6*amount+amount*4.8*(1-u*u))+f*29*v
                z+=worry*(max(0,-u)*6.8-.9*u)
                h=math.sqrt(max(0,24.9**2-x*x-z*z))
                h=max(h,19.6-13*f-3*u*u)-max(0,f-.63)*39+min(t,0)*24
                ring.append(pos(x,z,h))
            rings.append(ring)
        return np.array(rings)
    base=lid(0,0)
    # Wall behind the lids closes the shell inside the skull.
    def closed(loops):
        return np.concatenate([loops,loops[0:1]-np.array(out)*18*scale],axis=0).reshape(-1,3)
    n=64
    faces=[(i*n+j,i*n+(j+1)%n,(i+1)%13*n+(j+1)%n,(i+1)%13*n+j) for i in range(13) for j in range(n)]
    o=mesh('Lids',closed(base),faces,coat)
    orient(o)
    return o,[closed(lid(a,w)) for a,w in [(1,0),(.57,0),(0,1)]]



def nose(center,width,mat):
    """Sculpt a leather with two recessed nares in a local coordinate frame."""
    clay=Clay((-34,-29,-32),(34,19,22),.85)
    d=clay.dab
    d((0,0,0),(24,18,14))
    d((0,-4,-7),(16,13,12),4)
    for s in (1,-1):
        d((s*15,-3,-1),(10,11,10),3)
        d((s*13,-14,-2),(6,8,5),2,15,True,s*25)
    o=clay.surface('Nose',mat,1750,3)
    p=points(o)*(width/51)+np.array(center)
    o.data.vertices.foreach_set('co',(p*.001).astype('f').ravel())
    return skin(o,'head')


def tongue(center,radii,mat,color=(.60,.205,.187),droop=.15):
    o=oval('Tongue',center,radii,mat,40,18)
    p=points(o)
    x,y,z=((p-center)/radii).T
    groove=np.exp(-(x/.1)**2)*ramp(z,0,.66)
    p[:,2]-=radii[2]*.22*groove+radii[1]*droop*ramp(y,-.64,-1)
    o.data.vertices.foreach_set('co',(p*.001).ravel())
    colors(o,np.array(color)*(1-.19*groove[:,None]))
    return skin(o,'tongue')


def tooth(center,height,radii,mat,parent,lean=(0,1),color=(.82,.73,.57)):
    """Signed height points out of the gum, lean is the tip displacement."""
    x,y,z=center
    rings=[ellipse((x+t*lean[0],y+t*lean[1],z+t*height),
                   np.array(radii)*(1-.9*t),10) for t in (0,.45,.85,1)]
    o=loft('Tooth',rings,mat)
    colors(o,np.tile(color,(40,1)))
    return skin(o,parent)


def paws(front,hind,claw,spacing=18):
    """Left metacarpal and metatarsal pad XY positions and toe spacing in mm."""
    scale=spacing/18
    parts=[]
    for s,side in [(1,'l'),(-1,'r')]:
        for (cx,cy),leg in [(front,'front'),(hind,'hind')]:
            bone=f'{leg}_{side}_3'
            def part(name,offset,radii,n,m,angle=0):
                center=(s*(cx+offset[0]*scale),cy+offset[1]*scale,offset[2]*scale)
                parts.append(skin(oval(name,center,np.array(radii)*scale,claw,n,m,angle),bone))
            for i in [-1.5,-.5,.5,1.5]:
                toe=-39+9*abs(i)
                part('Nail',(i*18,toe-24,11),(4.4,9,5.5),10,7,29)
                part('Pad',(i*18,toe-4,3),(8,13,3),10,6)
            part('Pad',(0,0,4),(23,20,4),14,7)
    return join(parts,'Paws')


def zone_ball(center,radii,a=0,n=14,m=10):
    return oval('Hull',center,radii,None,n,m,a)


def zone_hull(name,rows,n=14):
    """Rows of height, fore-aft centre and two horizontal radii."""
    return loft(name,[ellipse((0,y,z),(width,depth),n) for z,y,width,depth in rows])
