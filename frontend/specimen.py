"""Generate the demo's synthetic concrete, fracture and overlay materials."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, distance_transform_edt
from PIL import Image, ImageDraw

SIZE = 1200
OUT = Path(__file__).resolve().parent/'public'/'specimen'
OUT.mkdir(parents=True,exist_ok=True)
rng = np.random.default_rng(683)
n=SIZE

def noise(k: int) -> np.ndarray:
    a=Image.fromarray(rng.normal(size=(k,k)).astype('f'))
    return np.asarray(a.resize((n,n),Image.Resampling.BICUBIC))

def broken(a,b,jitter=0.16):
    if np.linalg.norm(b-a)<3:
        return [tuple(a),tuple(b)]
    m=(a+b)/2
    d=(b-a)[::-1]*[-1,1]
    m+=d*rng.uniform(-jitter,jitter)
    return broken(a,m,jitter)[:-1]+broken(m,b,jitter)

def path(coords):
    pts=np.array(coords)*n
    poly=[]
    for a,b in zip(pts,pts[1:]):
        poly+=broken(a,b)[:-1]
    return poly+[tuple(pts[-1])]

fracture=Image.new("L",(n,n))
draw=ImageDraw.Draw(fracture)
def stroke(pts,w,taper=False):
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        width=int(max(1,w*(1-i/len(pts) if taper else 1)*rng.uniform(.7,1.4)))
        draw.line([a,b],fill=255,width=width)
        if rng.random()<.028:
            end=np.array(a)+rng.uniform(-80,80,2)
            draw.line(broken(np.array(a),end),255,max(1,int(w/6)))
main=path([(-.04,.32),(.10,.36),(.18,.44),(.30,.42),(.39,.48),(.46,.61),(.60,.56),(.69,.67),(.81,.64),(.90,.75),(1.04,.78)])
stroke(main,13)
for location,end,width in [
    (.12,(.22,.04),6),(.23,(-.01,.75),5),(.43,(.29,.94),8),
    (.49,(.77,.15),9),(.63,(.51,1.02),4),(.79,(1.02,.41),7),(.89,(.8,1.02),5)]:
    pt=np.array(main[int(len(main)*location)])
    dest=np.array(end)*n
    branch=broken(pt,dest,.23)
    stroke(branch,width,True)
    for f in [.32,.67]:
        start=np.array(branch[int(f*len(branch))])
        stroke(broken(start,start+rng.uniform(-.15,.15,2)*n),3,True)
mask=np.asarray(fracture)>0
dist=distance_transform_edt(~mask)
inside=distance_transform_edt(mask)
rough=noise(110)+noise(320)*.7+noise(n)*.5
pebbles=Image.new('L',(n,n),128)
pen=ImageDraw.Draw(pebbles)
for i in range(11500):
    x,y=rng.uniform(0,n,2)
    r=rng.exponential(3.8)+.4
    t=np.arange(8)*np.pi/4
    radii=r*rng.uniform(.55,1.35,len(t))
    pen.polygon(list(zip(x+radii*np.cos(t),y+radii*np.sin(t)*rng.uniform(.4,1))),fill=int(rng.choice([48,93,105,147,172,189])))
stones=gaussian_filter(np.array(pebbles,dtype='f')-128,.55)
pits=np.maximum(0,noise(160)+noise(390)*.55+noise(850)*.3-1.72)
elevation=.6*rough+stones*.036-3*pits+noise(32)
dy,dx=np.gradient(gaussian_filter(elevation,1.1))
surface=166+noise(6)*8+noise(26)*8+noise(75)*6+noise(196)*7+noise(600)*8+noise(n)*17+stones*.76-pits*71+(dx+dy)*64
def save(field,name):
    rgb=np.clip(field[:,:,None]*[1.025,1.012,.975],0,255).astype('uint8')
    Image.fromarray(rgb).save(OUT/(name+'.jpg'),quality=92,optimize=True)
save(np.vstack((surface[200:310],surface[500:610])),'aggregate')
lip=np.exp(-dist/(6+np.clip(rough*3,-4,6)))
edge=gaussian_filter(lip,1.8)
gy,gx=np.gradient(edge)
face=surface-lip*(53+rough*14)+(gy+gx)*675
face[mask]=(np.maximum(7,56-13*inside)+noise(800)*7)[mask]
save(face,'concrete')
# Registered emissive linework for the translucent fracture plane.
a=np.maximum(np.exp(-dist/22)*.74,np.exp(-dist/2.5))
rgba=np.full((n,n,4),255,dtype='uint8')
rgba[:,:,1]=np.clip(66+np.maximum(0,inside-1)*23,66,224)
rgba[:,:,2]=np.clip(np.maximum(0,inside-2)*13,0,128)
rgba[:,:,3]=a*255
Image.fromarray(rgba).resize((900,900)).save(OUT/'trace.png',optimize=True)
