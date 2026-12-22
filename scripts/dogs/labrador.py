"""Yellow Labrador. From the project root:
blender -b -t 4 --factory-startup --python-exit-code 1 -P scripts/dogs/labrador.py --
Use --draft for quick previews, --review for a quick export with previews.
"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import common as c
from common import np, bpy, V, pi, sin, cos, ramp, tint, split, points, skin, loft, ellipse, zone

sides=[(1,'l'),(-1,'r')]
# mm. Resting tail follows a shallow S down to the hock.
tail_path=np.array([(0,266,431),(0,287,407),(0,304,379),(0,333,310),
                    (0,367,254),(0,412,211),(0,440,191)])
joints=dict(
    pelvis=[(0,183,451),(0,261,469)],
    body=[(0,183,451),(0,-94,455),(0,-249,526),(0,-311,661),(0,-433,693)],
    jaw=[(0,-378,645),(0,-504,641),(0,-520,639)],
    tail=c.resample(tail_path),
    ear=[(74,-338,741),(110,-331,688),(100,-367,631)],
    eye=[(39,-405,723),(39,-446,723)],
    front=[(86,-294,430),(86,-247,298),(86,-257,93),(86,-310,17)],
    hind=[(76,179,452),(76,175,313),(76,286,178),(76,263,17)])

def lip(y,x=0):
    # Use the same curved surface for the cut, paint and skinning. Keep
    # the commissure high and allow the flews to fall either side of it.
    return (639+10*np.exp(-((y+425)/20)**2)+8*np.exp(-((y+536)/24)**2)
            -3.7*ramp(y,-478,-525)*ramp(abs(x),5,41))

def tail(clay):
    # Distance to a cubic centreline, with a round tip and no segment seams.
    sel=np.s_[:,int((159-clay.low[1])/clay.pitch):,int((120-clay.low[2])/clay.pitch):]
    field=clay.field[sel]
    x,y,z=np.ix_(*[(np.arange(n,dtype='f')*clay.pitch+a)[k]
                   for n,a,k in zip(clay.field.shape,clay.low,sel)])
    t=np.clip((.58*(y-211)-.815*(z-491))/378,0,1)
    for _ in range(4):
        dy=211+345*t-408*t*t+292*t**3-y
        dz=491-165*t-390*t*t+255*t**3-z
        u=345-816*t+876*t*t
        v=-165-780*t+765*t*t
        t=np.clip(t-(dy*u+dz*v)/(u*u+v*v),0,1)
    r=(47+1*t-18*t*t)*np.sqrt(np.minimum(1,1.37-t)*np.minimum(1,6*(1.085-t)))
    field[:]=c.smooth_min(field,np.sqrt(x*x+dy*dy+dz*dz)-r,17)

def groom(f):
    for s,_ in sides:
        # Low overlapping bevels confined to the ruff and breeches.
        for j in range(2):
            for k in range(2,6):
                a=(k+.45+.34*j)*.365
                dx,dy=s*sin(a),-cos(a)
                f.ray((0,-295+21*j,595+21*dy-26*j),(dx,dy,0),
                      (-.32*s, .58+.44*dy,-1),48,28,3.3,-1.8,s*5,.1,reach=166)
        for k in range(6):
            a=k*.343
            f.ray((s*76,188,353+10*sin(3*k)),(s*cos(a),sin(a),0),
                  (0,.67,-1),51,30,4.1,2.8,s*6,.12,reach=129)
        for j in range(4):
            f.ray((0,312+j*15,361-j*28),(.67*s,-.83,-.39),
                  (0,.58,-1),42,22,3.2,.1,s*4,.05,reach=65)
        for y,z in [(-273,448),(-243,481),(-228,424),(-204,455),(-238,365),
                    (149,435),(181,414),(165,381),(205,314),(210,285)]:
            f.ray((s*84,y,z),(s,0,0),(0,-.68 if y<0 and z>410 else .78,-1),
                  78,3.2,0,1.25,-s*14,.08,reach=90)

def body():
    global fur
    pitch=3 if quick else 2
    clay=c.Clay((-180,-576,-24),(180,510,816),pitch)
    d=clay.dab
    # Deep keel, ribs, gently tucked loin, level saddle and broad croup.
    d((0,-128,418),(118,222,135),25,4)
    d((0,43,456),(104,194,99),37,3)
    d((0,165,454),(111,125,104),32,-3)
    d((0,-254,438),(111,142,149),35,13)
    d((0,-296,546),(99,110,175),35,23)
    d((0,-324,621),(89,94,119),23,18)
    # Occiput, stop, bridge and chin.
    d((0,-350,700),(91,91,76),19,3)
    d((0,-366,665),(79,71,56),17)
    d((0,-450,669),(50,82,41),14,4)
    d((0,-451,638),(46,72,27),12,1)
    d((0,-458,692),(39,65,20),9,12)
    for s,_ in sides:
        def dab(x,y,z,a,b,h,k=10,angle=0):
            d((s*x,y,z),(a,b,h),k,angle)
        dab(53,-367,676,38,57,52,14,17)
        dab(30,-409,744,21,25,16,7,9)
        dab(52,-399,703,25,29,20,9,-21)
        dab(58,-392,735,19,26,13,9,7)
        dab(38,-368,741,39,47,27,13)
        d((s*44,-435,723),(19,22,11),3,0,True)
        dab(24,-470,665,28,59,38,6,5)
        dab(36,-450,657,20,41,32,6,-7)
        dab(40,-344,423,45,37,97,11,25)
        dab(60,-326,510,33,43,102,10,-27)
        dab(65,-378,690,22,31,31,9,25)
        # Shoulder blade, shoulder point, elbow, forearm and wrist.
        dab(82,-233,476,51,75,109,10,-32)
        dab(84,-286,424,49,66,92,9,27)
        dab(85,-252,356,43,55,88,12,23)
        dab(86,-245,291,40,46,76,12,-6)
        dab(86,-253,198,31,32,119,13,-4)
        dab(86,-256,106,30,32,49,9,1)
        dab(86,-265,67,29,31,52,9,-14)
        dab(86,-232,101,19,15,21,5,4)
        # Quadriceps sweep towards the stifle. Calf and hock turn back.
        dab(75,179,424,60,104,124,24,9)
        dab(76,179,385,57,81,120,14,-14)
        dab(76,177,327,44,58,72,14,19)
        dab(76,224,271,41,53,115,13,43)
        dab(76,250,230,33,38,92,9,34)
        dab(76,284,172,29,32,45,10)
        dab(76,290,105,25,26,85,9,4)
        dab(76,288,57,28,31,43,8,-9)
        for center,y in [(86,-288),(76,271)]:
            dab(center,y,33,38,42,33,7,-16)
            for i in [-1.5,-.5,.5,1.5]:
                dab(center+18*i,y-39+9*abs(i),21,12.4,29,27 if abs(i)<1 else 24,2,-9)
    tail(clay)
    x,y,z=np.ogrid[-180:180:pitch,-576:-378:pitch,582:690:pitch]
    slot=clay.field[:,:198//pitch,606//pitch:714//pitch]
    slot[:]=np.maximum(slot,np.minimum(-403-y-.004*x*x,3.4-abs(z-lip(y,x))))
    o,fur=c.groomed(clay,coat,groom)
    p=points(o)
    x,y,z=p.T
    z[:]=np.maximum(0,z-2*ramp(z,16,1))
    dz=z-lip(y,x)
    z-=np.tanh(dz/2.35)*ramp(y,-411,-440)*ramp(abs(dz),24,5)*2.55
    x+=np.sign(x)*6*ramp(z,275,50)*ramp(y,-150,-211)
    y+=2.1*ramp(y,-502,-531)*ramp(abs(x),5,0)*ramp(z,681,661)*ramp(z,648,655)
    o.data.vertices.foreach_set('co',(p*.001).ravel())
    c.reduce_body(o,False,83600)
    return o

def ear(s):
    # Fold the rear edge around the temple. The leading edge rolls outwards
    # below the root and curls in towards the rounded tip.
    rings=[]
    keys=np.array([(0,67,-338,17,10),(.11,81,-342,34,20),(.31,101,-339,45,22),
                   (.47,110,-335,52,22),(.57,110,-336,52,20),(.68,108,-346,46,17),
                   (.87,101,-365,28,11),(.97,99,-371,14,7),(1,100,-372,4,3)])
    for t in np.linspace(0,1,36):
        x,y,w,b=[np.interp(t,keys[:,0],a) for a in keys.T[1:]]
        ring=[]
        for a in np.arange(48)*pi/24:
            u,v=sin(a),cos(a)
            fold=(18*u*u-6*sin(5*u+2*t)+4*u+4*sin(9*u-1.8*t))*sin(pi*t)**.7
            ring.append((s*(x+b*v-fold),y+w*u,766-139*t))
        rings.append(ring)
    o=loft('Ear',rings,coat)
    c.apply(o,'SMOOTH',factor=.8,iterations=7)
    c.apply(o,'TRIANGULATE')
    return o

IRIS=[(.002,.001,.001)]*2+[(.054,.019,.006),(.083,.031,.008),(.17,.075,.021),
                           (.12,.044,.012),(.009,.004,.003),(.04,.023,.012),(.093,.057,.031)]

def mouth():
    parts=[]
    def dark(o,col,bone):
        c.colors(o,np.tile(col,(len(points(o)),1)))
        parts.append(skin(o,bone))
    for j,bone in enumerate(['head','jaw']):
        dark(c.oval('Lip',(0,-460,635 if j else 648),(42,60,6),mouth_mat,40,10),(.033,.01,.01),bone)
        for s,_ in sides:
            for y in [-490,-464,-449,-434]:
                h=(9 if j else 14) if y==-490 else 8
                parts.append(c.tooth((s*27,y,632 if j else 646),h*(2*j-1),(4,5),mouth_mat,bone,(-s,2)))
    rings=[]
    for y in np.linspace(-522,-405,40):
        w=42*np.sqrt(max(.01,1-((y+464)/60)**2))
        rings.append([(w*cos(a),y,lip(y,w*cos(a))-4.1+4.4*sin(a)) for a in np.arange(24)*pi/12])
    dark(loft('Rim',rings,mouth_mat),(.014,.006,.005),'jaw')
    c.tongue((0,-464,648.5),(27,54,7.7),mouth_mat,droop=.065)
    c.join(parts,'Mouth')

def weights(o,p,count,ne):
    x,y,z=p.T
    # Section boundaries between the inside of the tail and the hocks.
    # Blend along mesh edges at the root so weights cannot cross the gap.
    levels=[140,200,250,275,300,325,345,360,386,425,475,530]
    lower=np.interp(z,levels,[328,312,287,270,251,243,234,229,226,237,259,284])
    upper=np.interp(z,levels,[361,345,309,294,282,270,268,290,309,323,333,349])
    tail=ramp(y-.011*x*x,lower,upper)
    edges=np.empty((len(o.data.edges),2),'i')
    o.data.edges.foreach_get('vertices',edges.ravel())
    a,b=np.vstack((edges,edges[:,::-1])).T
    degree=np.bincount(a,minlength=len(p))
    for _ in range(7):
        tail=.35*tail+.65*np.bincount(a,weights=tail[b],minlength=len(p))/degree
    tail=np.clip(tail,0,1)
    w={'trunk':1-tail,'tail':tail}
    for s,side in sides:
        for leg,start,end in [('front',-112,-193),('hind',47,128)]:
            mask=ramp(y,start,end)*ramp(x*s,0,55)*ramp(z,544,309)
            mask=np.maximum(mask,ramp(z,305,247)*ramp(y,start,end)*(x*s>0))
            c.leg_weights(w,joints,z,leg,side,mask,66,38)
    c.tail_weights(w,joints,p)
    split(w,'trunk','neck',ramp(z-.43*(y+256),470,616))
    split(w,'neck','head',ramp(z-.54*(y+319),561,674))
    blend=ramp(y,-410,-433)
    dz=z-lip(y,x)
    split(w,'head','jaw',ramp(y,-386,-427)*ramp(abs(x),76,58)*
          (blend*(dz<0)+(1-blend)*ramp(dz,12,-14)))
    for j,(_,side) in enumerate(sides):
        idx=slice(count+j*ne,count+(j+1)*ne)
        for val in w.values():
            val[idx]=0
        w['head'][idx]=1
        mask=np.zeros(len(p))
        mask[idx]=ramp(z[idx],755,711)
        # Horizontal slices prevent the rolled leading edge from changing
        # bones abruptly where the pinna turns back towards the cheek.
        prefix='ear_'+side+'_'
        split(w,'head',prefix+'1',mask)
        split(w,prefix+'1',prefix+'2',ramp(z,720,653))
    split(w,'trunk','pelvis',ramp(y,29,188))
    split(w,'trunk','chest',ramp(y,-20,-227))
    w['spine']=w.pop('trunk')
    return w

def paint(p):
    x,y,z=p.T
    x=abs(x)
    neck=ramp(y,-228,-349)
    light=np.maximum(ramp(z,478,269),neck*ramp(x,114,29)*ramp(z,666,527))
    light=np.maximum(light,ramp(y,-399,-490)*ramp(z,749,684))
    light=np.maximum(light,.46*ramp(y,-312,-402)*ramp(z,714,757))
    col=tint((.755,.389,.123),(.927,.704,.426),light)
    saddle=ramp(z,413,542)*ramp(y,-302,-148)
    col=tint(col,(.703,.324,.086),saddle*.64)
    thigh=np.exp(-((y-177)/97)**2-((z-359)/117)**2)
    shoulder=np.exp(-((y+263+.53*(z-423))/58)**2-((z-429)/101)**2)
    col=tint(col,(.91,.634,.344),np.maximum(thigh,shoulder)*ramp(x,61,101)*.89)
    tail=ramp(y,238,310)*ramp(x,73,41)
    col=tint(col,tint((.926,.642,.322),(.744,.369,.121),ramp(y+.68*z,516,597)),tail)
    # Umber around the rims, light eyebrows, shadow under the ear.
    socket=np.exp(-((x-46)/29)**2-((z-722)/20)**2)*ramp(y,-372,-418)
    col=tint(col,(.166,.072,.021),.81*socket)
    col*=1-.28*(np.exp(-((y+335)/43)**2-((z-673)/69)**2)*ramp(x,68,85))[:,None]
    brow=np.exp(-((x-31)/17)**2-((z-743)/12)**2)*ramp(y,-376,-418)
    col=tint(col,(.998,.828,.55),.86*brow)
    # Soft planes from the inner brows to the bridge, a warmer cheek
    # below the eye and a shadow on each side of the cream bib.
    bridge=ramp(y,-391,-428)*np.exp(-((x-20)/8)**2-((z-725)/26)**2)
    cheek=ramp(y,-362,-419)*np.exp(-((x-60+.58*(z-698))/16)**2-((z-698)/17)**2)
    bib=ramp(y,-305,-372)*np.exp(-((x-54-.39*(z-497))/13)**2-((z-497)/64)**2)
    col*=1-(.26*bridge+.31*cheek+.2*bib)[:,None]
    col=tint(col,(.94,.703,.403),.63*ramp(y,-425,-498)*ramp(z,719,689))
    for j in range(3):
        for i in range(5-j):
            u=y+520-8*i-3*j+1.3*sin(5*i+3*j)
            v=z-671+6*j+1.5*i+sin(11*i+4*j)
            dot=np.exp(-.47*u*u-.64*v*v)*ramp(x,21,42)
            col*=1-.57*dot[:,None]
    grain=.018*np.sin(.21*x+.17*y+.08*z+2*np.sin(z*.059))+.012*np.sin(.31*y+.34*x+.22*z)
    col*=1+grain[:,None]
    ink=np.hypot((x-44)/19,(z-723)/11)
    col=tint(col,(.064,.028,.009),ramp(ink,1.17,.77)*ramp(y,-389,-420))
    edge=ramp(y,-414,-432)*ramp(abs(z-lip(y,x)),3.3,1.1)
    philtrum=ramp(y,-518,-529)*ramp(x,3,0)*ramp(z,680,665)*ramp(z,648,655)
    palate=ramp(y,-518,-493)*ramp(x,46,32)*ramp(y,-391,-408)*ramp(abs(z-lip(y,x)),11,3)
    return tint(col,(.015,.007,.004),np.maximum.reduce([edge,philtrum,palate]))

def unit(a):
    return a/np.maximum(.00001,np.linalg.norm(a,axis=1,keepdims=True))

def atlas(o,size):
    """Rasterise position and tangent frame at texel centres. Work in model
    space so every cut runs uninterrupted across the UV island boundaries."""
    c.unwrap(o)
    data=o.data
    data.calc_tangents()
    loops=data.loops
    def read(collection,key,n,kind='f'):
        a=np.empty((len(collection),n),kind)
        collection.foreach_get(key,a.ravel())
        return a
    idx=read(loops,'vertex_index',1,'i').ravel()
    uv=read(data.uv_layers.active.uv,'vector',2)*size-.5
    tri=read(data.loop_triangles,'loops',3,'i')
    coords=uv[tri]
    lo=np.ceil(coords.min(axis=1)).astype(int)
    hi=np.floor(coords.max(axis=1)).astype(int)
    span=np.maximum(hi-lo+1,0)
    total=span.prod(axis=1)
    pixels=[]
    bary=[]
    triangles=[]
    for batch in np.array_split(np.arange(len(tri)),36):
        ix=np.repeat(batch,total[batch])
        k=np.arange(len(ix))-np.repeat(total[batch].cumsum()-total[batch],total[batch])
        xy=lo[ix]+np.column_stack((k%span[ix,0],k//span[ix,0]))
        a,b,d=coords[ix].transpose(1,0,2)
        def cross(u,v):
            return u[:,0]*v[:,1]-u[:,1]*v[:,0]
        det=cross(b-a,d-a)
        det[det==0]=1.e-10
        v=cross(xy-a,d-a)/det
        w=cross(b-a,xy-a)/det
        take=(v>=0)&(w>=0)&(v+w<=1)
        pixels.append(xy[take]@[1,size])
        triangles.append(tri[ix[take]])
        bary.append(np.column_stack((1-v-w,v,w))[take].astype('f'))
    ids=np.concatenate(triangles)
    b=np.concatenate(bary)
    def interp(a):
        return sum(a[ids[:,i]]*b[:,i,None] for i in range(3))
    p=interp(points(o)[idx])
    n=unit(interp(read(loops,'normal',3)))
    t=unit(interp(read(loops,'tangent',3)))
    bit=unit(np.cross(n,t))*read(loops,'bitangent_sign',1)[ids[:,0]]
    return np.concatenate(pixels),p,n,t,bit,idx[ids[:,0]]

def flow(p,ear_mask):
    x,y,z=p.T
    side=np.sign(x)
    # The coat fans down and back from the spine, then curls towards the
    # tuck. The lines wrap around the shoulder, reverse at the elbow, and
    # follow the changing angle of the hind leg.
    flank=np.exp(-((y+55)/140)**2)
    v=np.column_stack((.24*side,np.ones(len(p)),
        -.62+.64*ramp(z,440,565)+flank*ramp(z,405,308)*.86))
    v=tint(v,np.column_stack((-.41*side,.76+.56*np.sin((z-490)*.036),-np.ones(len(p)))),
           ramp(y,-140,-254))
    v=tint(v,np.column_stack((-.52*side,.09+0*x,-np.ones(len(p)))),ramp(y,-296,-382))
    front=np.column_stack((.12*side,.49*np.cos((z-389)/45)-.34*ramp(z,409,492),-np.ones(len(p))))
    v=tint(v,front,ramp(y,-84,-194)*ramp(z,520,311))
    hind=np.column_stack((.12*side,.18+.74*np.exp(-((z-267)/74)**2)+.37*np.sin((y-160)*.021),-np.ones(len(p))))
    v=tint(v,hind,ramp(y,51,139)*ramp(z,550,421))
    v=tint(v,(0,-.57,-1),ramp(z,140,33))
    face=np.column_stack((.82*side,.86+0*x,-.59+.84*ramp(z,710,753)))
    v=tint(v,face,ramp(y,-268,-365)*ramp(z,593,679))
    v[ear_mask]=[0,-.26,-1]
    v=tint(v,(0,.53,-1),ramp(y,251,318)*ramp(abs(x),78,41))
    v=tint(v,(0,1,-.84),ramp(y,340,406))
    return v

def engrave(p,n,ear_mask):
    """Lay down curved, individually tapered chisel strokes. A 3D grid
    finds the nearby texels for each segment, including across seams."""
    rng=np.random.default_rng(195)
    roots=rng.choice(len(p),8580,replace=False)
    center=p[roots]
    normal=n[roots]
    direction=flow(center,ear_mask[roots])
    direction+=rng.normal(0,.095,direction.shape)
    lateral=unit(np.cross(normal,direction))
    along=np.cross(lateral,normal)
    x,y,z=center.T
    small=np.maximum(ramp(z,590,735),ramp(z,250,60))
    half=rng.uniform(11,32,len(x))*(1-.47*small)
    bend=rng.uniform(-.16,.16,len(x))*half
    width=rng.uniform(.85,1.66,len(x))*(1-.21*small)
    strength=rng.uniform(.21,.72,len(x))*(1-.49*small)
    strength*=1-.32*ear_mask[roots]
    strength*=1-.95*ramp(y,-411,-476)*ramp(z,731,686)
    strength*=1-.54*ramp(z,359,298)*ramp(y,-235,-134)*ramp(y,146,83)
    def cell(q):
        return np.floor(q/5).astype('i')@[1,256,65536]
    key=cell(p)
    order=key.argsort()
    sorted_keys=key[order]
    near=np.array([i+256*j+65536*k for i in (-1,0,1) for j in (-1,0,1) for k in (-1,0,1)])
    ink=np.zeros(len(p),'f')
    chalk=np.zeros_like(ink)
    bump=np.zeros_like(p)
    for batch in np.array_split(np.arange(len(x)),64):
        samples=np.linspace(-1,1,14)
        row=center[batch,None]+(along[batch]*half[batch,None])[:,None]*samples[None,:,None]
        row+=(lateral[batch]*bend[batch,None])[:,None]*samples[None,:,None]**2
        bins=np.unique((cell(row)[:,:,None]+near+np.arange(len(batch))[:,None,None]*100000000))
        j=(bins+50000000)//100000000
        k=bins-j*100000000
        start=sorted_keys.searchsorted(k)
        count=sorted_keys.searchsorted(k,'right')-start
        r=np.repeat(batch[j],count)
        a=order[np.arange(len(r))+np.repeat(start-count.cumsum()+count,count)]
        diff=p[a]-center[r]
        def dot(u,v):
            return np.einsum('ij,ij->i',u,v)
        t=dot(diff,along[r])/half[r]
        h=dot(diff,lateral[r])-bend[r]*t*t
        ok=(abs(t)<1)&(abs(h)<3.5)&(dot(n[a],normal[r])>.68)&(abs(dot(diff,normal[r]))<7)
        a,r,h,t=a[ok],r[ok],h[ok],t[ok]
        fade=1-t*t
        q=h/(width[r]*(.54+.46*fade))
        power=strength[r]*fade**.73
        cut=power*np.exp(-1.48*q*q)
        edge=power*np.exp(-1.76*(q-1.18)**2)
        np.maximum.at(ink,a,cut)
        np.maximum.at(chalk,a,edge)
        np.add.at(bump,a,lateral[r]*(-1.15*q*cut+.33*(q-1.18)*edge)[:,None])
    return ink,chalk,bump

def carve(o,count):
    size=2048
    pix,p,n,t,b,idx=atlas(o,size)
    ear_mask=idx>=count
    print('Engraving',len(pix),'texels',flush=True)
    cut,edge,relief=engrave(p,n,ear_mask)
    normal=unit(np.column_stack(((t*relief).sum(1),(b*relief).sum(1),np.ones(len(p)))))
    visibility=c.occlusion(fur.clay,o,count)
    ao=np.ones(len(pix))
    ao[~ear_mask]=visibility[idx[~ear_mask]]
    color=np.empty_like(p)
    for k in np.array_split(np.arange(len(p)),12):
        base=paint(p[k])
        col=.70*base+.30*fur.pigment(p[k],base)
        color[k]=col
    x,y,z=p[ear_mask].T
    ear=tint((.493,.197,.047),(.685,.332,.097),ramp(z,621,764))
    color[ear_mask]=ear*(.61+.39*ramp(abs(x),78,112))[:,None]
    color*=ao[:,None]**.71*(1-cut[:,None]*np.array([.49,.59,.68]))
    color+=(1-color)*edge[:,None]*np.array([.51,.39,.27])
    # Mix in a warm glaze by retaining a little of the darker linear pigment.
    srgb=1.055*np.maximum(0,color)**(1/2.4)-.055
    color=.68*srgb+.32*color
    rough=.716-.114*edge+.07*cut
    c.coat_maps(o,size=size)
    # Extend the atlas beyond each island for bilinear sampling and mipmaps.
    src=np.full(size*size,-1,'i')
    src[pix]=np.arange(len(pix))
    for _ in range(6):
        for step in (1,size):
            src=np.where(src>=0,src,np.maximum(np.roll(src,step),np.roll(src,-step)))
    valid=src>=0
    for name,values in [('Normal',.5+.5*normal),('Base Color',color),('Roughness',rough[:,None])]:
        im=bpy.data.images[name]
        rgba=c.read_pixels(im).reshape(-1,4)
        rgba[valid,:3]=np.clip(values[src[valid]],0,1)
        im.pixels.foreach_set(rgba.ravel())
        im.save()

def make_coat():
    o=body()
    parts=[o,ear(1),ear(-1)]
    count=len(points(o))
    ne=len(points(parts[1]))
    lids=[]
    for s,side in sides:
        l,poses=c.eye(side,np.array(joints['eye'][0])*[s,1,1],20.7,coat,eye_mat,IRIS,slant=.395,gaze_out=.245,tilt=-1.4)
        parts.append(l)
        lids.append(poses)
    n=len(lids[0][0])
    if not draft:
        c.join(parts[:3],'Body')
        c.colors(o,np.ones_like(points(o)))
        carve(o,count)
        for obj in parts[3:]:
            uv=obj.data.uv_layers.new(name='Atlas').uv
            uv.foreach_set('vector',np.tile(np.array([.5,.984],'f'),len(uv)))
        parts=[o]+parts[3:]
    c.join(parts,'Labrador')
    p=points(o)
    col=paint(p)
    col[count:count+2*ne]=(.60,.255,.073)
    for start in [len(p)-2*n,len(p)-n]:
        col[start:start+4*64]=(.014,.006,.004)
        col[start+4*64:start+9*64]=tint((.027,.012,.005),(.603,.335,.132),np.repeat([.02,.16,.34,.63,.88],64))
    if draft:
        c.colors(o,col)
    else:
        col[:count+2*ne]=1
        o.data.color_attributes['Paint'].data.foreach_set('color',np.column_stack((col,np.ones(len(p)))).astype('f').ravel())
    x,y,z=p.T
    changes=[]
    for i in range(3):
        q=p.copy()
        face=ramp(y,-350,-410)*ramp(y,-497,-432)
        cheek=face*np.exp(-((z-674)/27)**2)
        if i:
            q[:,2]+=(14 if i==1 else -14)*face*np.exp(-((z-648)/25)**2)
            if i==1:
                q[:,0]+=np.sign(x)*cheek*3
                q[:,2]+=cheek*6
            else:
                q[:,2]+=face*ramp(abs(x),58,22)*np.exp(-((z-746)/22)**2)*14
        q[count:count+2*ne]=p[count:count+2*ne]
        q[-2*n:]=np.concatenate([l[i] for l in lids])
        changes.append(q)
    c.shapes(o,changes)
    skin(o,weights(o,p,count,ne))
    return o

def zones():
    ball,hull=c.zone_ball,c.zone_hull
    zone('head','head',[ball((0,-357,695),(111,106,101))])
    zone('ears','head',[ball((s*100,-343,698),(48,68,85),-12,10,7) for s,_ in sides])
    zone('chin','head',[ball((0,-431,619),(80,117,56),5)])
    zone('chest','chest',[hull('Chest',[
        (265,-243,106,58),(320,-247,142,105),(402,-260,160,148),
        (491,-268,157,155),(577,-286,126,133),(654,-315,110,110)])])
    zone('back','spine',[hull('Back',[
        (428,-54,132,192),(480,-55,136,195),(536,-53,105,197),(577,-58,49,176)])])
    zone('rump','pelvis',[hull('Rump',[
        (254,202,119,71),(326,186,145,99),(417,178,154,138),
        (476,172,151,139),(530,161,133,117),(577,157,64,80)])])
    zone('belly','spine',[hull('Belly',[
        (261,-117,59,83),(289,-107,94,121),(337,-79,124,175),
        (391,-56,144,182),(446,-53,144,168),(476,-55,117,139)])])
    zone('paws','root',[loft('Leg',[ellipse((s*x,y,z),(r,b),7) for z,y,r,b in path])
        for s,_ in sides for x,path in [
        (92,[(-10,-304,55,76),(40,-304,59,82),(88,-262,49,57),(198,-250,50,50),(308,-245,62,68)]),
        (76,[(-10,253,54,75),(40,253,59,82),(86,291,43,50),(179,284,47,52),(297,207,68,108)])]])
    zone('tail','tail_2',[c.sweep('Tail',tail_path,[(r,r) for r in [58,66,66,62,54,47,36]],steps=16)])

def check_bends(o):
    # Very short rest edges exaggerate strain ratios. Measure the absolute
    # increase as well, to catch even a single vertex on the wrong lip.
    base=points(o)
    edges=np.empty((len(o.data.edges),2),'i')
    o.data.edges.foreach_get('vertices',edges.ravel())
    a,b=edges.T
    def lengths(p):
        return np.linalg.norm(p[a]-p[b],axis=1)
    rest=lengths(base)
    for i in (4,5,11):
        pose(i,o,c.rig)
        c.rotate('jaw',25 if i==11 else 0,'X')
        for j in range(6):
            c.rotate('tail_'+str(j+1),(55 if not j else 16) if i==5 else 0,'X')
        bpy.context.view_layer.update()
        p=points(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        growth=lengths(p)-rest
        worst=np.argmax(growth)
        print('Pose',i,'max edge growth (mm)',growth[worst],base[edges[worst]],flush=True)
        assert np.allclose(p[base[:,2]<20],base[base[:,2]<20],atol=.01)
    pose(0,o,c.rig)
    c.rotate('jaw',0,'X')
    bpy.context.view_layer.update()

def export():
    # Other breeds may be in mid-export. Validate only this file.
    import subprocess
    raw=c.work.parent/'labrador.raw.glb'
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(raw),export_animations=False,export_morph_normal=True,
        export_try_sparse_sk=True,export_image_format='WEBP',export_image_quality=81,
        export_vertex_color='ACTIVE',export_yup=True)
    c.check(raw)
    subprocess.run(['node','scripts/dogs/compress.mjs','labrador'],cwd=c.ROOT,check=True)
    assert c.target.stat().st_size<=5000000
    subprocess.run(['node','--test','--test-name-pattern=^labrador:','tests/dogs.test.mjs'],cwd=c.ROOT,check=True)

def pose(i,coat,rig):
    # Offset the studio's two profile cameras to show all four feet and
    # the far side of the tail, as in the turnaround.
    c.rotate('root',{1:5,2:-68}.get(i,0),'Z')
    c.rotate('head',35 if i==4 else 0,'Z')
    c.rotate('pelvis',9 if i==4 else 0,'Z')
    c.rotate('spine',-9 if i==4 else 0,'Z')
    hips=rig.pose.bones['pelvis']
    hips.location=hips.bone.matrix_local.to_3x3().inverted()@V((.018 if i==4 else 0,0,0))
    for _,side in sides:
        c.rotate('ear_'+side+'_1',30 if i==4 else 0,'X')
        c.rotate('ear_'+side+'_2',12 if i==4 else 0,'X')

if __name__=='__main__':
    draft='--draft' in sys.argv
    quick=draft or '--review' in sys.argv
    c.start('labrador')
    coat=c.material('coat',(.75,.46,.21),.72)
    eye_mat=c.material('eye',(.04,.04,.04),.14)
    nose_mat=c.material('nose',(.034,.02,.013),.37)
    claw=c.material('claw',(.196,.124,.071),.56)
    mouth_mat=c.material('mouth',(.028,.007,.01),.4)
    c.armature(joints)
    dog=make_coat()
    c.nose((0,-524,692),58,nose_mat)
    mouth()
    c.paws((92,-288),(76,271),claw)
    zones()
    check_bends(dog)
    if not draft:
        export()
    if '--quick' not in sys.argv:
        c.contact(dog,(0,-.399,.689),(0,-.033,.388),.79,quick,
                  wag=(56,14,27),face_span=.324,pose=pose)
