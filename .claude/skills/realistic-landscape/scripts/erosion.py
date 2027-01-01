"""水滴による浸食シミュレーション(numpyベクトル化)。高さ配列→沢と尾根が刻まれた高さ配列"""
import numpy as np
def erode(h,cell,drops=260000,batch=6000,life=56,seed=1,inertia=.08,cap=5.,dep=.12,ero=.35,evap=.03,grav=4.,maxd=.55):
    h=h.astype(np.float64)/cell; ny,nx=h.shape; r=np.random.default_rng(seed)
    def grad(x,y):
        i=x.astype(int);j=y.astype(int);u=x-i;v=y-j;a=h[j,i];b=h[j,i+1];c=h[j+1,i];d=h[j+1,i+1]
        return (b-a)*(1-v)+(d-c)*v,(c-a)*(1-u)+(d-b)*u,a*(1-u)*(1-v)+b*u*(1-v)+c*(1-u)*v+d*u*v,i,j,u,v
    def put(i,j,u,v,q):
        for o,p,w in((0,0,(1-u)*(1-v)),(1,0,u*(1-v)),(0,1,(1-u)*v),(1,1,u*v)): np.add.at(h,(j+p,i+o),q*w)
    for _ in range(drops//batch):
        x=r.uniform(2,nx-4,batch);y=r.uniform(2,ny-4,batch);dx=np.zeros(batch);dy=np.zeros(batch);s=np.ones(batch);w=np.ones(batch);m=np.zeros(batch)
        for _ in range(life):
            gx,gy,z,i,j,u,v=grad(x,y); dx=dx*inertia-gx*(1-inertia);dy=dy*inertia-gy*(1-inertia);n=np.hypot(dx,dy)+1e-9;dx/=n;dy/=n
            x2=np.clip(x+dx,2,nx-4);y2=np.clip(y+dy,2,ny-4);dz=grad(x2,y2)[2]-z
            c=np.maximum(-dz,.01)*s*w*cap; q=np.where((m>c)|(dz>0),np.where(dz>0,np.minimum(dz,m),(m-c)*dep),-np.minimum(np.minimum((c-m)*ero,np.maximum(-dz,0)),maxd)*.5)
            put(i,j,u,v,q); m=np.maximum(m-q,0); s=np.sqrt(np.maximum(s*s-dz*grav,.01)).clip(0,6); w*=1-evap; x,y=x2,y2
    k=np.array([.12,.76,.12]); 
    for ax in(0,1): h=np.apply_along_axis(lambda a:np.convolve(np.pad(a,1,'edge'),k,'valid'),ax,h)
    return h*cell

def talus(h,cell,deg=49,it=400,k=.22):
    """安息角より急な所を崩して、針状の峰をなくす"""
    h=h.copy(); lim=np.tan(np.radians(deg))*cell
    for _ in range(it):
        for ax in(0,1):
            d=np.diff(h,axis=ax); m=np.sign(d)*np.maximum(np.abs(d)-lim,0)*k
            if ax: h[:,:-1]+=m; h[:,1:]-=m
            else: h[:-1]+=m; h[1:]-=m
    return h
