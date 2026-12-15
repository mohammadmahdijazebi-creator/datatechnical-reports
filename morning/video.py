from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np,subprocess as sp
import json
cfg=json.load(open('config.json'))
lines=[(en,fa,a,b) for (en,fa),(a,b) in zip(cfg['lines'],[(.63,4.31),(4.42,8.29),(8.62,12.48),(12.82,16.75),(17.53,21.86)])]
def font(s,en=False):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf' if en else 'Vazir.ttf',s)
def badge(s,i):
 a=1.6*s;f=font(s);w=int(f.getlength('@CharsooyeBazarBourse')+a+1.6*s);h=int(s*2.36);im=Image.new('RGBA',(w,h));p=ImageDraw.Draw(im);p.rounded_rectangle((0,0,w-1,h-1),h//2,(3,20,30,168),outline=(255,255,255,97),width=2);o=.36*s;p.ellipse((o,o,o+a,o+a),'#269fdb');p.polygon([(o+a*x,o+a*y) for x,y in [(.14,.49),(.83,.23),(.7,.81),(.46,.63),(.39,.73),(.37,.57),(.72,.33),(.31,.54)]],'white');p.text((a+s*.68,h/2),'@CharsooyeBazarBourse',font=f,anchor='lm',fill='white');im.save(f'b{i}.png')
badge(32,0);badge(37,1)
y=np.arange(1920);v=Image.new('RGBA',(1080,1920),(1,17,28));v.putalpha(Image.fromarray(np.interp(y,[0,380,830,1150,1360,1520,1920],[72,13,0,100,181,167,101]).astype('uint8')[:,None]).resize(v.size));v.save('shade.png')
for i,(en,fa,_,__) in enumerate(lines):
 a=Image.new('RGBA',(1080,360));p=ImageDraw.Draw(a)
 for text,sz,yy,isEn in [(en,51 if i!=4 else 62,84,True),(fa,69 if i!=4 else 86,240,False)]:
  while font(sz,isEn).getlength(text)>954:sz-=1
  p.text((540,yy),text,font=font(sz,isEn),anchor='mm',fill='#ffe4ac' if isEn else '#ffffff',stroke_width=0 if isEn else 1)
 p.line((459,156,520,156),'#f5d293',2);p.line((560,156,621,156),'#f5d293',2);p.polygon([(540,149),(547,156),(540,163),(533,156)],'#ffe4ac');b=Image.new('RGBA',a.size);b.putalpha(a.getchannel('A').filter(ImageFilter.GaussianBlur(7)));b.alpha_composite(a);b.save(f't{i}.png')
cmd=['ffmpeg','-y','-loglevel','error','-filter_complex_threads','2','-threads','3','-ss',str(cfg['seek']),'-i','source.media','-i','sound.wav','-i','shade.png'];filters=[f"[0:v]setpts=(PTS-STARTPTS)*{cfg['stretch']},fps=24,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,tpad=stop_mode=clone:stop_duration=0.25,eq=contrast=1.045:saturation=1.18,colorbalance=rs=-.04:gs=.015:bs=.03:rh=.024:bh=-.025[grade]",'[grade][2:v]overlay=0:0[v0]'];
for i,(file,x,y,start,end) in enumerate([(f't{i}',0,1210,a,b) for i,(_,__,a,b) in enumerate(lines)]+[('b0',64,143,0,8.17),('b0','W-w-64',143,8.45,16.94),('b1','(W-w)/2',1635,17.24,22.42)]):
 cmd+=['-loop','1','-framerate','24','-i',file+'.png'];filters+=[f'[{i+3}:v]format=rgba,fade=t=in:st={start}:d=0.45:alpha=1,fade=t=out:st={end-.42}:d=0.42:alpha=1[fg{i}]',f'[v{i}][fg{i}]overlay={x}:{y}:shortest=1[v{i+1}]']
filters+=['[v8]fade=in:d=0.5,fade=out:st=21.77:d=0.73[out]'];cmd+=['-filter_complex',';'.join(filters),'-map','[out]','-map','1:a','-t','22.5','-c:v','libx264','-threads','4','-preset','veryfast','-crf','19','-maxrate','8M','-bufsize','14M','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-metadata','title=صبحانهٔ انگیزشی | @CharsooyeBazarBourse','-metadata','comment='+cfg['credit'],'morning.mp4'];sp.run(cmd,check=True)
