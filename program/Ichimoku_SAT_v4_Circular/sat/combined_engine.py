import csv
import datetime as dt
from pathlib import Path
import numpy as np
from scipy.signal import find_peaks
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import arabic_reshaper
from bidi.algorithm import get_display
import jdatetime


def fa(s):
    # Each paragraph has its own RTL base direction; preserve newline order.
    return '\n'.join(get_display(arabic_reshaper.reshape(line), base_dir='R')
                     for line in str(s).split('\n'))


def persian_font():
    """Find licensed fonts supplied by the user, including per-user Windows installs."""
    import os
    import sys
    from matplotlib import font_manager as fm
    roots = [Path(__file__).resolve().parent / 'fonts',
             Path(sys.executable).resolve().parent / 'fonts',
             Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts',
             Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'Microsoft/Windows/Fonts']
    candidates = []
    for root in roots:
        if root.is_dir():
            candidates.extend(p for p in root.iterdir() if p.suffix.lower() in ('.ttf', '.otf'))
    candidates.extend(Path(item.fname) for item in fm.fontManager.ttflist)
    names = {}
    for path in dict.fromkeys(candidates):
        try:
            name = FontProperties(fname=str(path)).get_name().lower().replace(' ', '').replace('-', '')
            names.setdefault(name, path)
        except (OSError, RuntimeError, ValueError):
            continue
    for family in ('vazir', 'bnazanin', 'bzar', 'tahoma', 'dejavusans'):
        if family in names:
            fm.fontManager.addfont(str(names[family]))
            actual = FontProperties(fname=str(names[family])).get_name()
            # B fonts often omit Latin letters: use per-glyph fallback.
            return FontProperties(family=[actual, 'DejaVu Sans'])
    return FontProperties(family='DejaVu Sans')


def rasterize_persian(fig):
    """Draw already-shaped RTL text exactly once, independent of MPL shaping."""
    from PIL import Image, ImageDraw, ImageFont
    from matplotlib.text import Text
    from matplotlib.offsetbox import OffsetImage, AnnotationBbox
    from matplotlib.font_manager import findfont
    from matplotlib.ft2font import FT2Font
    from matplotlib.colors import to_rgba
    for artist in list(fig.findobj(match=Text)):
        text = artist.get_text()
        if not any('\ufb50' <= c <= '\ufeff' for c in text):
            continue
        prop = artist.get_fontproperties()
        paths = [findfont(FontProperties(family=[family])) for family in prop.get_family()]
        paths.append(findfont(FontProperties(family='DejaVu Sans')))
        paths = list(dict.fromkeys(paths))
        scale = 3
        size = round(artist.get_fontsize()*scale)
        fonts = [ImageFont.truetype(p,size,layout_engine=ImageFont.Layout.BASIC) for p in paths]
        maps = [FT2Font(p).get_charmap() for p in paths]
        lines=[]
        for line in text.split('\n'):
            runs=[]
            for char in line:
                idx=next((i for i,m in enumerate(maps) if ord(char) in m),len(fonts)-1)
                runs.append((char,fonts[idx]))
            lines.append(runs)
        widths=[sum(font.getlength(char) for char,font in runs) for runs in lines]
        lineheight=int(size*1.8)
        image=Image.new('RGBA',(max(1,int(max(widths,default=0))+12),lineheight*len(lines)+12))
        draw=ImageDraw.Draw(image)
        color=tuple(round(c*255) for c in to_rgba(artist.get_color()))
        for n,runs in enumerate(lines):
            x=image.width-6-widths[n]
            for char,font in runs:
                draw.text((x,6+n*lineheight),char,font=font,fill=color)
                x+=font.getlength(char)
        bounds=image.getbbox()
        if bounds:image=image.crop(bounds)
        ha={'left':0,'center':.5,'right':1}.get(artist.get_ha(),1)
        va={'top':1,'center':.5,'bottom':0,'baseline':0,'center_baseline':.5}.get(artist.get_va(),0)
        box=AnnotationBbox(OffsetImage(np.asarray(image),zoom=1/scale),artist.get_position(),
            xycoords=artist.get_transform(),box_alignment=(ha,va),frameon=False,pad=0,
            annotation_clip=False)
        fig.add_artist(box)
        artist.set_visible(False)


def load_file(path):
    rows = []
    with open(path, encoding='utf-8-sig') as f:
        for line, r in enumerate(csv.reader(f), 1):
            if not r or r[0].startswith('<'):
                continue
            if len(r) < 8:
                raise ValueError(f'Invalid row {line}: at least 8 columns required')
            if r[0].strip().lower() in ('ticker', 'symbol'):
                continue
            if r[1].strip().lower() != 'd':
                raise ValueError(f'Only daily data (Per=d) supported: row {line}')
            date = dt.datetime.strptime(r[2], '%Y%m%d').date()
            prices = np.array([float(r[k]) for k in (4, 5, 6, 7)])
            if not np.all(np.isfinite(prices)) or np.min(prices) <= 0:
                raise ValueError(f'Invalid price at row {line}')
            volume = float('nan')
            if len(r)>8 and r[8].strip():
                try:
                    candidate = float(r[8])
                    if np.isfinite(candidate) and candidate>=0:
                        volume=candidate
                except ValueError:
                    pass
            rows.append((date, prices, r[0], volume))
    if len({r[2] for r in rows}) != 1:
        raise ValueError('Only one symbol per input file is supported')
    rows.sort(key=lambda r: r[0])
    if len(rows) < 60:
        raise ValueError('At least 60 observations required')
    if len({r[0] for r in rows}) != len(rows):
        raise ValueError('Duplicate dates: clean the input first')
    return rows


def suggest(rows):
    start = max(0, len(rows)-320)
    c = np.array([r[1][3] for r in rows[start:]])
    for fraction in [.08, .05, .03, .015]:
        points = []
        for sign, kind in [(1, 'H'), (-1, 'L')]:
            indices, _ = find_peaks(sign*c, distance=8, prominence=np.ptp(c)*fraction)
            points += [(int(i)+start, kind) for i in indices]
        merged = []
        for i, kind in sorted(points):
            if merged and merged[-1][1] == kind:
                prev = merged[-1][0]
                if (kind == 'H' and rows[i][1][3] > rows[prev][1][3]) or (kind == 'L' and rows[i][1][3] < rows[prev][1][3]):
                    merged[-1] = (i, kind)
            else:
                merged.append((i, kind))
        for end in range(len(merged), 4, -1):
            block = merged[end-5:end]
            if [k for _, k in block] == ['L','H','L','H','L']:
                return [i for i, _ in block]
    raise ValueError('No suitable five-point pattern; enter five dates manually')


def jalali(date):
    return jdatetime.date.fromgregorian(date=date).strftime('%Y/%m/%d')


def next_date(last, count, holidays):
    date = last
    for _ in range(count):
        date += dt.timedelta(days=1)
        while date.weekday() in (3,4) or date in holidays:
            date += dt.timedelta(days=1)
    return date


def render(rows, anchors, output, holidays=None):
    holidays = holidays or set()
    if len(anchors) != 5 or anchors != sorted(set(anchors)) or min(anchors)<0 or max(anchors)>=len(rows):
        raise ValueError('Five distinct dates in ascending order required')
    prices = np.array([r[1] for r in rows])
    valid = np.all((prices[:,2] <= prices[:,1]) & (prices[:,0] >= prices[:,2]) & (prices[:,0] <= prices[:,1]) & (prices[:,3] >= prices[:,2]) & (prices[:,3] <= prices[:,1]))
    a,b,c,d,e = anchors
    vals = [prices[i, (2 if k%2==0 else 1)] if valid else prices[i,3] for k,i in enumerate(anchors)]
    A,B,C,D,E = vals
    if not (A<B and C<B and C<D and E<D):
        raise ValueError('Anchors must form low-high-low-high-low; revise dates')
    last = len(rows)-1
    span = D-C
    ret = {q:D-q*span for q in [.236,.382,.5,.618]}
    targets = {q:E+q*span for q in [.618,1,1.618]}
    # Independent projections from E; retain only future events. Group nearby dates.
    events = []
    for name, length in [('AB', b-a), ('CD', d-c)]:
        for ratio in [.382,.5,.618,1,1.272,1.618,2]:
            x = e+int(np.floor(length*ratio+.5))
            if last < x <= last+90:
                events.append((x, name, ratio))
    groups = []
    for event in sorted(events):
        if groups and event[0]-groups[-1][0][0] <= 2:
            groups[-1].append(event)
        else:
            groups.append([event])
    groups = [g for g in groups if len({v[1] for v in g}) == 2][:4]
    right = max(last+25, max([g[-1][0]+10 for g in groups], default=last+25))
    left = max(0, min(a-20,last-180))
    fp = persian_font()
    fig = plt.figure(figsize=(17,12), facecolor='white')
    gs = fig.add_gridspec(2,1,height_ratios=[4,1.4],left=.06,right=.85,top=.9,bottom=.23,hspace=.03)
    ax=fig.add_subplot(gs[0]); tm=fig.add_subplot(gs[1],sharex=ax)
    for i in range(left,last+1):
        if valid:
            o,h,l,close=prices[i]
            ax.vlines(i,l,h,color='#777777',lw=.7)
            ax.hlines(o,i-.3,i,color='#777777',lw=.7)
            ax.hlines(close,i,i+.3,color='#777777',lw=.7)
    if not valid:
        ax.plot(range(left,last+1),prices[left:,3],color='#666666',lw=1)
    ymin=min(prices[left:,2].min(), min(vals))*.85
    ymax=max(prices[left:,1].max(), max(targets.values()))*1.08
    ax.set_ylim(ymin,ymax);ax.set_xlim(left,right)
    ax.yaxis.tick_right();ax.ticklabel_format(axis='y',style='plain');ax.spines[['top','left']].set_visible(False);ax.tick_params(axis='x',labelbottom=False)
    ax.set_title(f'{rows[-1][2]} | Daily | Price & Time Fibonacci | Linear',loc='left')
    slope=(C-A)/(c-a)
    ax.plot([a,last+8],[A,A+(last+8-a)*slope],color='#202944',lw=1.5)
    for i,value,label in zip(anchors,vals,'ABCDE'):
        ax.scatter(i,value,s=25,facecolor='white',edgecolor='#263145',zorder=5)
        ax.annotate(label,(i,value),xytext=(0,10),textcoords='offset points')
        ax.vlines(i,ymin,value,color='#bbbbbb',lw=.6)
    for ratio,value in ret.items():
        ax.hlines(value,c,last+7,color='#b56b6b',lw=.8)
        ax.text(last+8,value,f'{value:,.0f} Ret {ratio}',fontsize=9,color='#a44d4d',va='center')
    for ratio,value in targets.items():
        ax.hlines(value,e,right-5,color='#b56b6b',lw=.8)
        ax.text(right-4,value,f'{value:,.0f} APP {ratio}',fontsize=9,color='#a44d4d',va='center')
    close=prices[-1,3]
    ax.axvline(last,color='#777777',ls=':',lw=.8)
    ax.text(right,close,f' {close:,.0f} ',bbox={'facecolor':'#fff000','edgecolor':'none'},va='center')
    tm.set_ylim(0,1);tm.set_yticks([]);tm.spines[['left','right','top']].set_visible(False)
    summaries=[]
    for idx,g in enumerate(groups,1):
        lo,hi=g[0][0],g[-1][0]
        ax.axvspan(lo-.5,hi+.5,color='#b68888',alpha=.12)
        for event in g:
            ax.axvline(event[0],color='#ad8080',lw=.6)
        dates=[next_date(rows[-1][0],n-last,holidays) for n in [lo,hi]]
        label=f'T{idx}\n{jalali(dates[0])}\n{jalali(dates[1])}\n+{lo-last}..{hi-last}'
        tm.text((lo+hi)/2,.68 if idx%2 else .3,label,ha='center',va='center',fontsize=8,bbox={'facecolor':'white','edgecolor':'#c6aaaa'})
        ax.text((lo+hi)/2,ymax*.97,f'T{idx}',ha='center',color='#a35f5f')
        detail='; '.join(f'{name} x {ratio}' for _,name,ratio in g)
        summaries.append(f'T{idx}: {jalali(dates[0])} تا {jalali(dates[1])} | {lo-last} تا {hi-last} جلسه | {detail}')
    ticks=sorted(set(anchors+[last]))
    tm.set_xticks(ticks);tm.set_xticklabels([jalali(rows[i][0]) for i in ticks],rotation=35,ha='right',fontsize=8)
    tm.text(.01,.92,fa(f'AB: {b-a} جلسه | CD: {d-c} جلسه\nمبدأ پروجکشن‌های زمانی: E\nتاریخ‌های آینده برآوردی‌اند.'),transform=tm.transAxes,fontproperties=fp,va='top',fontsize=14)
    fig.text(.9,.95,fa('تحلیل قیمت و زمان | سبک داینامیک تریدر'),fontproperties=fp,ha='right',fontsize=20)
    nearest=min(targets.values())
    notes=[
        f'آخرین داده: {jalali(rows[-1][0])} / {rows[-1][0]} | قیمت: {close:,.0f} | واحد مطابق فایل؛ روش تعدیل تأیید نشده',
        f'در پنجره‌های زمانی، تثبیت بالای D در {D:,.0f} شرط بررسی ادامه حرکت به اهداف APP است؛ هدف اول محاسباتی: {nearest:,.0f}.',
        f'ردشدن از مقاومت می‌تواند با اصلاح همراه شود؛ شکست کف E در {E:,.0f} سناریوی صعودی را تضعیف می‌کند.',
        'زمان به‌تنهایی جهت حرکت یا رسیدن به هدف را تعیین نمی‌کند؛ پنجره‌ها نقاط بررسی واکنش قیمت‌اند، نه سیگنال قطعی.',
        'تقویم: شنبه تا چهارشنبه، با حذف تعطیلات واردشده؛ توقف نماد و تعطیلات واردنشده تاریخ آینده را جابه‌جا می‌کنند.',
        'نقاط پیشنهادی با نگاه به تاریخچه انتخاب شده‌اند؛ به تأیید کاربر نیاز دارند. احتمال عددی بدون آزمون آماری ارائه نشده.',
        'نمودار OHLC' if valid else 'هشدار: OHLC ناسازگار است؛ تمام محاسبات نقاط مبنا و نمودار بر اساس بسته‌شدن انجام شد.',
        'این برنامه مستقل است و خروجی خود داینامیک تریدر نیست. تحلیل احتمالی است، نه توصیه معامله.'
    ]
    if not groups:
        notes[3]='در ۹۰ جلسه آینده هم‌پوشانی مستقل AB و CD با فاصله حداکثر دو جلسه یافت نشد؛ خطوط زمانی ساختگی رسم نشد.'
    for j,note in enumerate(notes):
        fig.text(.95,.140-j*.025,fa(note),fontproperties=fp,ha='right',fontsize=14)
    output=Path(output)
    rasterize_persian(fig)
    try:
        fig.savefig(output,dpi=180,bbox_inches='tight')
    finally:
        plt.close(fig)
    report='\n'.join(notes+['','پنجره‌های زمانی:']+summaries+['','نقاط مبنا:']+[f'{label}: {rows[i][0]} | {value:,.2f}' for label,i,value in zip('ABCDE',anchors,vals)]+['','Ret: '+str(ret),'APP: '+str(targets)])
    output.with_suffix('.txt').write_text(report,encoding='utf-8-sig')
    return report
