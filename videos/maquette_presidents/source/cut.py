import os
from rembg import remove,new_session
from PIL import Image,ImageOps
s=new_session("isnet-general-use")
W=Image.new('RGB',(1500,600),(0,90,60));x=0
for n in("biya2022","andrews","ahidjoWH"):
  try:i=Image.open(f"img/{n}.jpg").convert("RGB")
  except Exception as e:print(n,e);continue
  c=remove(i,session=s);c.save(f"img/{n}_cut.png");print(n,i.size)
  i.thumbnail((240,600));W.paste(i,(x,0));c.thumbnail((250,600));W.paste(c,(x+245,0),c);x+=500
W.save("cuts.jpg")
