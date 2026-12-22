"""Smooth black and tan Dachshund, dimensions in mm.
blender -b -t 4 --factory-startup --python-exit-code 1 -P scripts/dogs/dachshund.py --
--draft for quick renders, --quick to skip rendering.
"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as c
from common import (bpy, np, math, sin, cos, pi, points, material, ramp, split,
                    oval, loft, ellipse, skin, join, zone, tint)

sides = [(1,'l'),(-1,'r')]
# Cubic centreline of the whip, with a relaxed bend at its tip.
def whip(t):
    a=1-t
    return (0,181*a**3+3*254*t*a*a+3*211*t*t*a+307*t**3,
              222*a**3+3*205*t*a*a+3*73*t*t*a+50*t**3)

joints = dict(
    pelvis=[(0,150,185),(0,181,222)],
    body=[(0,150,185),(0,-88,176),(0,-193,211),(0,-214,311),(0,-285,325)],
    jaw=[(0,-249,302),(0,-338,295),(0,-347,295)],
    tail=c.resample([whip(t) for t in np.linspace(.127,1,80)]),
    ear=[(39,-211,357),(75,-193,306),(69,-211,248)],
    eye=[(21,-257,350),(21,-285,350)],
    front=[(51,-188,157),(51,-158,102),(51,-169,43),(52,-202,10)],
    hind=[(49,156,180),(49,140,111),(49,214,77),(49,194,10)])

def lip(y):
    return 296+1.1*ramp(y,-339,-309)+3.4*np.exp(-((y+280)/18)**2)


def body():
    pitch=1.5 if draft else 1
    clay=c.Clay((-108,-372,-15),(108,324,405),pitch)
    d=clay.dab
    # Interpolate the dorsal and ventral profiles independently. The keel
    # stays deep well past the elbows, then sweeps up to the slender loin.
    profile=np.array([
        (-265,158,158,0),(-261,136,177,19),(-250,116,197,37),
        (-225,96,216,56),(-199,83,232,63),(-162,74,240,68),
        (-123,69,239,70),(-88,70,235,69),(-46,76,233,65),
        (0,91,234,59),(43,109,237,53),(86,120,241,52),
        (124,120,243,55),(153,119,241,57),(181,123,235,51),
        (202,133,225,42),(217,150,209,27),(224,180,180,0)])
    x,y,z=np.ogrid[-108:108:pitch,-372:324:pitch,-15:405:pitch]
    def section(v):
        q=np.interp(y,profile[:,0],v).astype('f')
        for _ in range(6):
            q=(np.roll(q,3,axis=1)+2*q+np.roll(q,-3,axis=1))*.25
        return q
    bottom,top,width=map(section,profile.T[1:])
    h=np.maximum(1,(top-bottom)/2)
    clay.field[:]=np.where(width>26,
        (np.sqrt((x.astype('f')/np.maximum(width,1))**2+
                 ((z.astype('f')-(top+bottom)/2)/h)**2)-1)*width,1000)
    d((0,-217,156),(48,48,54),9)
    d((0,178,176),(48,46,53),8)
    d((0,-204,174),(62,59,72),14,20)
    d((0,-193,224),(54,60,88),19,21)
    d((0,-211,274),(44,48,74),13,11)
    d((0,-226,332),(50,55,51),12,3)
    d((0,-232,318),(44,42,39),9)
    # Bridge, tapering whisker pads and chin
    d((0,-283,319),(24,55,21),10,15)
    d((0,-301,311),(24,46,21),6,6)
    d((0,-298,296),(22,44,13),5,0)
    d((0,-263,299),(29,35,14),8)
    for s,_ in sides:
        def dab(x,y,z,a,b,h,k=7,angle=0):
            d((s*x,y,z),(a,b,h),k,angle)
        dab(29,-236,320,22,30,28,8,23)
        dab(19,-257,362,18,14,11,6,4)
        dab(27,-256,339,15,16,10,6)
        d((s*26,-271,350),(12,13,8),2,0,True)
        dab(14,-302,307,14,39,17,5,5)
        dab(18,-273,305,15,28,17,6,-9)
        # Shoulder blade, point of shoulder, rounded elbow and bowed radius.
        dab(46,-158,186,32,43,56,8,-28)
        dab(49,-181,151,32,38,48,10,24)
        dab(52,-164,118,26,31,40,7,18)
        dab(54,-148,114,21,17,21,5,12)
        dab(51,-161,91,23,24,35,7,-5)
        dab(50,-168,63,19,19,41,6,-6)
        dab(52,-171,39,19,19,25,5,-7)
        dab(52,-178,27,19,21,20,5,-14)
        # Haunch, stifle and hock
        dab(46,160,171,35,57,59,13,-15)
        dab(49,153,141,32,48,51,9,-20)
        dab(49,147,114,24,32,28,9)
        dab(49,178,103,23,25,52,10,56)
        dab(49,203,92,19,21,33,8,45)
        dab(49,215,76,17,18,22,6)
        dab(49,214,51,15,17,36,6,2)
        dab(49,211,27,17,20,23,5,-10)
        for cx,cy in [(52,-184),(49,205)]:
            dab(cx,cy,18,24,23,19,4,-10)
            for i in [-1.5,-.5,.5,1.5]:
                dab(cx+i*11,cy-24+abs(i)*5.5,11,7.4,17,17 if abs(i)<1 else 15,1.0,-9)
    for t in np.linspace(0,1,100):
        r=13-8*t-3.7*t**10
        d(whip(t),(r,r,r),1.8)
    # Slice through the muzzle, soften the bevel and bring the lips together.
    f=clay.field[:,:int(138/pitch),int(285/pitch):int(339/pitch)]
    Y=y[:,:int(138/pitch)]
    Z=z[:,:,int(285/pitch):int(339/pitch)]
    end=-254-Y-.009*x*x
    f[:]=np.maximum(f,np.minimum(end,2.25*ramp(end,-2,9)-abs(Z-lip(Y))))
    o=clay.surface('Body',coat,smoothing=3)
    p=points(o)
    normals=np.empty_like(p)
    o.data.vertices.foreach_get('normal',normals.ravel())
    p+=normals*folds(p)[:,None]*1.48
    x,y,z=p.T
    z[:]=np.maximum(0,z-1.5*ramp(z,10,0))
    dz=z-lip(y)
    z-=np.tanh(dz/1.45)*ramp(-254-y-.009*x*x,0,10)*ramp(abs(dz),13,3)*1.85
    y+=1.4*ramp(y,-330,-345)*ramp(abs(x),4,0)*ramp(z,316,303)
    # Round the lower lip up toward the nose.
    z+=ramp(y,-310,-344)*ramp(z,315,291)*6
    # Turn out the forefeet from the carpus down.
    turn(p)
    write(o,p)
    c.reduce_body(o,False,triangles=81000)
    return o,clay


def turn(p):
    x,y,z=p.T
    angle=.14*np.sign(x)*ramp(z,55,25)*ramp(y,-100,-145)
    dx=x-52*np.sign(x)
    dy=y+170
    x+=dx*(np.cos(angle)-1)-dy*np.sin(angle)
    y+=dy*(np.cos(angle)-1)+dx*np.sin(angle)


def write(o,p):
    o.data.vertices.foreach_set('co',(p*.001).astype('f').ravel())
    o.data.update()


def ear(s):
    rings=[]
    for t in np.linspace(.001,.999,49):
        row=[]
        edge=math.sqrt(4*t*(1-t))
        width=edge*(39+7*t-5*sin(2*pi*t))
        for a in np.arange(48)*pi/24:
            u,v=cos(a),sin(a)
            y=-214+14*sin(t*pi)-6*t+u*width
            fold=3*sin(6*u+5*t)*edge+6*math.exp(-((u+.62+.21*sin(6*t))/.35)**2)
            x=27+37*t+40*sin(t*pi)+edge*(13-6*t)*v+fold-19*edge*u*u+10*edge*u
            z=367-120*t+u*edge*(17*t-5)+5*edge*u*u
            row.append((s*x,y,z))
        rings.append(row)
    return loft('Pinna',rings,coat)


IRIS=[(.003,.002,.001)]*2+[(.04,.012,.004),(.079,.032,.01),(.224,.092,.025),
        (.123,.045,.014),(.012,.006,.004),(.056,.032,.023),(.136,.088,.052)]


def mouth():
    parts=[]
    for j,parent in enumerate(['head','jaw']):
        gum=oval('Lip',(0,-299,293 if j else 302),(21,40,4),mouth_mat,36,10)
        c.colors(gum,np.tile((.032,.009,.008),(len(points(gum)),1)))
        parts.append(skin(gum,parent))
        for s,_ in sides:
            for y in [-321,-303,-293,-285]:
                h=(5 if j else 8) if y==-321 else 4
                parts.append(c.tooth((s*14,y,294 if j else 300),h*(2*j-1),(2.6,3),mouth_mat,parent,(-s,1)))
    rings=[]
    for y in np.linspace(-342,-258,40):
        width=22*math.sqrt(max(.01,1-((y+300)/43)**2))
        rings.append([(width*cos(a),y,lip(y)-2+2.7*sin(a)) for a in np.arange(24)*pi/12])
    rim=loft('Rim',rings,mouth_mat)
    c.colors(rim,np.tile((.012,.005,.004),(len(points(rim)),1)))
    parts.append(skin(rim,'jaw'))
    tongue=c.tongue((0,-301,298),(14,36,4),mouth_mat,droop=.01)
    p=points(tongue)
    p[:,2]+=ramp(p[:,1],-315,-337)*4
    write(tongue,p)
    join(parts,'Mouth')


def weights(p,nb,ne):
    x,y,z=p.T
    tail=ramp(y-.42*(z-212),189,232)*ramp(abs(x),36,12)
    tail*=np.maximum(ramp(z,160,201),ramp(y,217,232))
    tail=np.maximum(tail,ramp(y,234,238))
    w={'trunk':1-tail,'tail':tail}
    for s,side in sides:
        for leg,start,end in [('front',-94,-145),('hind',70,115)]:
            mask=ramp(y,start,end)*ramp(x*s,5,44)*ramp(z,216,92)
            mask=np.maximum(mask,ramp(z,106,66)*ramp(y,start,end)*(x*s>0))
            c.leg_weights(w,joints,z,leg,side,mask,22,16)
    c.tail_weights(w,joints,p)
    split(w,'trunk','neck',ramp(z-.3*(y+202),196,281))
    split(w,'neck','head',ramp(z-.4*(y+213),259,327))
    split(w,'head','jaw',ramp(y,-244,-267)*ramp(z-lip(y)-ramp(y,-310,-344)*ramp(z,320,291)*6,.55,-.55)*ramp(abs(x),39,28))
    for key in w:
        w[key][nb:]=float(key=='head')
    for j,(_,side) in enumerate(sides):
        mask=np.zeros(len(p))
        mask[nb+j*ne:nb+(j+1)*ne]=1
        c.ear_weights(w,joints,p,side,mask*ramp(z,366,339))
    split(w,'trunk','pelvis',ramp(y,-17,184))
    split(w,'trunk','chest',ramp(y,3,-168))
    w['spine']=w.pop('trunk')
    return w


BLACK=(.029,.024,.022)
TAN=(.408,.169,.057)


def folds(p):
    x,y,z=p.T
    x=abs(x)
    def crease(t):
        return .6*np.exp(-((t-5)/5)**2)-np.exp(-(t/3)**2)
    throat=ramp(y,-232,-254)*ramp(z,301,285)*ramp(z,229,253)
    shoulder=ramp(x,48,69)*ramp(y,-81,-115)*ramp(z,223,198)*ramp(z,95,147)
    elbow=ramp(x,53,67)*ramp(y,-129,-151)*ramp(y,-194,-168)
    return (throat*(crease(z-266-.41*x)+.67*crease(z-252-.51*x))
            +shoulder*crease(y+118-.00038*(z-138)**2+.19*(z-134))
            +elbow*(crease(z-102-.009*(y+162)**2)+.5*crease(z-87+.014*(y+154)**2)))


def grain(p,ear):
    """A field of tapered gouge cuts. Each region has its own grain
    direction and end grain, with a smaller parallel dry brush pass."""
    x,y,z=p.T
    x=abs(x)
    def carve(u,v):
        phase=.38*u+.66*np.sin(.081*u+.083*v)+.31*np.sin(.22*u-.155*v)
        line=np.sin(phase+.23*np.sin(.23*u+.11*v))
        fade=.1+.9*ramp(np.sin(.114*v+.301*u)+.5*np.sin(.27*v-.71*u),-.85,.92)
        groove=np.maximum(0,line)**16*fade
        light=np.maximum(0,np.sin(phase-.67))**6*fade
        fine=np.sin(1.62*u+.53*np.sin(.184*v+.64*u)+2.3*line)
        scratch=np.maximum(0,fine)**7*(1-fade*.72)
        return (.084*np.cos(phase)-.46*groove+.087*light-.093*scratch,
                1-.57*groove+.36*light-.19*scratch+.045*fine+.085*np.cos(phase))
    # Swept ribs, falling chest, short downstrokes over the limbs.
    side=ramp(x,18,52)
    fields=[]
    def layer(mask,u,v):
        fields.append((mask,u,v))
    layer(1,side*(z-.14*y+6*np.sin(y*.031+.034*z))+(1-side)*x+.27*x,y)
    layer(ramp(y,-96,-164),x+.29*y-.19*z+5*np.sin(.04*z+.02*y),z)
    leg=np.maximum(ramp(y,74,137),ramp(y,-95,-146))*ramp(z,228,170)
    layer(leg,.6*x+.86*y+np.where(y>0,15*np.sin((z-85)*.045),7*np.sin((z-90)*.039)),z)
    layer(ramp(y,206,234)*ramp(x,40,13),1.5*x+.28*y+.27*z,y-z)
    layer(ramp(z,267,313),1.4*x+.58*y+.14*z+4*np.sin(.06*z+.053*y),y+z)
    layer(ramp(y,-233,-275)*ramp(z,355,329),1.58*z+.57*x-.14*y+2*np.sin(.08*y),y)
    layer(ramp(z,45,20),1.5*x-.15*y,y)
    layer(ear,1.03*y+.5*x+7*np.sin(.073*z+.031*y),z)
    h,b=0,1
    for mask,u,v in fields:
        dh,db=carve(u,v)
        h=h+(dh-h)*mask
        b=b+(db-b)*mask
    return h,b


def paint(p,ear,brush):
    x,y,z=p.T
    x=abs(x)
    # Feather only the last millimetre of the mask.
    fuzz=.58*np.sin(1.4*x+.71*z+.69*y)+.33*np.sin(2.7*z-1.21*y)
    cap=327+6*np.exp(-((y+294)/17)**2)-3*np.sin((y+276)*.093)
    muzzle=(ramp(y-.014*(z-311)**2+fuzz,-253,-263)*ramp(z+fuzz,cap+2,cap-2)*
            ramp(x+fuzz,6+6*ramp(z,302,333),10+6*ramp(z,302,333)))
    cheek=ramp(np.hypot((y+243+.22*(z-324))/4,(z-324)/9)+.08*fuzz,1.18,.74)*ramp(x,40,46)
    brow=ramp(np.hypot((x-18)/8.2,(z-366+.17*(x-18))/6.7)+.05*fuzz,1.15,.9)*ramp(y,-257,-266)
    bib=ramp(np.hypot((x-37-.27*(z-155))/22,(z-155)/26)+.042*fuzz,1.1,.87)*ramp(y,-207,-224)
    throat=ramp(x+fuzz,6+.32*(z-230),.32*(z-230))*ramp(y,-244,-254)*ramp(z,223,241)*ramp(z,305,280)
    legtop=np.where(y<0,80-23*ramp(x,47,68)+9*np.sin(.122*y),
                    93+(.49*(185-y))-17*ramp(x,50,70)+7*np.sin(.09*y))
    legs=ramp(z+fuzz,legtop+10,legtop-8)*ramp(abs(y),104,147)*ramp(x,10,26)
    legs=np.maximum(legs,ramp(z,56,36))
    under=ramp(y,182,211)*ramp(y,248,224)*ramp(x,27,11)*ramp(z,197,171)*ramp(z,103,136)
    tan=np.maximum.reduce([muzzle,cheek,brow,bib,throat,legs,under])
    col=tint(BLACK,TAN,tan)
    col*=1+.12*ramp(z,174,373)[:,None]-.21*ramp(z,144,99)[:,None]
    cut=lip(y)+ramp(y,-310,-344)*ramp(z,315,291)*6
    edge=ramp(-254-y-.009*x*x,-1,9)*ramp(abs(z-cut),3,1.1)
    centre=ramp(y,-332,-343)*ramp(x,2,0)*ramp(z,316,305)
    inside=ramp(x,23,13)*ramp(abs(z-cut),8,4)*ramp(y,-342,-324)*ramp(y,-249,-261)
    col*=1-.96*np.maximum.reduce([edge,centre,inside])[:,None]
    for i in range(2):
        for j in range(4):
            d=np.hypot(y+326-6*j-2*i,z-307-3*i-.27*j)
            col*=1-(.61*ramp(d,1.13,.45)*ramp(x,18,23))[:,None]
    col=tint(col,np.array(BLACK)*1.27,ear)
    return col*(brush+.27*folds(p)*(1-ear))[:,None]


def atlas(o,nb,size):
    """Shade the actual texel centres, including the articulated pinnae.
    Differentiate the carving along the exported UV tangents to avoid
    casting through thin ear rims or across the closed mouth."""
    c.apply(o,"TRIANGULATE")
    c.unwrap(o)
    data=o.data
    data.calc_tangents()
    def read(group,key,width,dtype='f'):
        values=np.empty((len(group),width),dtype)
        group.foreach_get(key,values.ravel())
        return values
    uv=read(data.uv_layers.active.data,'uv',2)*size-.5
    tri=read(data.loop_triangles,'loops',3,'i')
    verts=read(data.loops,'vertex_index',1,'i').ravel()
    tangent=read(data.loops,'tangent',3)
    across=np.cross(read(data.loops,'normal',3),tangent)*read(data.loops,'bitangent_sign',1)
    xyz=points(o)[verts]
    canvas=np.zeros((size*size,7),'f')
    for start in range(0,len(tri),4000):
        loops=tri[start:start+4000]
        corners=uv[loops]
        lo=np.ceil(corners.min(axis=1)).astype(int)
        wh=np.maximum(0,np.floor(corners.max(axis=1)).astype(int)+1-lo)
        count=wh.prod(axis=1)
        faces=np.repeat(np.arange(len(count)),count)
        ix=np.arange(len(faces))-(count.cumsum()-count)[faces]
        w=wh[faces,0]
        pixel=lo[faces]+np.column_stack((ix%w,ix//w))
        a,b,d=corners[faces].transpose(1,0,2)
        def area(u,v):
            return u[:,0]*v[:,1]-u[:,1]*v[:,0]
        den=area(b-a,d-a)
        den[den==0]=1e-20
        u=area(pixel-a,d-a)/den
        v=area(b-a,pixel-a)/den
        ok=(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001)
        ids=loops[faces[ok]]
        bary=np.stack((1-u-v,u,v),axis=1)[ok].astype('f')
        def sample(attr):
            return np.einsum('ij,ijk->ik',bary,attr[ids])
        p=sample(xyz)
        ears=(verts[ids[:,0]]>=nb).astype('f')
        h,brush=grain(p,ears)
        color=paint(p,ears,brush)
        delta=.36
        slope=[]
        for axis in (tangent,across):
            q=sample(axis)*delta
            slope.append((grain(p-q,ears)[0]-grain(p+q,ears)[0])/(2*delta))
        normal=np.stack((*slope,np.ones_like(h)),axis=1)
        normal/=np.linalg.norm(normal,axis=1)[:,None]
        x,y=pixel[ok].T
        canvas[y*size+x]=np.column_stack((color,normal*.5+.5,.69-.2*h))
    canvas=canvas.reshape(size,size,7)
    # Bleed neighbouring texels across the atlas gutters for mip filtering.
    for _ in range(5):
        for axis,offset in [(0,1),(1,1),(0,-1),(1,-1)]:
            empty=canvas[:,:,6]==0
            fill=empty & np.roll(~empty,offset,axis=axis)
            canvas[fill]=np.roll(canvas,offset,axis=axis)[fill]
    canvas[-size//32:]=(1,1,1,.5,.5,1,.7)
    c.coat_maps(o,size=size)
    for key,values in [('Base Color',canvas[:,:,:3]),('Normal',canvas[:,:,3:6]),('Roughness',canvas[:,:,6:])]:
        im=bpy.data.images[key]
        rgba=np.ones((size,size,4),'f')
        rgba[:,:,:3]=values
        im.pixels.foreach_set(rgba.ravel())
        im.save()


def surface(parts,clay,nb,ne,n):
    o=parts[0]
    col=np.ones((nb+2*ne+2*n,3))
    if bake:
        col[:nb]*=c.occlusion(clay,o,nb)[:,None]
        join(parts[:3],'Dachshund')
        print('Painting grain',flush=True)
        atlas(o,nb,2048)
        for obj in parts[3:]:
            uv=obj.data.uv_layers.new(name='Atlas').uv
            uv.foreach_set('vector',np.tile(np.array([.5,.984],'f'),len(uv)))
        join([o,*parts[3:]],'Dachshund')
    else:
        join(parts,'Dachshund')
        p=points(o)[:-2*n]
        ears=(np.arange(len(p))>=nb).astype('f')
        col[:-2*n]=paint(p,ears,grain(p,ears)[1])
    for i in [nb+2*ne,nb+2*ne+n]:
        col[i:i+n]=BLACK
        col[i:i+4*64]=(.009,.005,.003)
    c.colors(o,col)


def zones():
    ball,hull=c.zone_ball,c.zone_hull
    zone('head','head',[ball((0,-227,334),(68,70,66))])
    zone('ears','head',[ball((s*70,-206,307),(42,59,79),-6,10,7) for s,_ in sides])
    zone('chin','head',[ball((0,-272,274),(52,79,41),-12)])
    zone('chest','chest',[hull('Chest',[
        (66,-178,49,56),(102,-180,86,82),(157,-191,98,91),
        (210,-191,92,83),(263,-209,69,73),(315,-215,53,52)])])
    # Transverse loops keep the whole saddle selectable at a grazing angle.
    def saddle(name,bone,rows):
        zone(name,bone,[loft('Saddle',[[(a*cos(t),y,z+b*sin(t)) for t in np.arange(16)*pi/8]
             for y,z,a,b in rows])])
    saddle('back','spine',[(-178,210,87,43),(-129,200,97,58),(-80,197,88,55),
            (0,194,78,57),(72,199,73,58),(119,205,88,55),(162,216,79,42)])
    saddle('belly','spine',[(-140,133,76,75),(-83,129,86,81),
            (-7,143,77,75),(55,150,70,59),(127,155,72,52)])
    zone('rump','pelvis',[hull('Rump',[
        (74,154,77,47),(112,162,90,71),(157,162,99,84),(209,153,93,83),(257,144,54,43)])])
    zone('paws','root',[loft('Leg',[ellipse((s*cx,y,z),(r,b),7) for z,y,r,b in path]) for s,_ in sides for cx,path in [
        (54,[(-9,-197,38,47),(24,-197,40,51),(47,-172,35,35),(75,-164,38,38),(110,-160,42,45)]),
        (49,[(-9,190,38,46),(24,190,40,51),(47,214,32,33),(81,211,38,40),(121,160,45,61)])]])
    path=[whip(t) for t in np.linspace(0,1.05,12)]
    zone('tail','tail_2',[c.sweep('Tail',path,[(28-i,28-i) for i in range(len(path))],steps=12)])


def export():
    """Run the shared asset validator, then just this breed's game tests."""
    import subprocess
    raw=c.work.parent/'dachshund.raw.glb'
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(raw),export_animations=False,
        export_morph_normal=True,export_try_sparse_sk=True,export_image_format='WEBP',
        export_image_quality=81,export_vertex_color='ACTIVE',export_yup=True)
    c.check(raw)
    subprocess.run(['node','scripts/dogs/compress.mjs','dachshund'],cwd=c.ROOT,check=True)
    assert c.target.stat().st_size<=5_000_000
    subprocess.run(['node','--test','--test-name-pattern=^dachshund:','tests/dogs.test.mjs'],
                   cwd=c.ROOT,check=True)


def make_coat():
    o,clay=body()
    parts=[o,ear(1),ear(-1)]
    lids=[]
    for s,side in sides:
        l,poses=c.eye(side,np.array(joints['eye'][0])*[s,1,1],13.6,coat,eye_mat,IRIS,slant=.56,gaze_out=.31)
        parts.append(l)
        lids.append(poses)
    nb,ne=[len(part.data.vertices) for part in parts[:2]]
    n=len(lids[0][0])
    surface(parts,clay,nb,ne,n)
    p=points(o)
    x,y,z=p.T
    changes=[]
    for i in range(3):
        q=p.copy()
        face=ramp(y,-230,-270)*ramp(y,-323,-277)
        cheek=face*np.exp(-((z-320)/16)**2)
        if i:
            q[:,2]+=(7 if i==1 else -9)*face*np.exp(-((z-302)/17)**2)
            if i==1:
                q[:,0]+=np.sign(x)*cheek*2
                q[:,2]+=cheek*4
            else:
                q[:,2]+=face*ramp(abs(x),31,11)*np.exp(-((z-364)/13)**2)*9
        q[nb:nb+2*ne]=p[nb:nb+2*ne]
        q[-2*n:]=np.concatenate([l[i] for l in lids])
        changes.append(q)
    c.shapes(o,changes)
    skin(o,weights(p,nb,ne))
    return o


def inspect(i,o,rig):
    c.rotate('head',35 if i==4 else 0,'Z')
    for _,side in sides:
        c.rotate('ear_'+side+'_1',30 if i==4 else 0,'X')
    c.rotate('pelvis',-5 if i==5 else 0,'Z')
    c.rotate('spine',4.75 if i==5 else 0,'Z')
    b=rig.pose.bones['pelvis']
    b.location=b.bone.matrix_local.to_3x3().inverted()@c.V((.014 if i==5 else 0,0,0))


if __name__=='__main__':
    draft='--draft' in sys.argv
    bake=not draft or '--bake' in sys.argv
    c.start('dachshund')
    coat=material('coat',BLACK,.7)
    eye_mat=material('eye',(.04,.04,.04),.12)
    nose_mat=material('nose',(.026,.018,.014),.35)
    claw=material('claw',(.073,.042,.025),.47)
    mouth_mat=material('mouth',(.027,.007,.009),.45)
    c.armature(joints)
    dog=make_coat()
    c.nose((0,-345,319),32,nose_mat)
    mouth()
    paws=c.paws((52,-184),(49,205),claw,11)
    p=points(paws)
    p[:,1]-=2*ramp(p[:,2],2,5)
    turn(p)
    write(paws,p)
    if bake:
        zones()
        export()
    if '--quick' not in sys.argv:
        c.contact(dog,(0,-.247,.31),(0,-.021,.192),.39,draft,
                  wag=(60,12,30),face_span=.218,tongue_out=.011,pose=inspect)
