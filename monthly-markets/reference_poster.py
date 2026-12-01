"""Render only the changing lettering onto the supplied reference boards."""
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageOps
ROOT=Path(__file__).parent/'reference'
@lru_cache(None)
def font(n,b=True): return ImageFont.truetype('DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
def label(im,x,y,s,n,color,limit,b=True):
 d=ImageDraw.Draw(im)
 while d.textlength(s,font=font(n,b))>limit and n>8:n-=1
 d.text((x,y),s,fill=color,font=font(n,b),anchor='lm')
def strip(im,x,X,yl,yr,bl,br,p):
 # Map each column of the typeset strip between the board's two receding edges.
 for i in range(X-x):
  t=i/(X-x-1);a=round(yl+(yr-yl)*t);b=round(bl+(br-bl)*t)
  im.paste(p.crop((i,0,i+1,p.height)).resize((1,max(1,b-a)),Image.Resampling.BICUBIC),(x+i,a))
def render(title,board,data,changes,stamp,mode=None):
 balance=sum((v>0)-(v<0) for v in changes.values());mode=mode or ('Green' if balance>0 else 'Red' if balance<0 else 'Mixed');green=mode=='Green';im=Image.open(ROOT/('Green.webp' if green else 'Red.webp')).convert('RGB')
 if mode=='Mixed':
  bull=Image.open(ROOT/'Green.webp').convert('RGB').crop((0,0,490,768));bull=ImageOps.mirror(bull.resize((459,714),Image.Resampling.LANCZOS));mask=Image.new('L',bull.size);d=ImageDraw.Draw(mask)
  for x in range(459):d.line((x,0,x,713),fill=min(255,x*5,(458-x)*15))
  im.paste(bull,(380,0),mask)
 def patch(x,X,edges,lines):
  p=Image.new('RGB',(X-x,64),'#090a0e');
  for args in lines:label(p,*args)
  strip(im,x,X,*edges,p)
 if (title=='Daily')==green:
  x,X=(922,1045) if green else (858,950);e=(52,45,106,99) if green else (49,43,99,94);patch(x,X,e,[(1,32,title.upper(),37,'#f4f2ea',X-x-2,True)])
 x,X=(923,1348) if green else (859,1247);patch(x,X,(113,84,141,116) if green else (106,81,132,108),[(2,32,'Latest session' if title=='Daily' else 'Week to date  |  Latest available sessions',23,'#ddd9d1',X-x-4,False)])
 left=[148,206,264,322,379,436,493,551,609,668] if green else [138,193,247,300,352,404,457,511,566,621];right=[124,189,249,310,371,433,495,556,618,678] if green else [116,178,236,292,346,401,461,520,578,635]; x,X=(993,1348) if green else (923,1252); panel_start=913 if green else 849
 for j,n in enumerate(board):
  def at(i):return round(left[i]+(right[i]-left[i])*(x-panel_start)/(X-panel_start))
  v=changes[n];price=format(data[n]['rows'][-1][1],',.3f' if n=='Silver' else ',.2f');name=n.upper()+(' (COMEX)' if n in ('Gold','Silver') else '');col=('#80d69a' if v>0 else '#eb7075' if v<0 else '#cdced1');split=round((X-x)*.54);patch(x,X,(at(j)+3,right[j]+3,at(j+1)-2,right[j+1]-2),[(4,17,name,16,'#e9e6df',split-6,True),(4,43,price,24,'#eee0bf',split-6,True),(split+4,20,('▲' if v>0 else '▼' if v<0 else '–')+f' {v:+.2f}%',24,col,X-x-split-8,True),(split+4,49,data[n]['time'],14,'#dedede',X-x-split-8,False)])
 x,X=(970,1344) if green else (905,1248);patch(x,X,(679,695,718,734) if green else (632,649,663,681),[(1,32,'Yahoo Finance  /  '+stamp+'  /  not live',17,'#d1cbc1',X-x-4,False)])
 return im
