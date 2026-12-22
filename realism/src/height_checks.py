"""Independent checks of modelled heights against photographs. Usage: height_checks.py [circus] [quadrant] [selfridges]
Each photograph gives a camera, then a scale from something of known size: people standing at the wall, or the lens
height above the pavement. Expect about 5 to 8 % uncertainty. Mapped heights are not used as input."""
import math, sys
import numpy as np
from scipy.optimize import least_squares

def circus():
    """Photo 1413465713. The outline alone cannot separate height from distance, so people on the far pavement set the scale."""
    F, eye, cy = 1000., 1.6, 384; head, feet = 555, 582                 # two men at x = 340 to 348 px, crown and shoes
    pit = math.atan((head + 1.5 - cy) / F); tan = lambda y: (F * math.sin(pit) + (cy - y) * math.cos(pit)) / (F * math.cos(pit) - (cy - y) * math.sin(pit))
    for f in (feet - 2, feet, feet + 2): D = eye / -tan(f) + 2.5; print(f'feet at {f} px: corner {D:.0f} m away, string over shops {eye + D * tan(489):.2f} (model 5.72), capital top {eye + D * tan(323):.2f} (model 16.65)')

def selfridges():
    """Photo 8063941003. Equal bays fix the perspective; levels are ratios to the bay."""
    W,H=768,1024
    O=[(0,'b',284,500),(1,'b',404,598),(2,'b',460,642),(3,'b',492,672),(1,'a',417,128),(2,'a',463.5,275),(3,'a',493,369),(0,'p',300,634),(1,'p',413.5,682),(2,'p',467,705)]
    P=6.77; Efix=1.6
    def f(q,o):
        x,d,yaw,pit,rol,F,hb,ha,hp,dp=q; F*=1000; h=dict(b=hb,a=ha,p=hp); X=np.array([[k*P+(dp if c=='p' else 0),0,h[c]] for k,c,_,_ in o]); U=np.array([[a,b] for _,_,a,b in o])
        fw=np.array([math.cos(pit)*math.cos(yaw),math.cos(pit)*math.sin(yaw),math.sin(pit)]); r=np.array([math.sin(yaw),-math.cos(yaw),0]); u=np.cross(r,fw); r,u=r*math.cos(rol)+u*math.sin(rol),u*math.cos(rol)-r*math.sin(rol)
        D=X-[x,-d,Efix]; w=np.maximum(D@fw,.3); return np.c_[W/2+F*(D@r)/w,H/2-F*(D@u)/w]-U
    def go(o,n=1.,seed=None):
        best=None; o=[(k,c,a+(seed.normal(0,n) if seed else 0),b+(seed.normal(0,n) if seed else 0)) for k,c,a,b in o]
        for x0 in (-8,-14):
            for F0 in (.8,1.1):
                r=least_squares(lambda q:np.r_[f(q,o).ravel(),q[9]*8,q[4]*60],[x0,5,.25,.3,0,F0,6.5,19,5,0],bounds=([-60,.5,-1,-.3,-.2,.4,2,6,1.7,-1],[0,30,1.2,1,.2,3,14,40,12,1]),x_scale=[5,3,.2,.2,.05,.3,2,5,2,.3])
                if best is None or r.cost<best.cost: best=r
        return best.x
    q=go(O); R=f(q,O); print(f'bay fixed {P}: foot {q[6]:.2f}, abacus {q[7]:.2f}, pier top {q[8]:.2f}, column {q[7]-q[6]:.2f}, f35 {q[5]*1000/1024*36:.0f}, dist {q[1]:.1f}, roll {math.degrees(q[4]):.1f}, rms {np.sqrt((R**2).sum(1).mean()):.1f}px')
    g=np.random.default_rng(3); M=np.array([go(O,2.,g) for _ in range(60)]); 
    for n,v in (('foot',M[:,6]),('abacus',M[:,7]),('column height',M[:,7]-M[:,6]),('column/bay',(M[:,7]-M[:,6])/P)): print(n,'5-95%',np.percentile(v,[5,50,95]).round(2))
    print('levels scale with the bay; the wall/pavement line fits best near 0.95, so the model uses bay 6.46, foot 4.75, abacus 16.1')

def quadrant():
    """Photo 7454733862. Heads of people at the wall mark the lens level; the wall foot gives the distance."""
    W,H=1024,683; EYE=1.6
    # (level, bay index, side) with side 0 = left edge of pier, 1 = right edge
    G=[(0,0,1,439,656),(0,1,0,587,648),(0,1,1,620,646.5),(0,2,0,737,640),(0,3,0,815,634.5)]
    F1=[(1,0,0,403,429),(1,0,1,438,437),(1,1,0,580,453),(1,1,1,608,459),(1,2,0,710,470),(1,2,1,733,474),(1,3,0,805,485),(1,3,1,822,488)]
    TOP=[(390,135),(460,157.5),(526,182),(594,206),(655,230),(706,251)]
    P=G+F1
    def cam(q,X):
        x,d,yaw,pit,rol,F=q[:6]; F=F*1000
        fw=np.array([math.cos(pit)*math.cos(yaw),math.cos(pit)*math.sin(yaw),math.sin(pit)]); r=np.array([math.sin(yaw),-math.cos(yaw),0]); u=np.cross(r,fw); r,u=r*math.cos(rol)+u*math.sin(rol),u*math.cos(rol)-r*math.sin(rol)
        D=X-[x,-d,EYE]; w=np.maximum(D@fw,.5); return np.c_[W/2+F*(D@r)/w,H/2-F*(D@u)/w],w
    def wall(u,z,k,sl=0): u=np.asarray(u,float); return np.c_[u,-k*u*u/2,np.asarray(z)+sl*u*0]     # concave towards the viewer
    def res(q,noise=None,hor=True):
        f1,top,w,pw,k,sl=q[6:12]; us=q[12:18]; o=[*P]; U=np.array([a[3:] for a in o],float); T=np.array(TOP)
        if noise is not None: U=U+noise[:len(U)]; T=T+noise[len(U):len(U)+len(T)]
        u=np.array([b*w+s*pw for _,b,s,*_ in o]); z=np.array([f1 if l else sl*uu for (l,*_),uu in zip(o,u)])
        a=(cam(q,wall(u,z,k))[0]-U).ravel(); b=(cam(q,wall(us,[top]*6,k))[0]-T).ravel()
        h=[]                                       # heads of people standing at the wall sit on the lens level line
        if hor: h=[(cam(q,wall([1.5*w],[1.65],k))[0][0][1]-600)/2]
        return np.r_[a,b,h,q[4]*80,(k-1/110)*300,sl*150]
    def go(noise=None):
        best=None
        for d0 in (18,26):
            for F0 in (.75,1.0):
                q0=[2,d0,1.2,.3,0,F0,8,17.5,7,1.2,.009,0,0,4,8,12,16,20]
                r=least_squares(res,q0,args=(noise,),bounds=([-40,6,.2,0,-.2,.4,4,10,3,.4,0,-.03]+[-20]*6,[40,60,2.6,.8,.2,2.2,14,30,14,3,.02,.03]+[60]*6),loss='soft_l1',f_scale=2,x_scale=[5,5,.2,.1,.05,.2,1,2,1,.3,.005,.01]+[4]*6)
                if best is None or r.cost<best.cost: best=r
        return best.x
    q=go(); r=res(q)[:2*(len(P)+6)]; print(f'string over mezzanine {q[6]:.2f} (model 7.4), wall top string {q[7]:.2f} (model 19.1), bay {q[8]:.2f}, pier {q[9]:.2f}, dist {q[1]:.1f}, f35 {q[5]*1000/1024*36:.0f}, curve R {1/max(q[10],1e-6):.0f}, slope {q[11]*100:.1f}%, rms {np.sqrt((r**2).mean()*2):.1f}px, top/f1 {q[7]/q[6]:.2f} (model {19.1/7.4:.2f})')
    g=np.random.default_rng(2); M=np.array([go(g.normal(0,1.2,(len(P)+6,2))) for _ in range(25)])
    for n,i in (('string',6),('top',7),('bay',8)): print(n,np.percentile(M[:,i],[5,50,95]).round(2))

if __name__ == '__main__':
    for n in sys.argv[1:] or ('circus', 'quadrant', 'selfridges'): print('==', n); globals()[n]()
