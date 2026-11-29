"""Additive Persian reports. No original image or workbook is modified."""
from pathlib import Path
import json, shutil, subprocess, tempfile, os
import numpy as np
from PIL import Image

ORDER = [('07_Equilibrium','تعادل آماری شش‌ناحیه‌ای'),('06_Cash_Wave_Targets','کش‌دیتا و اهداف مشروط موجی'),('01_Chart','تاریخچه قیمت و ایچیموکو'),('03_Tenkan_9_7_3','تنکنسن ۹، ۷ و ۳'),('02_Data','جدول داده‌ها و ادامه محاسباتی'),('04_Combined_Time','تحلیل ترکیبی قیمت و زمان'),('05_Neely_Channel','کش‌دیتا و کانال فرضی نیلی')]

ORDER += [('09_Ichimoku_Regression','ایچیموکو، کانال رگرسیون و فاصله مشروط'), ('10_Divergence_Heatmap','هیت‌مپ فاصله از اسپن B')]

BASE = [
'این نمودار جایگاه قیمت را در تمام تاریخچه ورودی نشان می‌دهد. درصد داخل رنگ‌ها سهم واقعی رکوردهاست، نه احتمال افزایش یا کاهش قیمت. میانه قیمت تعادلی بنیادی نیست. مرزهای نمودار پایین با تمام فایل محاسبه شده‌اند و برای بک‌تست بدون نگاه به آینده مناسب نیستند. تغییر سابقه ورودی یا تعدیل قیمت می‌تواند مرزها را تغییر دهد.',
'اهداف موجی به نقاط انتخابی و فرض پایان موج وابسته‌اند؛ پایان موج سوم یا آغاز موج چهارم صرفاً با این تصویر اثبات نمی‌شود. ترتیب سقف و کف داخل روز از داده روزانه قابل احراز نیست و تخمین الگوریتمی است. محور قیمت لگاریتمی است ولی اهداف از اختلاف خطی قیمت ساخته می‌شوند. فاصله افقی آینده پیش‌بینی زمان نیست و مرز هم‌پوشانی حد ضرر معاملاتی محسوب نمی‌شود.',
'بخش اول زمینه بلندمدت قیمت و بخش دوم وضعیت ایچیموکو را نمایش می‌دهد. جایگاه قیمت نسبت به ابر، تنکنسن و کیجونسن باید با هم بررسی شود؛ یک تقاطع به‌تنهایی تأیید روند نیست. انتقال ابر به جلو و چیکو به عقب صرفاً قرارداد اندیکاتور است، نه مشاهده قیمت آینده. شکست یا حفظ سطوح به داده جلسات بعد نیاز دارد.',
'تنکنسن میانگین بالاترین سقف و پایین‌ترین کف پنجره است، نه میانگین قیمت‌های پایانی. پنجره ۳ سریع‌تر و پرنوسان‌تر از ۷ و ۹ واکنش نشان می‌دهد. خطوط مقایسه‌ای جابه‌جاشده‌اند؛ همگرایی یا واگرایی آن‌ها در این ابزار الزاماً واگرایی کلاسیک قیمت و اسیلاتور نیست. بخش ادامه محاسباتی پس از آخرین کندل، قیمت آینده نیست و با سقف و کف تازه تغییر می‌کند.',
'ردیف‌های تاریخی داده مشاهده‌شده و ردیف‌های ادامه، خروجی محاسبات موجودند. خانه خالی قیمت آینده نباید صفر یا قیمت پیش‌بینی‌شده تلقی شود. فلش‌ها جهت تغییر همان ستون و وضعیت‌ها رابطه تعریف‌شده دو خط را نشان می‌دهند؛ وضعیت یک ستون به‌تنهایی سیگنال معامله نیست. برای اعداد دقیق و امکان فیلتر، فایل اکسل اصلی مرجع مناسب‌تری از تصویر جدول است.',
'این نمودار روند، میانگین‌ها، کانال رگرسیون، RSI، MACD و حجم را کنار پنجره‌های زمانی می‌گذارد. هم‌جهتی ابزارها شواهد کمکی است، نه تضمین نتیجه. پنجره زمانی جهت حرکت را تعیین نمی‌کند؛ بدون شکست معتبر سطح قیمت، صرف رسیدن به تاریخ تأیید صعود یا نزول نیست. پیوت‌های تاریخی ممکن است با نگاه به آینده شناسایی شده باشند؛ این خروجی بک‌تست یا سیگنال زنده نیست. تاریخ‌های تخمینی تحت تأثیر تقویم و تعطیلات‌اند.',
'نمای ماهانه زمینه بزرگ‌تر و نمای پایین کانال فرضی بر اساس نقاط خودکار را نشان می‌دهد. برچسب‌های دارای علامت سؤال شمارش تأییدشده نیلی نیستند. کانال ۰–B و موازی آن از A ابزار هندسی‌اند؛ عبور قیمت به‌تنهایی ساختار موج را اثبات نمی‌کند. دوره‌های دارای ترتیب مبهم باید مبهم بمانند و دوره آخر ممکن است ناقص باشد. اعتبار شمارش نیازمند بررسی ساختار داخلی و شروط زمانی مستقل است.'
]

def analysis(df):
    c=df['Adj Close'].astype(float); h=df['Adj High'].astype(float); l=df['Adj Low'].astype(float)
    last=float(c.iloc[-1]); texts=BASE.copy()
    b=np.quantile(c,[0,.1,.3,.5,.7,.9,1]); idx=int(np.searchsorted(b[1:-1],last,side='right'))
    names=['خیلی ارزان','ارزان','زیر میانه','بالای میانه','گران','خیلی گران']
    rank=100*((c<last).sum()+.5*(c==last).sum())/len(c)
    texts[0]=f'از {len(c):,} رکورد، آخرین پایانی {last:,.2f}، میانه {b[3]:,.2f} و رتبه تاریخی {rank:.1f} درصد است؛ وضعیت نسبی «{names[idx]}» و نسبت قیمت به میانه {100*last/b[3]:.1f} درصد است. '+texts[0]
    try:
        from cash_targets_export import daily_data
        from cash_algorithms import to_cash,zigzag,find_waves
        p=to_cash(daily_data(df)).price.to_numpy(); w=find_waves(p,zigzag(p,25))
        if w:
            a,b1,b2,b3=p[w]; leg=b3-b2; mid=b3-.382*leg
            texts[1]=f'در سناریوی الگوریتم، سقف سوم {b3:,.0f}، بازه چهارم {b3-.5*leg:,.0f} تا {b3-.236*leg:,.0f} و با فرض کف چهارم {mid:,.0f}، اهداف پنجم {mid+.618*(b3-a):,.0f} تا {mid+b3-a:,.0f} است. مرز هم‌پوشانی {b1:,.0f} است. '+texts[1]
        else:texts[1]='ساختار مناسب برای اهداف ۴ و ۵ یافت نشد؛ هدفی ساخته نمی‌شود. '+texts[1]
    except Exception as exc:texts[1]='محاسبه مستقل اعداد سناریو ممکن نشد؛ به فرض‌ها و اعداد خود تصویر مراجعه شود. '+texts[1]
    t=(h.rolling(9).max()+l.rolling(9).min())/2;k=(h.rolling(26).max()+l.rolling(26).min())/2
    if len(c)>=26:
        texts[2]=f'آخرین پایانی {last:,.0f}، تنکنسن ۹ برابر {t.iloc[-1]:,.0f} و کیجونسن ۲۶ برابر {k.iloc[-1]:,.0f} است؛ قیمت نسبت به تنکنسن {"بالا" if last>t.iloc[-1] else "پایین یا برابر"} و نسبت به کیجونسن {"بالا" if last>k.iloc[-1] else "پایین یا برابر"} قرار دارد. '+texts[2]
    values=[]
    for n in [9,7,3]:
        if len(c)>=n:values.append(f'{n} جلسه: {(h.iloc[-n:].max()+l.iloc[-n:].min())/2:,.0f}')
    texts[3]='مقادیر آخرین پنجره کامل تنکنسن: '+'؛ '.join(values)+'. '+texts[3]
    texts[4]=f'آخرین ردیف ورودی {df.index[-1]} با سقف {h.iloc[-1]:,.0f}، کف {l.iloc[-1]:,.0f} و پایانی {last:,.0f} است. '+texts[4]
    mas=[f'{n} جلسه: {c.iloc[-n:].mean():,.0f}' for n in [20,50,200] if len(c)>=n]
    texts[5]='میانگین‌های ساده آخرین داده: '+'؛ '.join(mas)+'. '+texts[5]
    try:
        from ichimoku_dashboard import describe
        texts.extend(describe(df))
    except Exception as exc:
        texts.extend(['داشبورد قابل محاسبه نیست: '+str(exc)]*2)
    return texts

def make_reports(images, texts, ticker, target):
    from docx import Document
    from docx.shared import Inches, Pt
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    target=Path(target);target.parent.mkdir(parents=True,exist_ok=True)
    doc=Document();sec=doc.sections[0];sec.page_width=Inches(8.27);sec.page_height=Inches(11.69)
    sec.top_margin=Inches(.85);sec.bottom_margin=Inches(.65);sec.left_margin=sec.right_margin=Inches(.55)
    sec.header_distance=Inches(.25)
    font='B Nazanin'  # B Zar unavailable in this build; installed Persian fallback.
    def format_p(p,text,size=14,bold=False,color=None):
        from docx.shared import RGBColor
        p.alignment=2
        p._p.get_or_add_pPr().find(qn('w:jc')).set(qn('w:val'),'start')
        p.paragraph_format.space_after=Pt(8)
        p.paragraph_format.line_spacing=1.15
        bidi=OxmlElement('w:bidi');bidi.set(qn('w:val'),'1')
        p._p.get_or_add_pPr().insert_element_before(bidi,'w:spacing','w:ind','w:jc')
        text=text.translate(str.maketrans('ي ك0123456789','ی ک۰۱۲۳۴۵۶۷۸۹'))
        r=p.add_run(text);r.font.name=font;r.font.size=Pt(size);r.bold=bold
        rp=r._element.get_or_add_rPr()
        for attr in ['ascii','hAnsi','cs','eastAsia']:rp.rFonts.set(qn('w:'+attr),font)
        rtl=OxmlElement('w:rtl');rp.append(rtl)
        sz=OxmlElement('w:szCs');sz.set(qn('w:val'),str(size*2));rp.append(sz)
        if bold:
            b=OxmlElement('w:bCs');rp.append(b)
        if color:r.font.color.rgb=RGBColor.from_string(color)
        return p
    def para(text,size=14,bold=False):
        return format_p(doc.add_paragraph(),text,size,bold)
    format_p(sec.header.paragraphs[0],'این پروژه متعلق به آکادمی ترید سمیر است',14,True,'A0A0A0')
    format_p(sec.footer.paragraphs[0],'آکادمی ترید سمیر | گزارش تحلیلی و آموزشی',14,False,'808080')
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for i,((suffix,title),image,text) in enumerate(zip(ORDER,images,texts)):
            if i:doc.add_page_break()
            para(f'گزارش تحلیلی نماد {ticker}',18,True)
            heading=para(f'{i+1}. {title}',16,True)
            heading.paragraph_format.keep_with_next=True
            if image is not None:
                im=Image.open(image).convert('RGB');png=tmp/f'{i}.png';im.save(png)
                width=min(7.1,7.5*im.width/im.height)
                p=doc.add_paragraph();p.alignment=2;p.add_run().add_picture(str(png),width=Inches(width))
            else:para('تصویر تازه این بخش تولید نشده است؛ تصویر اجرای قبلی جایگزین نشده است.')
            para('تحلیل و تفسیر نمودار',14,True).paragraph_format.keep_with_next=True
            for block in text.split('\n\n'):para(block)
            para('گزارش توصیفی و سناریومحور است؛ توصیه معامله نیست. واحد قیمت همان ورودی است؛ تازگی و تعدیل مستقل تأیید نشده‌اند.',14)
        out=target.with_name(target.stem+'_08_Report.docx');doc.save(out)
        exe=shutil.which('soffice') or shutil.which('libreoffice')
        if not exe:
            for root in [os.environ.get('PROGRAMFILES',''),os.environ.get('PROGRAMFILES(X86)','')]:
                p=Path(root)/'LibreOffice/program/soffice.exe'
                if p.is_file():exe=str(p);break
        pdf=tmp/(out.stem+'.pdf')
        if exe:
            subprocess.run([exe,'-env:UserInstallation='+ (tmp/'profile').as_uri(),'--headless','--convert-to','pdf','--outdir',str(tmp),str(out.resolve())],check=True,timeout=120,capture_output=True)
        elif os.name=='nt':
            # Use installed desktop Word without requiring a new Python library.
            # Paths are environment variables, not interpolated PowerShell code.
            env=os.environ.copy()
            env['SAT_REPORT_DOCX']=str(out.resolve())
            env['SAT_REPORT_PDF']=str(pdf.resolve())
            script='''
$ErrorActionPreference = 'Stop'
$word = $null
$document = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $document = $word.Documents.Open($env:SAT_REPORT_DOCX, $false, $true)
    $document.ExportAsFixedFormat($env:SAT_REPORT_PDF, 17)
} finally {
    if ($null -ne $document) { $document.Close(0) }
    if ($null -ne $word) { $word.Quit() }
}
'''
            result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],env=env,capture_output=True,timeout=120)
            if result.returncode or not pdf.is_file():
                raise RuntimeError('Word ذخیره شد؛ تبدیل PDF با Microsoft Word ناموفق بود. برای PDF، LibreOffice یا نسخه دسکتاپ Microsoft Word باید نصب و آماده استفاده باشد. سایر خروجی‌ها حفظ شده‌اند.')
        else:
            raise RuntimeError('Word ذخیره شد؛ برای PDF نصب LibreOffice لازم است. سایر خروجی‌ها حفظ شده‌اند.')
        if not pdf.is_file():raise RuntimeError('تبدیل PDF خروجی نداد')
        dest=out.with_suffix('.pdf');shutil.copyfile(pdf,dest)
    return out,dest

def export_reports(df,ticker,target,before):
    target=Path(target);images=[]
    for suffix,_ in ORDER:
        candidates=[target.with_name(target.stem+'_'+suffix+ext) for ext in ['.png','.jpg','.jpeg','.webp']]
        image=next((p for p in candidates if p.exists() and (p.stat().st_mtime_ns,p.stat().st_size)!=before.get(str(p))),None)
        images.append(image)
    return make_reports(images,analysis(df),str(ticker),target)
