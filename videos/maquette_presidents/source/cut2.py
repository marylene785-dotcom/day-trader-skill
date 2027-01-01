from rembg import remove,new_session
from PIL import Image,ImageOps
i=Image.open("/root/.claude/uploads/9ddaf0dc-d7d2-5d91-8fff-b40872643528/5dbf1995-image.webp").convert("RGB").crop((0,60,560,436))
i=i.resize((i.width*2,i.height*2),Image.LANCZOS)
c=remove(i,session=new_session("isnet-general-use"));c=c.crop(c.getbbox());c.save("img/ahidjo_cut.png");print(c.size)
