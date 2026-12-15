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
    i=n%1000
    with zipfile.ZipFile('bank1000.zip') as z:
        item=json.loads(z.read('bank.json'))[i]
        lines=item['lines'];voice=item['voice']
        if len(lines)!=5 or len(item['audio'])!=5:raise ValueError('Incomplete story')
        for j,name in enumerate(item['audio']):P(f'{j}.mp3').write_bytes(z.read(name))
    clips=json.loads(P('clips.json').read_text());source=P('source.media')
    if len(clips)!=211 or len({row[0] for row in clips})!=211:raise ValueError('Expected 211 unique sources')
    local={c[0]:('sunrise.webm' if c[0].startswith('Sunrise_Glow_') else 'reserve.mp4') for c in clips if c[0].startswith(('Sunrise_Glow_','Sahalie_Falls_'))}
    for k in range(0 if offline else 4):
        name,author,license,water=clips[(n+k*47)%len(clips)]
        if name in local:break
        md=hashlib.md5(name.encode()).hexdigest()
        url=f'https://upload.wikimedia.org/wikipedia/commons/{md[0]}/{md[:2]}/'+up.quote(name)
        try:
            sp.run(['curl','--proto','=https','-fsSL','--max-time','48','--max-filesize','110000000','-A','CharsooMorning/1.0 (https://t.me/CharsooyeBazarBourse)',url,'-o',str(source)],check=True)
            dur,v,_=probe(source)
            if dur>=12 and v['height']>=720:break
        except Exception:print('Source unavailable:',name)
    else:name=next(x for x in local if local[x]==('sunrise.webm' if n%2==0 else 'reserve.mp4'))
    if name in local:
        name,author,license,water=next(c for c in clips if c[0]==name)
        shutil.copyfile(local[name],source);dur=probe(source)[0]
    seek=round(max(0,dur-23)*((n//len(clips))%4)/4,3)
    page='https://commons.wikimedia.org/wiki/File:'+up.quote(name)
    caption='☀️ صبح بخیر\n@CharsooyeBazarBourse'
    credit=f'{name} • {author} • {page} • CC {license} • cropped, retimed, new audio and subtitles'
    if license!='0':
        link='https://creativecommons.org/licenses/by/'+license+'/'
        caption+=f'\n🎥 <a href="{page}">{escape(P(name).stem.replace("_"," "))}</a> · {escape(author)} · <a href="{link}">CC BY {license}</a> · تدوین‌شده'
        credit+=' '+link
    cfg=dict(day=n,voice=voice,lines=lines,seek=seek,stretch=max(1,22.8/dur),credit=credit,water=water,caption=caption,date=day)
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
