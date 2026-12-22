"""Carved Siberian husky. Run from the project root:
blender -b -t 4 --factory-startup --python-exit-code 1 -P scripts/dogs/husky.py --
Add --quick for just the validated GLB or --draft for low-sample previews.
Use --preview for both flanks and the in-game squint with a full bake.
"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import common as c
from common import (np, bpy, math, V, pi, sin, cos, material, ramp, split, oval,
                    loft, ellipse, points, skin, join, zone)

sides = [(1,'l'),(-1,'r')]
joints = dict(
    pelvis=[(0,173,463),(0,269,480)],
    body=[(0,173,463),(0,-76,462),(0,-218,521),(0,-314,663),(0,-428,680)],
    jaw=[(0,-354,641),(0,-480,630),(0,-491,628)],
    tail=[(0,269,502),(0,318,464),(0,353,411),(0,377,352),(0,399,293),(0,431,239),(0,480,198)],
    ear=[(49,-320,747),(62,-311,789),(70,-309,833)],
    eye=[(41,-396,707),(41,-438,707)],
    front=[(75,-239,433),(75,-186,303),(75,-204,83),(75,-254,15)],
    hind=[(73,176,459),(73,128,281),(73,267,137),(73,230,15)])


def lip(y):
    return 635+4*ramp(y,-492,-452)+10*np.exp(-((y+410)/28)**2)


def groom(f):
    """Rows run around cross sections. Flow changes from a falling ruff
    to swept-back flank and follows the curve of each leg and the tail."""
    # Keep contiguous tiers together when the two sides have different
    # amounts of curl. Assign only strokes that actually hit the surface.
    f.tiers={}
    def tier(start,ivory):
        f.tiers.update(dict.fromkeys(range(start,len(f.locks)),ivory))
    # Swept bib. The central leaf is lower than either wing of each tier.
    for j,(y,z,L,W) in enumerate([(-304,580,93,57),(-275,524,114,72),
                                   (-244,463,108,69),(-228,403,91,61),(-209,350,76,59)]):
        f.ray((0,y,z),(0,-1,0),(0,.19,-1),L,W*1.18,14,16,3,.035,reach=162)
        for side,_ in sides:
            for k in range(1,4 if j<3 else 3):
                a=(.378*k+.038*j)
                x,r=side*sin(a),-cos(a)
                f.ray((0,y,z+9*k+2*k*k),(x,r,0),(-side*(.42+.22*k),-.21,-1),
                      L+(k%2)*8,W*.93,13,12+(k==2)*4,side*(-14 if j%2 else -10),.065,reach=171)
    tier(0,True)
    for j,(y,z,count,L,W) in enumerate([(-335,700,13,84,58),(-307,649,12,100,71),
                              (-270,594,12,113,76),(-237,542,11,110,81)]):
        start=len(f.locks)
        for k in range(count):
            a=(k+(j%2)*.46)*2*pi/count
            x,r=sin(a),-cos(a)
            if r<-.38 or r>.53 and j==3:
                continue
            f.ray((0,y,z+14*r),(x,r,0),(x*.16,.9+.20*j,-1),L,W,12,7,x*19)
        tier(start,j==2)
    # Broad swept sections over the ribs. Legs interrupt the lower rows.
    start=len(f.locks)
    for j,y in enumerate([-124,-65,-11,49,105,166,207]):
        for k in range(13):
            a=(k+.57*(j%2))*2*pi/13
            x,z=sin(a),cos(a)
            if z<-.47 or (abs(x)>.6 and (y<-100 or y>92)):
                continue
            f.ray((0,y+13*sin(1.6*k+3*j),435),(x,0,z),(x*.27,1,-.42+.27*z+.22*cos(k)),
                  130 if z>-.4 else 85,73+9*z,7+z,0 if z>.68 else 3,-x*22,.12,reach=167)
    tier(start,False)
    for side,_ in sides:
        for i in range(3):
            f.ray((0,-357,694-20*i),(side,-.34,0),(side,1.25,-.92-i*.1),
                  90+3*i,48+3*i,7,5,side*11,reach=140)
        # Temple, orbital ridge, crown and short engraved muzzle strokes.
        for i in range(3):
            f.ray((0,-350,726+i*6),(side*.86,-.75,.1),(side,.76,-.25),
                  50,2.0,0,1.2,side*9,reach=130)
        for i in range(4):
            f.ray((side*(15+i*10),-369,743+i*3),(0,-1,.18),
                  (side*.83,.23,.54),52,1.8,0,1.4,side*6,reach=104)
        for i in range(3):
            f.ray((side*(13+15*i),-349,705),(0,-.62,.86),(side*.48,.8,.6),
                  61,2.1,0,1.2,side*8,reach=118)
        for i in range(3):
            f.ray((0,-452+i*8,658+i*4),(side,0,0),(0,1,-.23),32,2.0,0,1.45,side*3,reach=64)
        for i in range(6):
            z=255-i*28
            f.ray((side*75,-201,z-13),(side*.26,-1,0),(side*.54,0,-1),53,2.05,0,1.38,side*8,reach=64)
            f.ray((side*75,-198,z),(side,-.37,0),(0,-.48,-1),58,2.4,0,1.7,side*6,reach=62)
            f.ray((side*75,253,min(z,163)-i*11),(side,-.25,0),(0,-.32,-1),54,2.2,0,1.45,side*6,reach=57)
            f.ray((side*75,-197,z),(side,.53,0),(0,.55,-1),67,22,4,2,side*7,reach=64)
        for i in range(3):
            f.ray((side*74,219,243-i*21),(side,.21,0),(0,.88,-1),77,38,6,3,side*7,reach=74)
        # Preserve the arcs of the deltoid and quadriceps.
        for leg,rows in enumerate([
            [(-186,498,5),(-199,435,5),(-204,373,5),(-190,311,4)],
            [(181,492,6),(182,435,6),(164,377,6),(151,321,5),(169,279,4)]]):
            for j,(y,z,count) in enumerate(rows):
                start=len(f.locks)
                for k in range(count):
                    a=(k+.25+.41*(j%2))*pi/count
                    dx,dy=side*sin(a),cos(a)
                    if (not leg and dy<-.48 and j<2) or (leg and dy<-.51 and j>1):
                        continue
                    flow=(dx*.13,.52*dy+(.68-j*.28 if leg else -.38+j*.19),-1)
                    f.ray((side*76,y,z+15*dy+7*sin(4*k+j)),(dx,dy,0),flow,
                          115-j*9,68-j*4,9-j*1.2,7-j*1.3,side*(13 if leg else -14),.16,reach=108)
                tier(start,j>=3)
        for j in range(3):
            f.ray((side*76,174,435-j*56),(side*.68,.86,0),(0,.31,-1),109,67,11,13,side*13,reach=146)
        for i in range(4):
            f.ray((side*75,-195,268-37*i),(side*.4,1,0),(0,.25,-1),68,27,7,8,reach=73)
    # The outside of the ribcage carries a final swept tier into the tuck.
    # Keep all roots and tips away from the underside and inner thighs.
    start=len(f.locks)
    for s,_ in sides:
        for y in (-96,-54,-12,28,64):
            f.ray((0,y,430),(s,0,-.79),(-s*.26,1,-.72),86,54,7,4,s*7,.08,reach=155)
    tier(start,True)
    path=np.array(joints['tail'],float)
    for j in range(1,6):
        v=V(path[j]-path[j-1]).normalized()
        for k in range(7):
            a=(k+.47*(j%2))*pi*2/7
            normal=V((cos(a),-v.z*sin(a),v.y*sin(a)))
            f.ray((path[j-1]+path[j])*.5,normal,v,119,63-j*3,10,10 if j<5 else 1,11,reach=84)
    for s,_ in sides:
        start=len(f.locks)
        for y in (-88,-51,-14,22):
            f.ray((0,y,429),(s,0,-1.32),(-s*.56,1,-.67),76,47,7,4,s*9,.08,reach=161)
        # Tuck the cape into the shoulder over the edge of the breast.
        f.ray((s*74,-232,438),(s*.66,-.76,0),(-s*.55,-.65,-1),
              114,67,9,7,-s*10,.06,reach=109)
        tier(start,True)

def body():
    global fur,high
    pitch=3 if draft else 2
    clay = c.Clay((-186,-546,-24),(186,570,876),pitch)
    d = clay.dab
    # Rib cage, lumbar arch and croup
    d((0,-82,431),(113,202,139))
    d((0,65,455),(92,173,104),33,4)
    d((0,178,448),(108,125,113),28)
    d((0,-202,445),(109,125,146),27,16)
    d((0,-253,543),(106,112,174),30,25)
    d((0,-298,612),(99,99,129),18,19)
    d((0,-350,687),(94,85,94),18)
    d((0,-366,669),(78,60,61),10)
    d((0,-433,661),(43,68,38),13,5)
    d((0,-435,631),(42,60,28),8)
    d((0,-419,681),(32,57,21),8,14)
    for s,_ in sides:
        def dab(x,y,z,a,b,h,k=10,angle=0):
            d((s*x,y,z),(a,b,h),k,angle)
        dab(54,-359,667,45,56,51,10,26)
        dab(30,-394,732,32,29,18,10,-3)
        dab(48,-388,686,29,28,17,7,12)
        dab(52,-332,734,36,42,30,12)
        d((s*44,-421,707),(21,26,13),3,0,True)
        dab(22,-453,655,28,48,30,8)
        dab(34,-414,652,24,39,25,7,-15)
        # Scapula, deltoid, triceps, radius and carpus
        dab(75,-187,475,54,73,112,11,-24)
        dab(80,-224,411,53,66,93,10,22)
        dab(78,-191,345,44,55,78,16,19)
        dab(76,-191,281,38,44,71,10,-6)
        dab(76,-198,198,29,30,109,13,-4)
        dab(76,-202,96,28,27,45,8,3)
        dab(76,-211,62,27,26,49,7,-14)
        dab(78,-181,85,19,15,22,4,7)
        # Gluteals, thigh, calf and metatarsus
        dab(73,181,435,63,101,122,21,-8)
        dab(75,161,363,54,84,115,14,-19)
        dab(75,148,302,44,54,64,18,10)
        dab(75,197,247,39,48,107,21,39)
        dab(75,235,202,32,37,88,10,33)
        dab(75,264,146,27,30,39,8)
        dab(75,258,94,23,24,70,8,-7)
        dab(75,249,51,25,28,37,7,-10)
        for y in [-227,239]:
            dab(75,y,33,37,40,31,6,-16)
            for i in (-1.5,-.5,.5,1.5):
                dab(75+i*18,y-39+abs(i)*9,20,12.4,29,26 if abs(i)<1 else 23,2.0,-9)
    for y,z,a,b,h,angle in [(313,459,43,44,86,35),(358,391,53,53,104,23),
                            (391,316,56,55,104,20),(428,253,43,46,86,35),(481,211,20,20,67,58)]:
        d((0,y,z),(a,b,h),17,angle)
    # Carve an actual cleft across the snout.
    x,y,z = np.ogrid[-186:186:pitch,-546:-366:pitch,582:690:pitch]
    f = clay.field[:,:180//pitch,606//pitch:714//pitch]
    end=-393-y-.005*x*x
    gap=3.2*ramp(end,-3,15)
    f[:] = np.maximum(f,np.minimum(end,gap-np.abs(z-lip(y))))
    o,fur=c.groomed(clay,coat,groom)
    p = points(o)
    p[:,2] = np.maximum(0,p[:,2]-2*ramp(p[:,2],16,1))
    # Round the cut edges, then bring both lips together over the teeth.
    x,y,z=p.T
    mouth=ramp(-393-y-.005*x*x,1,15)
    dz=z-lip(y)
    z-=np.tanh(dz/2.35)*mouth*ramp(abs(dz),22,4)*2.25
    y+=1.5*ramp(y,-470,-494)*ramp(abs(x),4,0)*ramp(z,671,648)*ramp(z,641,646)
    o.data.vertices.foreach_set('co',(p*.001).ravel())
    high=c.reduce_body(o,bake)
    print('Body ready',flush=True)
    return o


def ears(s):
    rings=[]
    for t in np.linspace(0,.996,33):
        width=(37+10*sin(t*pi))*(1-t**1.65)**.64
        depth=33*(1-t**1.4)**.58
        ring=[]
        for a in np.arange(48)*pi/24:
            u,v=cos(a),sin(a)
            hollow=max(0,-v)**4*1.75*ramp(t,.2,.47)*ramp(t,.98,.79)
            tufts=sum(math.exp(-((u+.25-.96*(t-h))/.21)**2-((t-h)/.066)**2) for h in [.49,.61,.73])
            hollow-=1.08*tufts*max(0,-v)
            hollow+=.16*sin(15*u-9*t)*ramp(t,.25,.55)*max(0,-v)**2
            ring.append((s*(46+21*t+width*u),-338+24*t+depth*(v+hollow)+width*.42*u,706+129*t))
        rings.append(ring)
    return loft('Pinna',rings,coat)


IRIS=[(.003,.003,.004)]*2+[(.055,.106,.142),(.19,.328,.415),(.45,.625,.70),
        (.20,.312,.375),(.018,.025,.029),(.17,.14,.117),(.34,.294,.253)]


def mouth():
    parts=[]
    for j in range(2):
        parent=['head','jaw'][j]
        parts.append(skin(oval('Lip',(0,-435,631+(-6 if j else 7)),(38,54,5),mouth_mat,40,10),parent))
        c.colors(parts[-1],np.tile((.028,.01,.012),(len(points(parts[-1])),1)))
        for s,_ in sides:
            for y in [-462,-435,-423,-411]:
                h=(8 if j else 13) if y==-462 else 8
                parts.append(c.tooth((s*20,y,625 if j else 640),h*(2*j-1),(4,5),mouth_mat,parent,(-s,2)))
    # The dark wet edge of the lower lip fills the slot at rest.
    liprings=[]
    for y in np.linspace(-490,-393,32):
        width=34*math.sqrt(max(.01,1-((y+443)/53)**2))
        liprings.append([(width*cos(a),y,lip(y)-5.4+3.6*sin(a)) for a in np.arange(24)*pi/12])
    rim=loft('Rim',liprings,mouth_mat)
    c.colors(rim,np.tile((.014,.006,.006),(len(points(rim)),1)))
    parts.append(skin(rim,'jaw'))
    c.tongue((0,-440,631),(24,48,7.6),mouth_mat,droop=.045)
    join(parts,'Mouth')


def weights(p):
    x,y,z=p.T
    # Reserve the tail before the hind legs. At hock height the gap
    # between them lies immediately behind the Achilles tendon.
    tail=(ramp(y,252,323)*ramp(z,298,422)+ramp(y,300,320)*(1-ramp(z,298,422)))*ramp(abs(x),86,47)
    tail=np.maximum(tail,ramp(y,328,351))
    w={'trunk':1-tail,'tail':tail}
    for s,side in sides:
        for leg,start,end in [('front',-65,-140),('hind',42,111)]:
            mask=ramp(y,start,end)*ramp(x*s,0,50)*ramp(z,530,310)
            mask=np.maximum(mask,ramp(z,303,245)*ramp(y,start,end)*(x*s>0))
            c.leg_weights(w,joints,z,leg,side,mask,57,32)
    c.tail_weights(w,joints,p)
    split(w,'trunk','neck',ramp(z-.45*(y+250),466,611))
    split(w,'neck','head',ramp(z-.56*(y+300),569,689))
    split(w,'head','jaw',ramp(y,-376,-398)*ramp(z-lip(y),1,-1)*ramp(abs(x),67,46))
    for s,side in sides:
        split(w,'head','ear_'+side+'_1',ramp(z,739,781)*ramp(s*x,8,32))
        split(w,'ear_'+side+'_1','ear_'+side+'_2',ramp(z,769,809))
    split(w,'trunk','pelvis',ramp(y,30,195))
    split(w,'trunk','chest',ramp(y,8,-177))
    w['spine']=w.pop('trunk')
    return w


IVORY=(.835,.749,.619)
CHARCOAL=(.0248,.0227,.0218)


def markings(p):
    """A continuous undercoat beneath the two-colour mantle."""
    x,y,z=p.T
    x=abs(x)
    line=np.interp(y,[-430,-345,-279,-222,-165,-85,10,105,185,256,315],
                       [660,597,407,350,343,389,392,388,343,314,303])
    bib=ramp(y,-229,-275)*ramp(x,134,94)*ramp(z,605,545)
    white=np.maximum(ramp(line-z,-10,9),bib)
    # Keep the muzzle and brows distinct from the darker triangular cap.
    mask=702-.0015*x*x+5*ramp(y,-340,-406)
    brow=np.hypot((x-38)/33,(z-717)/31)
    spectacle=ramp(brow,1.015,.925)*ramp(y,-356,-393)
    head=ramp(y,-305,-352)*np.maximum(ramp(z-mask,3,-4),spectacle)
    white=c.tint(white[:,None],head[:,None],ramp(z,599,640)*ramp(y,-270,-308)).ravel()
    stripe=ramp(x,2+13*ramp(z,688,748),-1+10*ramp(z,688,748))*ramp(z,686,697)
    white*=1-stripe*ramp(y,-374,-409)
    white=np.where(y>307,ramp(.60*y-z,-47,-34),white)
    return white


def lock_paint(center,direction,length):
    # Classify the shoulder of the leaf, before its tip crosses a boundary.
    p=center-direction*length[:,None]*.09
    x,y,z=p.T
    w=markings(p)>.49
    w=np.where((y>314)&(z<350),.60*y-z>-125,w)
    w=np.where((abs(x)>55)&(z>635)&(z<697)&(y<-368),True,w)
    for i,ivory in fur.tiers.items():
        w[i]=ivory
    return c.tint(CHARCOAL,IVORY,w.astype(float))


def paint(p):
    x,y,z=p.T
    x=abs(x)
    base=c.tint(CHARCOAL,IVORY,markings(p))
    # Extend the neighbouring lock colour into narrow seams in the
    # exposed undercoat. Leave all carved surfaces and tips untouched.
    idx=np.flatnonzero((z>275)&(z<615)&(y>-319)&(y<270)&(x>45))
    cell=np.rint((p[idx]-fur.clay.low)/fur.clay.pitch).astype(int)
    bare=fur.owner[tuple(cell.T)]==0
    idx,cell=idx[bare],cell[bare]
    palette=np.zeros((len(fur.locks)+1,3))
    for i,ivory in fur.tiers.items():
        palette[i+1]=IVORY if ivory else CHARCOAL
    total=np.zeros((len(idx),3))
    count=np.zeros(len(idx))
    for offset in np.vstack((np.eye(3,dtype=int),-np.eye(3,dtype=int)))*2:
        rgb=palette[fur.owner[tuple((cell+offset).T)]]
        total+=rgb
        count+=rgb[:,0]>0
    covered=count>=2
    base[idx[covered]]=total[covered]/count[covered,None]
    pigment=fur.pigment(p,base,lock_paint)
    # Blend the roots of the cheek fans into the spectacles.
    ivory=ramp(z,705,690)*ramp(z,607,638)*ramp(y,-330,-362)
    pigment=c.tint(pigment,np.array(IVORY)*fur.light(p),ivory)
    brush=.035*np.sin(.39*x+.13*z+.12*y+2*np.sin(.045*z))+.024*np.sin(.52*y+.57*x+.27*z)
    # Short incised grain across the fleece-free planes of the mask and legs.
    bare=np.maximum(ramp(z,85,125)*ramp(z,283,177),
                    ramp(y,-326,-391)*ramp(z,636,671))
    stroke=.78*x+.61*y+.49*z+.9*np.sin(.095*x+.074*z)
    brush+=bare*(.042*np.cos(stroke)-.17*np.maximum(0,np.sin(stroke))**9)
    pigment*=1+brush[:,None]
    ink=np.hypot((x-45)/21,(z-707-.09*(x-45))/12)
    return c.tint(pigment,(.013,.009,.007),ramp(ink,1.23,.86)*ramp(y,-380,-407))


def finish_muzzle(p):
    # A little rise across the whisker pads is visible even head-on.
    x,y,z=p.T
    z+=2.6*ramp(abs(x),5,40)*ramp(y,-416,-468)*ramp(abs(z-lip(y)),23,5)
    y+=12*ramp(y,-421,-513)*ramp(z,546,609)


def shorten(o):
    p=points(o)
    finish_muzzle(p)
    o.data.vertices.foreach_set('co',(p*.001).ravel())


def coat_color(p,body_count,ear_count,n):
    x,y,z=p.T
    col=paint(p)
    edge=ramp(-393-y-.005*x*x,2,14)*ramp(np.abs(z-lip(y)),2.7,1.1)
    philtrum=ramp(y,-482,-494)*ramp(abs(x),3,0)*ramp(z,662,647)*ramp(z,641,646)
    palate=ramp(y,-475,-455)*ramp(abs(x),38,27)*ramp(y,-379,-390)*ramp(abs(z-lip(y)),10,3)
    col*=1-.93*np.maximum(np.maximum(edge,philtrum),palate)[:,None]
    # Ambient shade in the carved ear bowls.
    t,a=np.meshgrid(np.linspace(0,.996,33),np.arange(48)*pi/24,indexing='ij')
    shade=1-.69*ramp(t,.18,.48)*ramp(t,.99,.67)*np.maximum(0,-np.sin(a))**4
    # ear lining
    bowl=ramp(t,.23,.51)*ramp(t,1,.76)*ramp(-np.sin(a),.48,.87)
    ear=c.tint((.026,.02,.018),(.80,.627,.485),bowl.ravel())*shade.ravel()[:,None]
    if ear_count:
        col[body_count:body_count+2*ear_count]=np.tile(ear,(2,1))

    for i in ([len(x)-2*n,len(x)-n] if n else []):
        col[i:i+4*64]=(.013,.01,.012)
        col[i+4*64:i+9*64]=c.tint((.06,.041,.033),(.81,.74,.63),np.repeat([.08,.45,.85,1,1],64))
    return col


def contented_lids(s,blink):
    """Reopen the blink around a high arch. Move both rims on the globe,
    rolling the cheek up into the eye and easing the outer canthus down."""
    center=np.asarray(joints['eye'][0])*[s,1,1]
    out=np.array([.36*s,-math.sqrt(1-.36**2),0])
    across=np.array([-s*out[1],.36,0])
    q=blink.copy().reshape(13,64,3)
    angle=np.arange(64)*pi/32
    u,v=np.cos(angle),np.sin(angle)
    arch=1-u*u
    seam=7.6*arch-1.4-.25*u
    opening=1.85*v*(1-.35*u*u)
    for ring in q:
        rel=ring-center
        x=rel@across
        # The shared lids have concentric loops from 16 to 33 mm across.
        f=np.clip((abs(x[0])-16)/17,0,1)
        z=rel[:,2]
        target=(seam+opening)*(1-f)+f*29*v+2.8*f*(1-f)
        def depth(h):
            return np.sqrt(np.maximum(0,24.9**2-x*x-h*h))
        ring+=(ramp(f,.63,.18)*(depth(target)-depth(z)))[:,None]*out
        ring[:,2]=center[2]+target
    return q.reshape(-1,3)


def make_coat():
    o=body()
    parts=[o,ears(1),ears(-1)]
    lids=[]
    for s,side in sides:
        l,poses=c.eye(side,np.array(joints['eye'][0])*[s,1,1],23,coat,eye_mat,IRIS)
        poses[1]=contented_lids(s,poses[0])
        parts.append(l)
        lids.append(poses)
    ear_count=len(parts[1].data.vertices)
    n=len(lids[0][0])
    def paint_parts(p,count):
        return coat_color(p,count,ear_count,n) if len(p)>count else coat_color(p,count,0,0)
    c.assemble_coat('Husky',parts,high,fur,paint_parts,1024 if draft else 2048)
    p=points(o)
    x,y,z=p.T
    changes=[]
    for i in range(3):
        q=p.copy()
        face=ramp(y,-339,-390)*ramp(y,-473,-406)
        cheek=face*np.exp(-((z-675)/29)**2)
        if i:
            q[:,2]+=(1 if i==1 else -1)*face*(14 if i==1 else 19)*np.exp(-((z-645)/25)**2)
            if i==1:
                q[:,0]+=np.sign(x)*cheek*3
                q[:,2]+=cheek*8+face*np.exp(-((z-730)/20)**2)*3.6
            else:
                q[:,2]+=face*ramp(abs(x),57,21)*np.exp(-((z-732)/24)**2)*16
        q[-2*n:]=np.concatenate([l[i] for l in lids])
        changes.append(q)
    for q in changes:
        finish_muzzle(q)
    shorten(o)
    c.shapes(o,changes)
    skin(o,weights(p))


def zones():
    ball,hull=c.zone_ball,c.zone_hull
    zone('head','head',[ball((0,-347,685),(111,102,109))])
    zone('ears','head',[ball((s*57,-316,782),(54,48,73),0,10,7) for s,_ in sides])
    zone('chin','head',[ball((0,-398,613),(77,104,58),13)])
    zone('chest','chest',[hull('Chest',[
        (267,-198,114,61),(320,-193,132,97),(400,-205,161,129),
        (490,-230,155,154),(565,-252,137,142),(638,-284,127,133),(690,-300,102,94)])])
    zone('back','spine',[ball((0,-33,486),(147,218,108))])
    zone('rump','pelvis',[hull('Rump',[
        (252,166,115,69),(317,166,142,114),(410,174,155,143),
        (481,180,154,142),(536,181,137,110),(578,185,71,60)])])
    zone('belly','spine',[ball((0,-33,392),(141,183,121),11)])
    zone('paws','root',[loft('Leg',[ellipse((s*75,y,z),(r,b),7) for z,y,r,b in path]) for s,_ in sides for path in [
        [(-10,-240,56,81),(41,-240,61,85),(86,-207,49,46),(183,-198,49,50),(302,-193,62,68)],
        [(-10,222,56,83),(41,222,61,83),(91,260,42,47),(144,265,45,50),(280,171,71,106)]]])
    zone('tail','tail_2',[loft('Tail',[ellipse((0,y,z),(r,b),12) for z,y,r,b in [
        (169,487,23,39),(213,454,59,79),(287,403,74,86),(358,377,76,84),
        (432,343,71,82),(485,297,62,79),(535,270,46,67)]])])


def export_husky():
    """Only run this breed's tests while other models are being built."""
    import subprocess
    raw=c.work.parent/'husky.raw.glb'
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(
        filepath=str(raw),export_animations=False,export_morph_normal=True,
        export_try_sparse_sk=True,export_image_format='WEBP',export_image_quality=81,
        export_vertex_color='ACTIVE',export_yup=True)
    c.check(raw)
    subprocess.run(['node','scripts/dogs/compress.mjs','husky'],cwd=c.ROOT,check=True)
    assert c.target.stat().st_size<=5_000_000
    subprocess.run(['node','--test','--test-name-pattern=^husky:','tests/dogs.test.mjs'],
                   cwd=c.ROOT,check=True)


def inspect_flanks(index,coat,rig):
    # Replace two preview angles with the opposite side and the game squint.
    c.rotate('root',112 if index==3 else 0,'Z')
    if index==10:
        coat.data.shape_keys.key_blocks['worry'].value=0
        coat.data.shape_keys.key_blocks['soft'].value=.8


if __name__=='__main__':
    draft='--draft' in sys.argv
    bake=not draft or '--bake' in sys.argv
    c.start('husky')
    coat=material('coat',(.38,.365,.35))
    eye_mat=material('eye',(.04,.04,.04),.11)
    nose_mat=material('nose',(.028,.021,.018),.32)
    claw=material('claw',(.091,.073,.059),.51)
    mouth_mat=material('mouth',(.028,.007,.01),.4)
    c.armature(joints)
    make_coat()
    c.nose((0,-499,669),51,nose_mat)
    mouth()
    c.paws((75,-227),(75,239),claw)
    for obj in list(bpy.context.scene.objects):
        if obj.type=='MESH' and obj.name not in ('Husky','Paws'):
            shorten(obj)
    zones()
    preview='--preview' in sys.argv
    if not draft and not preview:
        export_husky()
    if '--quick' not in sys.argv:
        c.contact(bpy.data.objects['Husky'],(0,-.38,.687),(0,0,.42),.86,draft or preview or '--review' in sys.argv,
                  wag=(70,24,26),tongue_out=.034,pose=inspect_flanks if preview else None)
