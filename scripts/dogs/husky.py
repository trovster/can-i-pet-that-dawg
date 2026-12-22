"""Plain Siberian husky. Run from the project root:
blender -b --factory-startup --python-exit-code 1 -P scripts/dogs/husky.py --
Add --quick for just the validated GLB or --draft for low-sample previews.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import common as c
from common import (np, bpy, math, V, pi, sin, cos, material, ramp, split, oval,
                    loft, ellipse, points, skin, join, zone)

sides = [(1,'l'),(-1,'r')]
joints = dict(
    pelvis=[(0,173,463),(0,269,480)],
    body=[(0,173,463),(0,-76,462),(0,-218,521),(0,-314,663),(0,-428,680)],
    jaw=[(0,-354,641),(0,-412,630),(0,-479,628)],
    tail=[(0,269,502),(0,318,464),(0,353,411),(0,377,352),(0,399,293),(0,431,239),(0,480,198)],
    ear=[(49,-320,747),(62,-311,789),(70,-309,833)],
    eye=[(41,-398,707),(41,-438,707)],
    front=[(75,-239,433),(75,-186,303),(75,-204,83),(75,-254,15)],
    hind=[(73,176,459),(73,128,281),(73,267,137),(73,230,15)])


def lip(y):
    return 633+7*np.exp(-((y+401)/16)**2)+10*np.exp(-((y+500)/15)**2)


def body():
    clay = c.Clay((-171,-545,-24),(171,535,873),3)
    d = clay.dab
    # Rib cage, lumbar arch and croup
    d((0,-82,431),(119,202,137))
    d((0,65,455),(92,173,104),33,4)
    d((0,178,448),(108,125,113),28)
    d((0,-202,445),(109,125,146),27,16)
    d((0,-253,543),(114,118,179),30,25)
    d((0,-298,612),(103,105,129),18,19)
    d((0,-350,687),(86,83,93),18)
    d((0,-366,669),(78,60,61),10)
    d((0,-433,661),(44,68,37),13,5)
    d((0,-435,631),(42,60,28),8)
    d((0,-419,681),(32,57,21),8,14)
    for s,_ in sides:
        def dab(x,y,z,a,b,h,k=10,angle=0):
            d((s*x,y,z),(a,b,h),k,angle)
        dab(57,-358,668,36,56,46,8,26)
        dab(32,-394,729,34,31,18,5,-12)
        dab(48,-388,686,29,28,17,7,12)
        dab(52,-332,734,36,42,30,12)
        d((s*44,-421,707),(18,24,11),3,0,True)
        dab(22,-452,653,24,49,27,7)
        # Scapula, deltoid, triceps, radius and carpus
        dab(75,-187,475,59,76,112,15,-24)
        dab(83,-228,411,57,71,93,14,22)
        dab(78,-191,345,44,55,78,16,19)
        dab(76,-191,281,38,44,71,10,-6)
        dab(76,-198,198,29,30,109,13,-4)
        dab(76,-202,96,28,27,45,8,3)
        dab(76,-211,62,27,26,49,7,-14)
        dab(78,-181,85,19,15,22,4,7)
        # Gluteals, thigh, calf and metatarsus
        dab(73,181,435,63,101,122,21,-8)
        dab(75,161,363,56,89,115,14,-19)
        dab(75,148,302,44,54,64,18,10)
        dab(75,197,247,41,53,107,21,39)
        dab(75,235,202,32,37,88,10,33)
        dab(75,264,146,27,30,39,8)
        dab(75,258,94,23,24,70,8,-7)
        dab(75,249,51,25,28,37,7,-10)
        for y in [-227,239]:
            dab(75,y,33,37,40,31,6,-16)
            for i in (-1.5,-.5,.5,1.5):
                dab(75+i*18,y-39+abs(i)*9,19,11.8,27,22 if abs(i)<1 else 19,2.4,-9)
    for y,z,a,b,h,angle in [(313,459,43,44,86,35),(358,391,53,53,104,23),
                            (391,316,56,55,104,20),(428,253,43,46,86,35),(465,221,23,24,55,56)]:
        d((0,y,z),(a,b,h),17,angle)
    # Carve an actual cleft across the snout.
    x,y,z = np.ogrid[-171:171:3,-545:-363:3,582:687:3]
    f = clay.field[:,:len(y.ravel()),202:237]
    f[:] = np.maximum(f,np.minimum(-388-y-.004*x*x,3.2-np.abs(z-lip(y))))
    o = clay.surface('Body',coat,34700,5)
    p = points(o)
    p[:,2] = np.maximum(0,p[:,2]-2*ramp(p[:,2],16,1))
    # Round the cut edges, then bring both lips together over the teeth.
    x,y,z=p.T
    mouth=ramp(y,-399,-432)
    dz=z-lip(y)
    z-=np.tanh(dz/2.35)*mouth*ramp(abs(dz),22,4)*2.2
    y+=1.5*ramp(y,-470,-494)*ramp(abs(x),4,0)*ramp(z,671,648)*ramp(z,641,646)
    o.data.vertices.foreach_set('co',(p*.001).ravel())
    return o


def ears(s):
    rings=[]
    for t in np.linspace(0,.996,33):
        width=(37+10*sin(t*pi))*(1-t**1.65)**.64
        depth=33*(1-t**1.4)**.58
        ring=[]
        for a in np.arange(48)*pi/24:
            u,v=cos(a),sin(a)
            hollow=max(0,-v)**4*1.56*ramp(t,.21,.46)*ramp(t,.98,.79)
            ring.append((s*(46+21*t+width*u),-338+24*t+depth*(v+hollow)+width*.42*u,706+129*t))
        rings.append(ring)
    return loft('Pinna',rings,coat)


def eye(s,side):
    center=V((41*s,-398,707))
    out=V((.36*s,-.933,0))
    across=V((.933*s,.36,0))
    up=V((0,0,1))
    def pos(x,z,h):
        return center+x*across+z*up+h*out
    # Concentric topology keeps the pupil and limbal ring circular at any gaze.
    gaze=V((.188*s,-.981,.034)).normalized()
    u=gaze.cross(up).normalized()
    v=u.cross(gaze)
    angles=[.025,.118,.21,.249,.267,.288,.32,.36,.415,.45,.487,.516,.547,.565,.61,.68]
    angles.extend(np.linspace(.75,pi-.07,20))
    rings=[[center+20*(cos(t)*gaze+sin(t)*(cos(a)*u+sin(a)*v))
            for a in np.arange(48)*pi/24] for t in angles]
    ball=loft('Eye '+side,rings,eye_mat)
    r=np.repeat(angles,48)
    palette=[(.002,.003,.006)]*2+[(.07,.21,.32),(.22,.49,.68),(.46,.78,.92),(.13,.38,.58),(.006,.018,.028),(.018,.022,.024),(.03,.027,.022)]
    c.colors(ball,np.array([np.interp(r,[0,.249,.267,.32,.415,.487,.547,.61,1],v) for v in zip(*palette)]).T)
    skin(ball,'eye_'+side)
    # Concentric lid loops follow the globe, then turn into the brow and cheek.
    def lid(amount,worry):
        rings=[]
        for t in [-.18,-.09,0,.045,.12,.22,.34,.47,.6,.75,.9,1]:
            ring=[]
            for a in np.arange(64)*pi/32:
                u,v=cos(a),sin(a)
                f=max(t,0)
                x=(14+19*f)*u
                z=(1-f)*(3.3*u+(7.6 if v>0 else 6.3)*v*(1-amount*1.015)-.6*amount+amount*2*(1-u*u))+f*29*v
                z+=worry*max(0,-u)*6
                h=math.sqrt(max(0,21.8**2-x*x-z*z))
                h=max(h,17.2-12*f-3*u*u)-max(0,f-.63)*39+min(t,0)*24
                ring.append(pos(x,z,h))
            rings.append(ring)
        return np.array(rings)
    base=lid(0,0)
    # Wall behind the lids closes the shell inside the skull.
    def closed(loops):
        return np.concatenate([loops,loops[0:1]-np.array(out)*18],axis=0).reshape(-1,3)
    n=64
    faces=[(i*n+j,i*n+(j+1)%n,(i+1)%13*n+(j+1)%n,(i+1)%13*n+j) for i in range(13) for j in range(n)]
    o=c.mesh('Lids',closed(base),faces,coat)
    c.orient(o)
    return o,[closed(lid(a,w)) for a,w in [(1,0),(.51,0),(0,1)]]


def nose():
    clay=c.Clay((-34,-528,637),(34,-480,691),.85)
    d=clay.dab
    d((0,-499,666),(24,18,14))
    d((0,-503,659),(16,13,12),4)
    for s,_ in sides:
        d((s*15,-502,665),(10,11,10),3)
        d((s*13,-513,664),(6,8,5),2,15,True,s*25)
    skin(clay.surface('Nose',nose_mat,1750,3),'head')


def mouth():
    parts=[]
    for j in range(2):
        parent=['head','jaw'][j]
        parts.append(skin(oval('Lip',(0,-435,631+(-6 if j else 7)),(38,54,5),mouth_mat,40,10),parent))
        c.colors(parts[-1],np.tile((.028,.01,.012),(len(points(parts[-1])),1)))
        for s,_ in sides:
            for y in [-462,-435,-423,-411]:
                h=(12 if j else 17) if y==-462 else 8
                rings=[ellipse((s*(27-t),y+2*t,(628 if j else 637)+(2*j-1)*(t*h-3)),(4-3.6*t,5-4.5*t),10)
                       for t in (0,.45,.85,1)]
                tooth=loft('Tooth',rings,mouth_mat)
                c.colors(tooth,np.tile((.82,.73,.57),(40,1)))
                parts.append(skin(tooth,parent))
    # The dark wet edge of the lower lip fills the slot at rest.
    liprings=[]
    for y in np.linspace(-490,-393,32):
        width=38*math.sqrt(max(.01,1-((y+443)/53)**2))
        liprings.append([(width*cos(a),y,lip(y)-4.6+3.9*sin(a)) for a in np.arange(24)*pi/12])
    rim=loft('Rim',liprings,mouth_mat)
    c.colors(rim,np.tile((.014,.006,.006),(len(points(rim)),1)))
    parts.append(skin(rim,'jaw'))
    tongue=oval('Tongue',(0,-436,630),(23,52,7),mouth_mat,32,16)
    q=points(tongue)
    x,y,z=q.T
    groove=np.exp(-(x/2.4)**2)*ramp(z,631,636)
    z-=1.6*groove
    tongue.data.vertices.foreach_set('co',(q*.001).ravel())
    c.colors(tongue,np.array((.55,.14,.18))*(1-.19*groove[:,None]))
    skin(tongue,'tongue')
    join(parts,'Mouth')


def paws():
    parts=[]
    for s,side in sides:
        for y,leg in [(-227,'front'),(239,'hind')]:
            bone=f'{leg}_{side}_3'
            for i in [-1.5,-.5,.5,1.5]:
                x=s*(75+18*i)
                toe=y-39+9*abs(i)
                parts.append(skin(oval('Nail',(x,toe-24,11),(4.4,9,5.5),claw,10,7,29),bone))
                parts.append(skin(oval('Pad',(x,toe-4,3),(8,13,3),claw,10,6),bone))
            parts.append(skin(oval('Pad',(75*s,y,4),(23,20,4),claw,14,7),bone))
    join(parts,'Paws')


def weights(p):
    x,y,z=p.T
    # Reserve the tail before the hind legs. At hock height the gap
    # between them lies immediately behind the Achilles tendon.
    tail=ramp(y,252,325)*ramp(z,298,422)+ramp(y,296,318)*(1-ramp(z,298,422))
    w={'trunk':1-tail,'tail':tail}
    for s,side in sides:
        for leg,start,end in [('front',-65,-140),('hind',42,111)]:
            mask=ramp(y,start,end)*ramp(x*s,0,50)*ramp(z,530,310)
            mask=np.maximum(mask,ramp(z,303,245)*ramp(y,start,end)*(x*s>0))
            c.leg_weights(w,joints,z,leg,side,mask,57,32)
    c.tail_weights(w,joints,p)
    split(w,'trunk','neck',ramp(z-.45*(y+250),466,611))
    split(w,'neck','head',ramp(z-.56*(y+300),569,689))
    split(w,'head','jaw',ramp(y,-362,-390)*ramp(z-lip(y),1,-1))
    for s,side in sides:
        split(w,'head','ear_'+side+'_1',ramp(z,739,781)*ramp(s*x,8,32))
        split(w,'ear_'+side+'_1','ear_'+side+'_2',ramp(z,769,809))
    split(w,'trunk','pelvis',ramp(y,30,195))
    split(w,'trunk','chest',ramp(y,8,-177))
    w['spine']=w.pop('trunk')
    return w


def make_coat():
    o=body()
    parts=[o,ears(1),ears(-1)]
    lids=[]
    for s,side in sides:
        l,poses=eye(s,side)
        parts.append(l)
        lids.append(poses)
    body_count=len(o.data.vertices)
    ear_count=len(parts[1].data.vertices)
    join(parts,'Husky')
    p=points(o)
    x,y,z=p.T
    col=np.tile((.242,.242,.24),(len(p),1))
    edge=ramp(y,-389,-410)*ramp(np.abs(z-lip(y)),4.4,1.7)
    philtrum=ramp(y,-482,-494)*ramp(abs(x),3,0)*ramp(z,662,647)*ramp(z,641,646)
    palate=ramp(y,-486,-451)*ramp(abs(x),46,30)*ramp(y,-379,-390)*ramp(abs(z-lip(y)),10,3)
    col*=1-.93*np.maximum(np.maximum(edge,philtrum),palate)[:,None]
    # Ambient shade in the carved ear bowls, still a single grey coat.
    t,a=np.meshgrid(np.linspace(0,.996,33),np.arange(48)*pi/24,indexing='ij')
    shade=1-.42*ramp(t,.18,.48)*ramp(t,.99,.67)*np.maximum(0,-np.sin(a))**4
    col[body_count:body_count+2*ear_count]*=np.tile(shade.ravel(),2)[:,None]
    n=len(lids[0][0])
    for i in [len(x)-2*n,len(x)-n]:
        col[i:i+4*64]=(.024,.017,.016)
    c.colors(o,col)
    changes=[]
    for i in range(3):
        q=p.copy()
        face=ramp(y,-339,-390)*ramp(y,-473,-406)
        cheek=face*np.exp(-((z-661)/26)**2)
        if i:
            q[:,2]+=(1 if i==1 else -1)*face*7*np.exp(-((z-637)/21)**2)
            if i==1:
                q[:,0]+=np.sign(x)*cheek*3
                q[:,2]+=cheek*4
            else:
                q[:,2]+=face*ramp(abs(x),48,20)*np.exp(-((z-729)/21)**2)*8
        q[-2*n:]=np.concatenate([l[i] for l in lids])
        changes.append(q)
    # UV seams are per corner, leaving the vertex order for the morphs intact.
    c.unwrap(o)
    c.coat_maps(o)
    c.shapes(o,changes)
    skin(o,weights(p))


def zones():
    def ball(center,radii,a=0,n=14,m=10):
        return oval('Hull',center,radii,None,n,m,a)
    zone('head','head',[ball((0,-347,685),(111,102,109))])
    zone('ears','head',[ball((s*57,-316,782),(54,48,73),0,10,7) for s,_ in sides])
    zone('chin','head',[ball((0,-398,613),(77,104,58),13)])
    def hull(name,rows):
        return loft(name,[ellipse((0,y,z),(width,depth),14) for z,y,width,depth in rows])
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


if __name__=='__main__':
    c.start('husky')
    coat=material('coat',(.38,.365,.35))
    eye_mat=material('eye',(.04,.04,.04),.11)
    nose_mat=material('nose',(.028,.021,.018),.32)
    claw=material('claw',(.091,.073,.059),.51)
    mouth_mat=material('mouth',(.028,.007,.01),.4)
    c.armature(joints)
    make_coat()
    nose()
    mouth()
    paws()
    zones()
    c.export()
    if '--quick' not in sys.argv:
        c.contact(bpy.data.objects['Husky'],(0,-.38,.687),(0,0,.42),.86,'--draft' in sys.argv,
                  wag=(70,24,26))
