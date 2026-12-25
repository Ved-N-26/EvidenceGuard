"""Generate the lab's deterministic demonstration surface, no measured outputs."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter


def generate(path: Path) -> None:
    rng = np.random.default_rng(302)
    h, w = 480, 960
    y, x = np.indices((h,w))
    def noise(sigma):
        a=gaussian_filter(rng.normal(size=(h,w)),sigma)
        return a / a.std()
    concrete = 155 + 10*noise(18) + 6*noise(3) + 5*noise(0.8) + 4*noise(0)
    concrete += 16*np.sin((x+y)/215)
    concrete -= np.clip(noise(1.8)-1.7,0,1.4)*27
    concrete -= np.clip(noise(0.5)-1.55,0,1.8)*17
    layer=Image.new('L',(w,h))
    pen=ImageDraw.Draw(layer)
    def fracture(points,width):
        for a,b in zip(points,points[1:]):
            def divide(p,q):
                delta=q-p
                if np.linalg.norm(delta)<4:
                    pen.line([tuple(p),tuple(q)],fill=255,width=max(1,int(width*rng.uniform(.55,1.6))))
                    return
                mid=(p+q)/2+np.array([delta[1],-delta[0]])*rng.uniform(-.19,.19)
                divide(p,mid)
                divide(mid,q)
            divide(np.array(a),np.array(b))
    fracture([(0,334),(110,319),(165,277),(236,296),(303,242),(371,257),(436,201),(518,222),(568,174),(655,183),(706,144),(817,174),(886,113),(960,99)],5)
    fracture([(165,277),(191,233),(153,175),(177,147),(140,65)],2)
    fracture([(303,242),(294,183),(334,130),(323,79),(354,25)],2)
    fracture([(436,201),(469,270),(536,314),(550,365),(622,405),(668,480)],3)
    fracture([(536,314),(595,302),(645,322),(681,299)],1)
    fracture([(655,183),(693,245),(770,272),(782,315),(846,343)],2)
    fracture([(817,174),(820,110),(782,58),(800,0)],1)
    fracture([(110,319),(108,350),(69,387),(29,406)],1)
    fracture([(436,201),(459,163),(502,117),(530,66)],1)
    mask=np.array(layer,dtype=float)/255
    concrete-=78*gaussian_filter(mask,3)+32*gaussian_filter(mask,10)
    concrete+=20*np.roll(mask,-3,axis=0)
    gray=np.where(mask,23+7*noise(.8),concrete)
    with path.open("xb") as f:
        Image.fromarray(np.clip(gray,0,255).astype('uint8')).save(f,format="PNG")


if __name__ == "__main__":
    generate(Path(__file__).parent / "public" / "fracture.png")
