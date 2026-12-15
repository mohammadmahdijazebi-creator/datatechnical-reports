from pathlib import Path as P
import datetime as dt,os,sys,json,zipfile,subprocess as sp,hashlib,urllib.parse as up,shutil
from PIL import features
from html import escape

def probe(path):
    d=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',path]))
    v=next(s for s in d['streams'] if s['codec_type']=='video')
    return float(d['format']['duration']),v,d['streams']

def prepare(day,offline=False):
    if not features.check('raqm'):raise RuntimeError('Persian shaping unavailable')
    n=(dt.date.fromisoformat(day)-dt.date(2026,12,16)).days
    stories=P('stories.txt').read_text().strip().split('\n\n');i=n%len(stories)
    lines=[x.split('|') for x in stories[i].splitlines()]
    assert len(lines)==5 and all(len(x)==2 for x in lines)
    with zipfile.ZipFile('speech.zip') as z:
        for j in range(5):P(f'{j}.mp3').write_bytes(z.read(f'{i}-{j}.mp3'))
    clips=json.loads(P('clips.json').read_text());source=P('source.media')
    for k in range(0 if offline else 3):
        name,author,license,water=clips[(n+k*3)%len(clips)]
        if name.startswith(('Sahalie_','Sunrise_')):break
        md=hashlib.md5(name.encode()).hexdigest()
        url=f'https://upload.wikimedia.org/wikipedia/commons/{md[0]}/{md[:2]}/'+up.quote(name)
        try:
            sp.run(['curl','--proto','=https','-fsSL','--max-time','48','--max-filesize','110000000','-A','CharsooMorning/1.0 (https://t.me/CharsooyeBazarBourse)',url,'-o',str(source)],check=True)
            dur,v,_=probe(source)
            if dur>=12 and v['height']>=720:break
        except Exception:print('Source unavailable:',name)
    else:name='Sunrise_' if n%2==0 else 'Sahalie_'
    if name.startswith(('Sahalie_','Sunrise_')):
        sunrise=name.startswith('Sunrise_')
        name,author,license,water=next(c for c in clips if c[0].startswith('Sunrise_' if sunrise else 'Sahalie_'))
        shutil.copyfile('sunrise.webm' if sunrise else 'reserve.mp4',source);dur=probe(source)[0]
    seek=round(max(0,dur-23)*((n//len(clips))%4)/4,3)
    page='https://commons.wikimedia.org/wiki/File:'+up.quote(name)
    caption='☀️ صبح بخیر\n@CharsooyeBazarBourse'
    credit=f'{name} • {author} • {page} • CC {license} • cropped, retimed, new audio and subtitles'
    if license!='0':
        link='https://creativecommons.org/licenses/by/'+license+'/'
        caption+=f'\n🎥 <a href="{page}">{escape(name[:-5].replace("_"," "))}</a> · {escape(author)} · <a href="{link}">CC BY {license}</a> · تدوین‌شده'
        credit+=' '+link
    cfg=dict(day=n,voice=int('00100020010002001002'[i]),lines=lines,seek=seek,stretch=max(1,22.8/dur),credit=credit,water=water,caption=caption,date=day)
    P('config.json').write_text(json.dumps(cfg));print('Story',i+1,'Voice',cfg['voice']+1,name,flush=True)

def validate():
    path=P('morning.mp4');dur,v,streams=probe(path)
    if not (22.45<=dur<=22.6 and int(v['nb_frames'])==540 and v['codec_name']=='h264' and (v['width'],v['height'])==(1080,1920) and any(s['codec_name']=='aac' for s in streams) and 100000<path.stat().st_size<49000000):raise RuntimeError('Video validation failed')
    sp.run(['ffmpeg','-v','error','-xerror','-i',str(path),'-f','null','-'],check=True)
    print('VALIDATED:',path.stat().st_size)

if __name__=='__main__':
    for offline in ([True] if '--offline' in sys.argv else [False,True]):
        try:
            prepare(sys.argv[1],offline)
            for script in ['audio.py','video.py']:sp.run([sys.executable,script],check=True,timeout=260)
            validate();break
        except Exception:
            if offline:raise
            print('Retrying render with packaged CC0 footage',flush=True)
