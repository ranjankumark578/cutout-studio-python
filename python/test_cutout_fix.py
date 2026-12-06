import io, json, time, numpy as np
from PIL import Image, ImageDraw
import sys, os; sys.path.insert(0, os.path.dirname(__file__)); import cutout_fix as cf
W,H=1200,1000
yy,xx=np.mgrid[:H,:W]
photo=np.full((H,W,3),(205,205,200),np.uint8)
d=Image.fromarray(photo); dr=ImageDraw.Draw(d)
dr.ellipse((400,200,800,600),fill=(40,30,25))          # hair
dr.rectangle((350,600,850,1000),fill=(40,80,200))      # blue shirt
photo=np.array(d)
# cutout: hair clipped too tight + shirt rim missing
a=np.zeros((H,W),np.uint8)
m=Image.new('L',(W,H),0); ImageDraw.Draw(m).ellipse((430,230,770,570),fill=255)
ImageDraw.Draw(m).rectangle((380,640,820,1000),fill=255)
a=np.array(m)
cut=np.dstack([photo,a]); 
def png(arr,mode):
    b=io.BytesIO(); Image.fromarray(arr,mode).save(b,'PNG'); return b.getvalue()
jb=io.BytesIO(); Image.fromarray(photo).save(jb,'JPEG',quality=95)
regs=[{"mode":"rebuild","points":[[380,180],[820,180],[820,420],[380,420]]},
      {"mode":"key","points":[[330,600],[880,600],[880,900],[330,900]]}]
t=time.time(); out=cf.fix(png(cut,'RGBA'),jb.getvalue(),json.dumps(regs)); print('sec',round(time.time()-t,2))
o=np.array(Image.open(io.BytesIO(out)))
print(o.shape)
print('hair alpha at (440,300) before/after', a[300,440], o[300,440,3])
print('shirt alpha at (365,800) before/after', a[800,365], o[800,365,3])
print('far away unchanged', (o[:150]==cut[:150]).all(), (o[:, :250]==cut[:, :250]).all())
assert o[300,440,3] > 200 and o[800,365,3] > 200, 'circled areas were not restored'
assert (o[:150]==cut[:150]).all() and (o[:, :250]==cut[:, :250]).all(), 'pixels outside the circles changed'
print('OK')
