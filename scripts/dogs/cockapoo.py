"""Apricot Cockapoo. From the game root run
blender -b -t 4 --factory-startup --python-exit-code 1 -P scripts/dogs/cockapoo.py --
Add --draft for previews, --quick for export without the contact sheet.
"""
import sys
import subprocess
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as c
from common import (np, bpy, math, V, pi, sin, cos, material, ramp, split, oval,
                    loft, ellipse, points, skin, join, zone, tint)

sides = [(1,'l'),(-1,'r')]
joints = dict(
    pelvis=[(0,120,296),(0,188,318)],
    body=[(0,120,296),(0,-54,298),(0,-136,336),(0,-175,454),(0,-252,461)],
    jaw=[(0,-208,441),(0,-253,439),(0,-275,439)],
    tail=c.resample([(0,181,332),(0,218,313),(1,244,275),(15,256,217),
                     (33,278,166),(42,281,126),(44,269,94)]),
    ear=[(54,-174,509),(84,-157,424),(81,-152,337)],
    eye=[(32,-224,491),(32,-254,491)],
    front=[(60,-153,293),(60,-133,199),(60,-142,69),(60,-175,12)],
    hind=[(58,124,296),(58,109,192),(58,189,106),(58,166,12)])

def lip(y):
    return 437+10*np.exp(-((y+232)/19)**2)+6*np.exp(-((y+293)/12)**2)

def form():
    clay=c.Clay((-132,-324,-12),(132,264,588),pitch)
    d=clay.dab
    # Ribcage, brisket, rise of the loin and hindquarters
    d((0,-64,275),(82,147,98))
    d((0,40,292),(71,135,76),24,4)
    d((0,121,291),(79,90,80),22)
    d((0,-142,288),(82,91,102),22,17)
    d((0,-159,371),(75,80,119),23,17)
    d((0,-171,428),(66,72,89),14,20)
    # Skull and stop
    d((0,-178,470),(68,67,68),15)
    d((0,-202,460),(61,50,52),10)
    d((0,-248,460),(42,39,26),13,7)
    d((0,-254,425),(38,33,23),7)
    d((0,-274,421),(25,17,18),5)
    d((0,-275,457),(21,16,20),6)
    for s,_ in sides:
        def dab(x,y,z,a,b,h,k=9,angle=0):
            d((s*x,y,z),(a,b,h),k,angle)
        dab(42,-205,453,24,37,36)
        dab(27,-215,508,30,25,21,10,8)
        dab(39,-221,475,23,20,16,6)
        d((s*34,-243,491),(16,20,10),3,0,True)
        dab(21,-254,451,29,34,28,6,9)
        dab(34,-231,444,22,29,27,6,-10)
        # Shoulder and feathered foreleg
        dab(59,-133,309,36,56,69,13,-22)
        dab(60,-153,268,36,49,68,11,16)
        dab(60,-133,207,33,38,63,12,9)
        dab(60,-138,144,28,29,80,12,-4)
        dab(60,-143,81,26,24,60,11,-4)
        dab(60,-148,49,26,26,45,9,-14)
        # Stifle, calf and hock
        dab(57,127,281,37,73,88,17,-8)
        dab(58,112,225,36,60,80,12,-19)
        dab(58,115,193,32,39,52,11,13)
        dab(58,151,155,29,36,78,16,43)
        dab(58,186,116,25,29,41,12,27)
        dab(58,185,73,24,23,59,9,-6)
        dab(58,177,42,24,25,35,7,-12)
        for x,y in [(60,-156),(58,169)]:
            dab(x,y,25,31,33,24,6,-15)
            for i in (-1.5,-.5,.5,1.5):
                dab(x+i*15,y-32+abs(i)*7,16,10,24,22 if abs(i)<1 else 19,1.6,-9)
    return clay

def cleft(clay):
    # A curved slit with a blind end inside the cheek.
    x,y,z=np.ogrid[-132:132:pitch,-324:-204:pitch,396:480:pitch]
    f=clay.field[:,:round(120/pitch),round(408/pitch):round(492/pitch)]
    f[:]=np.maximum(f,np.minimum(-211-y-.004*x*x,2.6-abs(z-lip(y))))

def pinna(s):
    clay=c.Clay((-150,-252,300),(150,-48,564),pitch)
    clay.dab((s*57,-171,487),(23,41,38),6,14)
    clay.dab((s*77,-164,447),(24,46,72),10,12)
    clay.dab((s*83,-153,393),(26,51,60),10,10)
    clay.dab((s*81,-157,361),(20,34,26),8)
    return clay

def plume():
    clay=c.Clay((-72,120,48),(72,372,420),pitch)
    for y,z,w,r,h,a in [(206,314,24,25,60,53),(240,269,29,30,71,25),
                        (259,209,31,32,76,17),(273,155,34,36,64,15),
                        (275,124,27,29,34,-11)]:
        clay.dab((0,y,z),(w,r,h),10,a)
    return clay

IRIS=[(.003,.0015,.001)]*2+[(.031,.009,.004),(.082,.026,.009),(.172,.068,.022),
      (.123,.042,.014),(.012,.004,.002),(.097,.051,.032),(.24,.15,.081)]

def mouth():
    parts=[]
    for j,parent in enumerate(('head','jaw')):
        gum=oval('Lip',(0,-249,431 if j else 446),(31,30,4),mouth_mat,32,9)
        c.colors(gum,np.tile((.025,.007,.005),(len(points(gum)),1)))
        parts.append(skin(gum,parent))
        for s,_ in sides:
            for y in [-268,-252,-241]:
                parts.append(c.tooth((s*21,y,434.4 if j else 443.6),(7 if y==-268 else 4)*(2*j-1),
                                     (2.7,3),mouth_mat,parent,(-s,1)))
    rim=loft('Rim',[[(32*math.sqrt(1-((y+250)/32)**2)*cos(a),y,lip(y)-5.1+3.2*sin(a))
                     for a in np.arange(20)*pi/10] for y in np.linspace(-281,-219,24)],mouth_mat)
    c.colors(rim,np.tile((.017,.005,.004),(len(points(rim)),1)))
    parts.append(skin(rim,'jaw'))
    c.tongue((0,-249,448),(18,33,5.2),mouth_mat,droop=.04)
    join(parts,'Mouth')

def weights(p,regions):
    x,y,z=p.T
    body,tail,left,right=regions
    w={'trunk':body.astype(float),'tail':tail.astype(float)}
    c.tail_weights(w,joints,p)
    for s,side in sides:
        for leg,start,end in [('front',-44,-95),('hind',36,90)]:
            mask=ramp(y,start,end)*ramp(x*s,0,47)*ramp(z,348,206)
            mask=np.maximum(mask,ramp(z,204,158)*ramp(y,start,end)*(x*s>0))
            c.leg_weights(w,joints,z,leg,side,mask,44,29)
    split(w,'trunk','neck',ramp(z-.36*(y+160),318,417))
    split(w,'neck','head',ramp(z-.49*(y+180),370,451))
    split(w,'head','jaw',ramp(y+.004*x*x,-209,-222)*ramp(z-lip(y),1,-1))
    split(w,'trunk','pelvis',ramp(y,16,128))
    split(w,'trunk','chest',ramp(y,8,-131))
    w['spine']=w.pop('trunk')
    w['head']+=(~np.any(regions,axis=0))|left|right
    for mask,side in [(left,'l'),(right,'r')]:
        c.ear_weights(w,joints,p,side,mask*ramp(z,518,474))
    return w

def paint(p,index):
    x,y,z=p.T
    x=abs(x)
    if index>=2:
        return tint((.25,.078,.021),(.47,.166,.047),ramp(z,322,512))
    cream=np.maximum(ramp(y,-172,-233)*ramp(x,85,44)*ramp(z,505,448),
                     ramp(x,54,25)*ramp(z,236,145))
    col=tint((.58,.267,.092),(.88,.548,.26),cream)
    col*=1+.046*np.sin(.67*x+.19*z+.22*y+1.6*np.sin(.06*z+.043*y))[:,None]
    eye=np.hypot((x-33)/16,(z-491)/11)
    col=tint(col,(.025,.008,.004),ramp(eye,1.42,.83)*ramp(y,-212,-237))
    edge=ramp(y,-216,-233)*ramp(abs(z-lip(y)),2.3,.15)
    edge=np.maximum(edge,ramp(y,-206,-227)*ramp(x,54,38)*ramp(y,-289,-279)*ramp(abs(z-lip(y)),15,4))
    philtrum=ramp(y,-282,-289)*ramp(x,2.2,.4)*ramp(z,465,451)*ramp(z,438,442)
    # Fine curved brush marks along the moustache and central beard.
    muzzle=ramp(y,-244,-283)*ramp(z,395,416)*ramp(z,486,465)
    grain=1.35*x+.023*(z-431)**2*ramp(z,433,452)+.46*y
    col*=1+muzzle[:,None]*(.064*np.sin(grain)-.12*np.maximum(0,np.cos(1.62*grain))**6)[:,None]
    return col*(1-.96*np.maximum(edge,philtrum)[:,None])

def face(o,lids,regions):
    p=points(o)
    x,y,z=p.T
    changes=[]
    n=len(lids[0][0])
    for i in range(3):
        q=p.copy()
        cheek=regions[0]*ramp(y,-201,-232)*ramp(y,-285,-246)
        if i:
            q[:,2]+=(12 if i==1 else -9)*cheek*np.exp(-((z-441)/17)**2)
            if i==1:
                flush=cheek*np.exp(-((z-466)/16)**2)
                q[:,0]+=np.sign(x)*flush*3
                q[:,2]+=flush*4
            else:
                q[:,2]+=12*cheek*ramp(abs(x),47,14)*np.exp(-((z-509)/17)**2)
        q[-2*n:]=np.concatenate([l[i] for l in lids])
        changes.append(q)
    c.shapes(o,changes)
    skin(o,weights(p,regions))

class Scrolls(c.Fur):
    """Each lock uses its own bent coordinates. A comma winds around a
    centre of curvature, a wave reverses its bend through the waist.
    Store groove shading in the same field so it follows the carving."""
    def stroke(self,center,normal,flow,length,width,depth,bend,lift=0):
        n=V(normal).normalized()
        u=V(flow)
        u=(u-n*u.dot(n)).normalized()
        self.locks.append((V(center),n,u,n.cross(u),length,width,depth,lift,bend))

    def cast(self,center,normal,flow,L,W,H,bend,lift=0,reach=132):
        n=V(normal).normalized()
        p,v,_,_=self.tree.ray_cast(V(center)+n*reach,-n,reach*1.18)
        if p is None:
            return
        jitter=self.rng.uniform(-.105,.105,4)
        self.stroke(p,n.lerp(v,.63),V(flow)+n.cross(V(flow))*float(jitter[0]),
                    L*(1+jitter[1]),W*(1+jitter[2]),H*(1+jitter[3]),bend,lift)

    def merge(self):
        clay=self.clay
        for center,n,d,b,L,W,H,A,bend in self.locks:
            center=np.asarray(center)
            turn=abs(bend)
            extent=(np.abs(d)*(.63*L)+np.abs(b)*(.98*W+.14*L)+
                    np.abs(n)*(H+abs(A)+11)+clay.pitch*2)
            lo=np.maximum(0,np.floor((center-extent-clay.low)/clay.pitch).astype(int))
            hi=np.minimum(clay.field.shape,np.ceil((center+extent-clay.low)/clay.pitch).astype(int))
            if np.any(hi<=lo):
                continue
            region=tuple(map(slice,lo,hi))
            xyz=np.ix_(*[np.arange(i,j,dtype='f')*clay.pitch+float(l-c0)
                         for i,j,l,c0 in zip(lo,hi,clay.low,center)])
            def dot(v):
                return sum(a*float(k) for a,k in zip(xyz,v))
            x,y,z=dot(d),dot(b)*float(np.sign(bend)),dot(n)
            if turn>=1:
                # The broad outer shoulder gives way to an inward hook.
                R=float(L/turn)
                dy=R-y-float(W*.18)
                t=.5+np.arctan2(x,dy)/float(turn)
                u=R-np.sqrt(x*x+dy*dy)
            else:
                t=.5+x/float(L)
                u=y-float(turn*W)*np.sin(6.7*t-.7)
            s=np.clip(t,0,1)
            profile=np.sqrt(np.maximum(.0,4*s*(1-s)))*(1.16-.34*s)
            half=profile*float(W*.54)
            q=u/(half+.5)
            # Fluting follows the swept centre line, fanning near the root.
            a=q+.09*np.sin(4.7*s)
            flute=(np.exp(-((a-.46)*10)**2)+.85*np.exp(-((a+.36)*11)**2)
                   +.56*np.exp(-((a+.72)*14)**2))*profile
            height=float(H)*profile
            arch=height*(1+.11*np.exp(-((a-.06)*5)**2))-.177*float(H)*flute
            h=float(A)*s*.94-2.6*(1-s)-float(L*.26)*(s-.42)**2
            # Deep keel seats the curl in the continuous surface.
            dz=z-h
            shape=(np.sqrt(q*q+(dz/(.65+np.where(dz>0,arch,height+13*profile)))**2)-1)*(height+.75)
            shape=np.maximum(shape,np.maximum(-t,t-1)*float(L))
            grain=np.sin(23*a+2*s)+.7*np.sin(34*a-3*s)
            shade=(float(self.rng.uniform(-8,10))+s*21+grain*10-flute*46
                   -ramp(abs(q),.67,1)*49-ramp(dz,4,-3)*30+13*np.exp(-(a*5)**2))
            f=clay.field[region]
            where=shape<f
            self.dark[region][where]=np.clip(shade[where],-86,62).astype('i1')
            f[:]=c.smooth_min(f,shape,2.6)
        print('Carved',len(self.locks),'curls',flush=True)

def fleece(f):
    rng=f.rng
    def curl():
        return float(rng.choice([-1,1])*rng.choice([.23,.26,.29,2.3,2.65,3.1]))
    # Mantle, with a parting down the spine. Leave the underside smooth.
    for j,y in enumerate([-96,-43,10,62,115,162]):
        for k in range(-4,5):
            a=(k+.44*(j%2))*.46
            x,z=sin(a),cos(a)
            if (j in (0,4,5) and z<.54) or (j==3 and z<-.19):
                continue
            f.cast((0,y+8*sin(3*j+k*4),287),(x,0,z),
                   (x*.36,1,-.48+.32*z+.52*cos(k*7+j)),93,53,12,curl(),8)
    # Neck ruff and breast. Stagger the waves down the centre.
    for j,(y,z,N) in enumerate([(-168,417,12),(-153,374,13),(-143,334,14),
                               (-135,292,13),(-129,249,12),(-124,211,10)]):
        for k in range(N):
            a=(k+.45*(j%2))*2*pi/N
            x,r=sin(a),-cos(a)
            if (j==0 and r<-.32) or (r>-.46 and j>=2) or (r>.57 and j==1):
                continue
            f.cast((0,y,z+9*cos(3*a+j)),(x,r,0),(-x*.4,.36,-1),
                   83 if j<4 else 66,47 if j<4 else 39,13,curl(),8)
    for s,_ in sides:
        # Scapula, thigh, breeches. Broad, interlocking waves.
        for leg,rows in enumerate([[(-139,331),(-146,290),(-138,244),(-134,207)],
                                  [(125,328),(127,285),(120,248),(112,209),(128,177)]]):
            for j,(y,z) in enumerate(rows):
                for k in range(5):
                    a=(k+.36+.33*(j%2))*pi/5
                    x,r=s*sin(a),cos(a)
                    if (r>.73 and not leg and j<3) or (leg and r<-.66 and j<3):
                        continue
                    f.cast((s*57,y,z+10*sin(4*k+j)),(x,r,0),
                           (x*.12,.53*r+(.55 if leg else -.39)+.36*cos(j*2+k),-1),
                           88-j*5,48-j*2,13-j*.9,curl(),8,95)
        for z in [322,278,239]:
            f.cast((s*26,124,z),(s*.18,1,0),(s*.4,0,-1),81,44,12,curl(),7,110)
        # Small alternating S waves on tubular feathering.
        for leg,rows in enumerate([[(-135,170),(-139,131),(-142,94),(-146,57)],
                                  [(161,147),(183,114),(185,82),(179,53)]]):
            for j,(y,z) in enumerate(rows):
                for k in range(6):
                    a=(k+.48*(j%2))*pi/3
                    x,r=s*sin(a),-cos(a)
                    if leg and j==0 and r<-.9:
                        continue
                    f.cast((s*59,y,z+5*sin(a*3+j)),(x,r,0),
                           (0,.6 if leg and j<2 else -.16,-1),
                           70-4*j,34-1.4*j,9-j*.65,s*rng.choice([-.17,.19,.21,-1.85]),4,51)
    # Curly crown and nape
    for j in range(4):
        a=j*.56-.28
        for k in range(-2,3):
            b=(k+.36*(j%2))*.44
            f.cast((0,-176,470),(sin(b),sin(a)*cos(b),cos(a)*cos(b)),
                   (.6*cos(4*k+j),1,-.25),64,37,12,curl(),5,96)
    for s,_ in sides:
        def stroke(p,n,d,*args):
            f.stroke(*[(s*x,y,z) for x,y,z in [p,n,d]],*args)
        # Arched brows with curved ends, away from the eye opening
        stroke((30,-232,517),(.32,-1,.52),(1,.28,-.04),57,27,13,-s*2.65,6)
        stroke((49,-222,510),(.7,-1,.36),(.66,.34,-1),44,19,10,s*.17,4)
        stroke((19,-216,531),(.22,-.6,.78),(1,.24,-.18),54,26,10,-s*2.15,5)
        # Swept handlebar moustache. Leave the centre line and nose clear.
        stroke((24,-281,455),(.52,-1,.23),(.68,.1,-1),53,31,13,-s*2.48,4)
        stroke((42,-263,454),(.88,-.62,.1),(.4,.42,-1),48,25,10,-s*2.4,4)
        stroke((53,-239,456),(1,-.35,.14),(.1,.15,-1),38,24,8,s*2.1,4)
        stroke((11,-285,421),(.27,-1,-.31),(.26,.22,-1),31,25,8,-s*1.5,3)
        stroke((31,-266,419),(.7,-.61,-.4),(.21,.47,-1),32,20,7,-s*1.9,3)

def feathers(f,s):
    if not s:
        for j,(y,z) in enumerate([(219,305),(245,263),(260,220),(272,177),(276,135)]):
            for k in range(6):
                a=(k+.39*(j%2))*pi/3
                slope=[.88,.46,.34,.24,-.12][j]
                f.cast((0,y,z),(cos(a),sin(a),slope*sin(a)),(0,slope,-1),
                       86,43,12,f.rng.choice([.23,-.26,.28,-2.6]),8,61)
        return
    # Long flat curls that drape over the rim onto the inner surface.
    for j,(x,y,z) in enumerate([(68,-168,477),(80,-160,431),(84,-155,389),(82,-154,363)]):
        for k in range(9):
            a=(k+.35*(j%2))*2*pi/9
            dx,dy=s*cos(a),sin(a)
            inner=cos(a)<-.3
            f.cast((s*x,y,z+6*cos(3*a)),(dx,dy*.69,0),
                   (s*.17,.21+.17*cos(k+j),-1),
                   [72,103,87,56][j],32 if inner else 37,6 if inner else 10,
                   s*(.19 if (k+j)%3 else -.21),2 if inner else 5,70)

def separate_fold(o):
    """Release the tangent contact on the back of the right stifle.
    The reduced surface can leave a triangular neck less than half a
    millimetre across. Split its rim and close both ends independently.
    """
    m=o.data
    if len(m.vertices)-len(m.edges)+len(m.polygons)==2:
        return
    bm=c.bmesh.new()
    bm.from_mesh(m)
    centre=V((-.0852,.085,.1577))
    rim={v for v in bm.verts if (v.co-centre).length<.0005}
    edges=[e for e in bm.edges if all(v in rim for v in e.verts)]
    if len(rim)==len(edges)==3 and not bm.faces.get(list(rim)):
        c.bmesh.ops.split_edges(bm,edges=edges)
        boundary=[e for e in bm.edges if e.is_boundary]
        caps=c.bmesh.ops.holes_fill(bm,edges=boundary,sides=3)['faces']
        assert len(caps)==2
        for cap in caps:
            cap.smooth=True
            if any(e.other_vert(v).co.y>.086 for v in cap.verts for e in v.link_edges):
                for v in cap.verts:
                    v.co.y+=.00032
        c.bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(m)
        m.update()
    bm.free()

def sculpt(clay,index):
    base=clay.surface('Block',coat,0,4)
    fur=Scrolls(clay,base,101+index)
    bpy.data.objects.remove(base,do_unlink=True)
    if index==0:
        fleece(fur)
    else:
        feathers(fur,[None,0,1,-1][index])
    fur.merge()
    # Close hairline channels between overlapping tips before cutting
    # the lips. A three-sample closing touches only the narrowest cuts.
    sealed=clay.field.copy()
    for combine in (np.minimum,np.maximum):
        for axis in range(3):
            a=np.moveaxis(sealed,axis,0)
            a[1:-1]=combine(a[1:-1],combine(a[2:],a[:-2]))
    void=(sealed<0)&(clay.field>=0)
    clay.field[void]=sealed[void]
    del sealed,a,void
    if index==0:
        cleft(clay)
    o=clay.surface('Carving',coat,0,2)
    if index==0:
        p=points(o)
        x,y,z=p.T
        z[:]=np.maximum(0,z-2*ramp(z,12,1))
        dz=z-lip(y)
        z-=np.tanh(dz/1.8)*ramp(y,-218,-240)*ramp(abs(dz),16,3)*2.57
        o.data.vertices.foreach_set('co',(p*.001).ravel())
    high=c.reduce_body(o,bake,[68400,7900,8300,8300][index])
    if index==0:
        separate_fold(o)
    m=o.data
    print('Sculpt Euler characteristic',len(m.vertices)-len(m.edges)+len(m.polygons),flush=True)
    detail=high if bake else o
    p=points(detail)
    visibility=c.occlusion(clay,detail,len(p)) if bake else np.ones(len(p))
    col=fur.pigment(p,paint(p,index))
    # Separate the shells for projection so an ear cannot paint the cheek.
    for obj in ([o,high] if bake else [o]):
        q=points(obj)
        q[:,0]+=index*360
        obj.data.vertices.foreach_set('co',(q*.001).ravel())
        obj.data.update()
    return o,high,col,visibility

def make_coat():
    parts,details,rgb,visibility=[],[],[],[]
    sizes=[]
    for i,clay in enumerate([form(),plume(),pinna(1),pinna(-1)]):
        o,high,col,ao=sculpt(clay,i)
        parts.append(o)
        sizes.append(len(o.data.vertices))
        details.append(high)
        rgb.append(col)
        visibility.append(ao)
    o=join(parts,'Cockapoo')
    if bake:
        high=join(details,'Relief')
        c.painted_detail(high,np.concatenate(rgb),np.concatenate(visibility))
        c.unwrap(o)
        c.coat_maps(o,high,size=2048,distance=.00155)
        rgb=[np.ones((sum(sizes),3))]
    lids=[]
    parts=[o]
    for s,side in sides:
        l,poses=c.eye(side,np.array(joints['eye'][0])*[s,1,1],17,coat,eye_mat,IRIS,
                      slant=.29,gaze_out=.19,tilt=.1)
        if bake:
            uv=l.data.uv_layers.new(name='Atlas').uv
            uv.foreach_set('vector',np.tile(np.array([.5,.984],'f'),len(uv)))
        parts.append(l)
        lids.append(poses)
        rgb.append(tint((.019,.006,.003),(.59,.302,.117),
                        ramp(np.repeat(np.arange(13),64),3,9)))
    join(parts,'Cockapoo')
    col=np.concatenate(rgb)
    if bake:
        o.data.color_attributes['Paint'].data.foreach_set('color',np.column_stack((col,np.ones(len(col)))).astype('f').ravel())
    else:
        c.colors(o,col)
    idx=np.arange(len(o.data.vertices))
    regions=[(idx>=a)&(idx<b) for a,b in zip(np.cumsum([0]+sizes),np.cumsum(sizes))]
    p=points(o)
    for i,mask in enumerate(regions):
        p[mask,0]-=i*360
    p[regions[1],0]+=44*ramp(p[regions[1],2],294,101)
    o.data.vertices.foreach_set('co',(p*.001).ravel())
    o.data.update()
    for mask in regions[2:]:
        print('Ear bounds',p[mask].min(axis=0),p[mask].max(axis=0),flush=True)
    face(o,lids,regions)
    return o

def zones():
    ball,hull=c.zone_ball,c.zone_hull
    zone('head','head',[ball((0,-180,477),(96,91,89))])
    ear_rows=[(307,81,-155,29,44),(341,84,-155,50,69),(389,83,-154,59,81),
              (440,78,-162,57,79),(487,70,-167,57,71),(516,67,-168,55,64),
              (544,57,-172,30,37)]
    zone('ears','head',[loft('Hang',[ellipse((s*x,y,z),(w,r),10)
                      for z,x,y,w,r in ear_rows]) for s,_ in sides])
    zone('chin','head',[ball((0,-240,403),(67,77,54),12)])
    zone('chest','chest',[hull('Bib',[
        (155,-129,77,43),(196,-136,105,82),(265,-143,124,123),
        (343,-151,121,115),(390,-159,111,115),(453,-170,83,87)])])
    zone('back','spine',[ball((0,-20,321),(119,164,91))])
    zone('rump','pelvis',[hull('Croup',[
        (159,120,86,52),(228,119,117,103),(303,121,129,119),
        (358,118,110,95),(399,110,63,53)])])
    zone('belly','spine',[ball((0,-17,248),(113,125,97),11)])
    zone('paws','root',[loft('Foot',[ellipse((s*x,y,z),(r,b),7) for z,y,r,b in path])
                         for s,_ in sides for x,path in [
        (60,[(-8,-170,49,65),(33,-170,53,70),(72,-145,53,52),(146,-138,53,59),(210,-134,62,64)]),
        (58,[(-8,150,49,65),(33,150,53,70),(76,184,49,51),(120,184,53,63),(192,115,66,91)])]])
    zone('tail','tail_2',[loft('Brush',[ellipse((44*ramp(z,294,101),y,z),(r,b),12)
                            for z,y,r,b in [(68,277,25,38),(110,277,61,63),(165,272,68,73),
                            (229,255,64,67),(290,233,61,76),(338,203,55,76),(366,184,31,45)]])])

def export():
    # Limit the Node test run to this dog while other breeds are in progress.
    raw=c.work.parent/'cockapoo.raw.glb'
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(raw),export_animations=False,export_morph_normal=True,
        export_try_sparse_sk=True,export_image_format='WEBP',export_image_quality=81,
        export_vertex_color='ACTIVE',export_yup=True)
    c.check(raw)
    subprocess.run(['node','scripts/dogs/compress.mjs','cockapoo'],cwd=c.ROOT,check=True)
    assert c.target.stat().st_size<=5_000_000
    subprocess.run(['node','--test','--test-name-pattern=^cockapoo:','tests/dogs.test.mjs'],
                   cwd=c.ROOT,check=True)

def pose(i,coat,rig):
    for name,degrees in [('neck',15),('head',20),('pelvis',-10),('spine',10)]:
        c.rotate(name,degrees if i==4 else 0,'Z')
    pelvis=rig.pose.bones['pelvis']
    pelvis.location=pelvis.bone.matrix_local.to_3x3().inverted()@V((.009 if i==4 else 0,0,0))
    for _,side in sides:
        c.rotate('ear_'+side+'_1',30 if i==4 else 0,'X')
        c.rotate('ear_'+side+'_2',12 if i==4 else 0,'X')

if __name__=='__main__':
    draft='--draft' in sys.argv
    pitch=2 if draft else 1.5
    bake=not draft or '--bake' in sys.argv
    c.start('cockapoo')
    coat=material('coat',(.52,.24,.09))
    eye_mat=material('eye',(.04,.04,.04),.12)
    nose_mat=material('nose',(.036,.017,.009),.34)
    claw=material('claw',(.117,.061,.028),.52)
    mouth_mat=material('mouth',(.028,.007,.01),.4)
    c.armature(joints)
    dog=make_coat()
    c.nose((0,-291,471),40,nose_mat)
    mouth()
    c.paws((60,-156),(58,169),claw,15)
    zones()
    if bake:
        export()
    if '--quick' not in sys.argv:
        c.contact(dog,(0,-.204,.458),(0,0,.275),.552,draft,
                  wag=(58,15,30),face_span=.284,tongue_out=.016,pose=pose)
