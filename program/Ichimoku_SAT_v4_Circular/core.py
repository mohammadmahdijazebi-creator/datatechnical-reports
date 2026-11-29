from pathlib import Path
import csv, io, re, math, zipfile, sys
from PIL import Image, ImageDraw, ImageFont, features
from excel_engine import NAMES, export_excel

BASE=Path(getattr(sys,'_MEIPASS',Path(__file__).parent))
COLORS={1:'#65C78A',2:'#EF8585',3:'#C3CA78',4:'#EEAA79',5:'#E2E8F0'}
LABELS={1:'صعودی',2:'نزولی',3:'ثابت صعودی',4:'ثابت نزولی',5:'خنثی'}

def parse_data(raw, min_rows=52):
    for enc in ('utf-8-sig','utf-16','cp1256'):
        try: text=raw.decode(enc);break
        except UnicodeError: continue
    else: raise ValueError('رمزگذاری فایل قابل تشخیص نیست')
    lines=text.strip().splitlines()
    if not lines: raise ValueError('فایل خالی است')
    try: dialect=csv.Sniffer().sniff('\n'.join(lines[:10]),delimiters=',;\t')
    except csv.Error: dialect=csv.excel
    rows=[]
    for number,r in enumerate(csv.reader(io.StringIO(text),dialect),1):
        if not r or not any(x.strip() for x in r): continue
        if len(r)==1:r=r[0].split()
        # Canonical order: date,time,open,high,low,close,volume; daily may omit time.
        if number==1 and any(x.strip().lower() in ('date','<date>','تاریخ','open') for x in r):continue
        if len(r)==6:r.insert(1,'00:00:00')
        if len(r)!=7:raise ValueError(f'ردیف {number}: تعداد ستون‌ها باید ۷ (روزانه ۶) باشد')
        try:
            nums=[float(x.replace(',','')) for x in r[2:]]
            if not all(math.isfinite(x) for x in nums):raise ValueError()
            if nums[1]<nums[2] or nums[4]<0:raise ValueError()
        except ValueError:raise ValueError(f'ردیف {number}: قیمت یا حجم نامعتبر')
        rows.append([r[0].strip(),r[1].strip(),*nums])
    if len(rows)<min_rows:raise ValueError(f'حداقل {min_rows} کندل برای این ورودی لازم است')
    return rows

def read_zip(path):
    data={};symbol=''
    with zipfile.ZipFile(path) as z:
        if sum(x.file_size for x in z.infolist())>150_000_000:raise ValueError('حجم بازشدهٔ ZIP بیش از ۱۵۰ مگابایت است')
        books=[n for n in z.namelist() if n.lower().endswith('_dashboard_final.xlsx')]
        if books:
            if len(books)!=1:raise ValueError('یک داشبورد برای هر ZIP لازم است')
            from openpyxl import load_workbook
            raw=io.BytesIO(z.read(books[0]))
            with zipfile.ZipFile(raw) as inner:
                if sum(i.file_size for i in inner.infolist())>250_000_000:raise ValueError('حجم اکسل بیش از حد مجاز است')
            wb=load_workbook(raw,read_only=True,data_only=True)
            try:
                for key,title in NAMES.items():
                    if title not in wb.sheetnames:continue
                    rows=wb[title].values
                    if tuple(next(rows,())[:7])!=('تاریخ','ساعت','باز','بیشترین','کمترین','پایانی','حجم'):raise ValueError('ستون‌های نامعتبر: '+title)
                    buf=io.StringIO();writer=csv.writer(buf)
                    for row in rows:
                        if any(x is not None for x in row[:7]):writer.writerow(row[:7])
                    data[key]=parse_data(buf.getvalue().encode(),1)
            finally:wb.close()
            if not data:raise ValueError('اکسل فاقد شیت تایم‌فریم است')
            filename=Path(books[0]).name
            if not z.getinfo(books[0]).flag_bits & 0x800:
                try:filename=filename.encode('cp437').decode('utf8')
                except UnicodeError:pass
            return data,filename[:-len('_Dashboard_Final.xlsx')]
        for name in z.namelist():
            low=name.lower()
            if 'readme' in low:
                text=z.read(name).decode('utf-8-sig',errors='replace')
                for code,label in {'IRO1IKCO0001':'خودرو','IRT1AHRM0001':'اهرم'}.items():
                    if code in text:symbol=label
                if not symbol:
                    m=re.search(r'IRO\w+|IRT\w+',text)
                    if m:symbol=m.group()
            if low.endswith(('.csv','.txt')) and 'readme' not in low:
                key=next((k for k in NAMES if re.search(r'(?:^|[-_ /])'+k+r'(?:[._ /-]|$)',low)),None)
                if key:
                    if key in data:raise ValueError('بیش از یک فایل برای تایم‌فریم '+NAMES[key])
                    data[key]=parse_data(z.read(name),min_rows=1)
    if not data:raise ValueError('فایل تایم‌فریم پیدا نشد؛ نام فایل باید شامل 1day، 5minute، 15minute یا 30minute باشد')
    return data,symbol

def download_daily(symbol):
    try:import finpy_tse as tse
    except ImportError as e:raise RuntimeError('finpy_tse نصب نیست؛ install_finpy.bat را اجرا کنید') from e
    df=tse.Get_Price_History(stock=symbol,ignore_date=True,adjust_price=True,show_weekday=False,double_date=False)
    if df is None or df.empty:raise ValueError('برای این نماد داده‌ای دریافت نشد')
    cols=['Adj Open','Adj High','Adj Low','Adj Close','Volume']
    if not all(c in df.columns for c in cols):raise ValueError('ستون‌های تعدیل‌شده در پاسخ سرویس موجود نیست')
    buf=io.StringIO();writer=csv.writer(buf)
    for idx,row in df.sort_index().iterrows():writer.writerow([str(idx),'00:00:00',*[row[c] for c in cols]])
    return parse_data(buf.getvalue().encode())

def render_png(report,datasets,selected,symbol,path,hour=False):
    scale=2; im=Image.new('RGB',(3200,1920),'#EDF2F7');d=ImageDraw.Draw(im)
    rtl=features.check_feature('raqm')
    def rect(box,color,r=0):d.rounded_rectangle(tuple(int(v*scale) for v in box),radius=r*scale,fill=color)
    def txt(x,y,text,size=20,color='#16324F',anchor='ra'):
        font=ImageFont.truetype(str(BASE/'assets'/'Vazir.ttf'),size*scale)
        opts={'direction':'rtl','language':'fa'} if rtl else {}
        if not rtl:
            import arabic_reshaper
            from bidi.algorithm import get_display
            text=get_display(arabic_reshaper.reshape(str(text)))
        d.text((x*scale,y*scale),str(text),font=font,fill=color,anchor=anchor,**opts)
    rect((28,20,1572,113),'#16324F',20)
    txt(1535,37,symbol+' | نقشهٔ پیوستهٔ وضعیت اندیکاتورها',32,'white')
    txt(1535,80,'از راست به چپ • عدد هر بخش: تعداد ردیف‌های متوالی • آغاز: آخرین دادهٔ واقعی',17,'#D8E5EF')
    slots=[('60minute',814,137)] if hour else [('1day',814,137),('30minute',28,137),('15minute',814,495),('5minute',28,495)]
    for key,left,top in slots:
        if key not in selected:continue
        right=left+758
        rect((left+2,top+5,right+2,top+339),'#DCE5EE',18)
        rect((left,top,right,top+334),'white',18)
        rect((left,top,right,top+58),'#16324F',18)
        rect((left,top+30,right,top+58),'#16324F')
        txt(right-22,top+11,'تایم‌فریم '+NAMES[key],27,'white')
        rec=next((a for a in report if a['sheet']==NAMES[key]),None)
        if rec is None:txt(right-22,top+150,'دیتا وجود ندارد',26);continue
        last=datasets[key][-1]
        txt(right-22,top+70,'آخرین داده: '+str(last[0])+'  |  '+str(last[1]),16,'#64748B')
        for col,label,period,dy in [('H','اسپن بی',52,110),('I','کیجون‌سن',26,216)]:
            groups=rec[col]['runs'];yy=top+dy
            txt(right-22,yy,label+'  |  '+str(period)+' مقدار',21)
            txt(left+22,yy,'اکنون: '+LABELS[groups[0][0]],16,'#526579','la')
            barleft=left+22;barright=right-22;width=barright-barleft;by=yy+35;cur=barright
            for code,count,start in groups:
                nxt=barright-(start+count)/period*width
                rect((nxt,by,cur,by+40),COLORS[code])
                txt((nxt+cur)/2,by+7,count,18,'#172B3A','ma');cur=nxt
            txt(barright,by+45,'آخرین دادهٔ واقعی',12,'#64748B')
            txt(barleft,by+45,str(period-1)+' ردیف بعد',12,'#64748B','la')
    for i,code in enumerate([1,3,2,4]):
        right=1572-i*392;rect((right-365,857,right,898),COLORS[code],10)
        txt(right-182,863,LABELS[code],18,'#172B3A','ma')
    txt(800,919,'تصویر وضعیت فعلی است؛ نوارهای فایل اکسل با ورود دادهٔ جدید به‌روز می‌شوند.',17,'#526579','ma')
    im.save(path,optimize=True)

def generate(datasets,selected,symbol,folder,daily=False,target_image=None):
    import tempfile, shutil
    data={k:v for k,v in datasets.items() if k in selected}
    daily = set(data) == {'1day'}
    if not data:raise ValueError('حداقل یک کارت دارای داده لازم است')
    name=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',symbol).strip(' .') or 'Symbol'
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        x=Path(tmp)/(name+'_Dashboard_Final.xlsx');p=Path(tmp)/(name+'_Dashboard.png')
        from circular import render_circles
        report=export_excel(data,selected,symbol,str(x))
        circles=render_circles(report,data,symbol,tmp,daily)
        export_excel(data,selected,symbol,str(x),circle_images=circles)
        render_png(report,data,selected,symbol,p)
        with Image.open(p) as original:
            cards=original.copy()
        if target_image is not None and not daily:
            from PIL import ImageOps
            board=Image.new('RGB',(5400,2150),'#EDF2F7')
            board.paste(cards.crop((0,0,3200,260)),(1100,0))
            positions={'1day':(3740,1160),'30minute':(1940,1160),'15minute':(140,365),'5minute':(140,1160)}
            for k,left,y in [('1day',1628,274),('30minute',56,274),('15minute',1628,990),('5minute',56,990)]:
                if k in data:board.paste(cards.crop((left,y,left+1520,y+678)),positions[k])
            if '60minute' in data:
                render_png(report,data,{'60minute'},symbol,p,hour=True)
                with Image.open(p) as hr:board.paste(hr.crop((1628,274,3148,952)),(1940,365))
            with Image.open(target_image) as tg:
                tile=ImageOps.contain(tg,(1760,860),Image.Resampling.LANCZOS);board.paste(tile,(4500-tile.width//2,270))
            board.paste(cards.crop((0,1676,3200,1920)),(1100,1900));cards=board
        if daily:
            # Preserve the exact daily card pixels, without the three empty slots.
            cards=cards.crop((1628,274,3148,952))
        width=1800*len(circles);height=2100+cards.height
        combined=Image.new('RGB',(width,height),'#EDF2F7')
        # RTL reading order: Tenkan on right, Kijun middle, Span B left.
        for i,circle in enumerate(circles):
            with Image.open(circle) as ring:combined.paste(ring,((len(circles)-1-i)*1800,0))
        combined.paste(cards,((width-cards.width)//2,2100))
        combined.save(p,optimize=True)
        shutil.copy2(x,folder/x.name);shutil.copy2(p,folder/p.name)
    return folder/x.name,folder/p.name
