import xlsxwriter,pandas as pd,numpy as np
from market_data import jal,minutes
from market_view import COL,NAVY

def sheets(book,fs,symbol,path):
    def style(bg,fg='white',bold=True):return book.add_format(dict(bg_color=bg,font_color=fg,bold=bold,font_name='Tahoma',align='center',valign='vcenter',num_format='#,##0.####'))
    head=style(NAVY);light=style('#EAF3FA',NAVY,False);green=style('#DDF7EC','#007354');red=style('#FFE7E7','#B82249');none=style('#F4F7FA','#516C80',False)
    def status(v):return green if v>0 else red if v<0 else none
    keys=list(reversed(fs));s=book.add_worksheet('خلاصه');s.right_to_left();s.hide_gridlines(2);s.freeze_panes(5,1);s.set_zoom(80);s.set_column(0,0,21);n=3*len(keys);s.set_column(1,n,15);s.set_row(0,32)
    s.merge_range(0,0,0,n,'نمای بازار   |   '+symbol,head)
    s.merge_range(1,0,1,n,'سبز: افزایش   •   قرمز: کاهش   •   خاکستری: بدون تغییر   |   زمان پایان کندل؛ خانه‌های نقطه‌چین فرضی‌اند.',light)
    s.merge_range(2,0,2,n,'جدیدترین روز در بالا   |   خانهٔ خالی یعنی در آن زمان کندلی ثبت نشده است. زمان روزانه بدون ساعت نمایش داده می‌شود.',light)
    s.write(3,0,'جلسه',head)
    headers=[style(COL.get(t,NAVY)) for t in keys]
    for j,t in enumerate(keys):s.merge_range(3,3*j+1,3,3*j+3,t,headers[j])
    s.write(4,0,'تاریخ شمسی',head)
    s.insert_image(3,n+2,str(path),dict(x_scale=.26,y_scale=.26,object_position=3))
    ix={};timings=set()
    for j,t in enumerate(keys):
        d=fs[t];daily=minutes(t)>=1440;h=headers[j];c=3*j+1
        s.write_row(4,c,['پایان','اختلاف','بسته'],h)
        a=book.add_worksheet(t);a.right_to_left();a.hide_gridlines(2);a.freeze_panes(4,3);a.set_zoom(85);a.set_column(0,13,16);a.set_row(0,32);a.merge_range(0,0,0,13,symbol+'   |   '+t,h);a.merge_range(1,0,1,13,('محاسبات روزانه از کندل ۵۲ نمایش داده می‌شوند.' if t=='1D' else 'محاسبات از کندل نودم نمایش داده می‌شوند.'),light);a.merge_range(2,0,2,13,'رنگ ستون اختلاف مربوط به تغییر در همان بازه است، نه تغییر قیمت.',light)
        a.write_row(3,0,['تاریخ شمسی','شروع','پایان','باز','بیشینه','کمینه','بسته','حجم','کیجون','کوالیتی','اختلاف','تغییر','وضعیت','تاریخ میلادی'],head)
        ix[t]={}
        for i,r in enumerate(d.itertuples(index=False)):
            row=i+4;date=jal(r.stamp);start='—' if daily else r.stamp.strftime('%H:%M:%S');end='—' if daily else r.end.strftime('%H:%M:%S');v=getattr(r,'V',None);v=None if pd.isna(v) else v
            a.write_row(row,0,[date,start,end,r.O,r.H,r.L,r.C,v],light if i%2==0 else none)
            a.write(row,13,r.stamp.date().isoformat(),light);key=(r.stamp.date(),end);timings.add(key);ix[t][key]=(i,r)
            first=51 if t=='1D' else 89
            if i<first:a.write(row,12,'سابقه',none);continue
            ch=r.change;f=status(ch);x=row+1
            def mid(k):return f'(MAX(E{k-25}:E{k})+MIN(F{k-25}:F{k}))/2'
            a.write_formula(row,8,'='+mid(x),light,r.K)
            a.write_formula(row,9,'='+mid(x-25),light,r.Q)
            a.write_formula(row,10,f'=I{x}-J{x}',f,r.delta)
            prior=f'K{x-1}' if i>first else f'({mid(x-1)}-{mid(x-26)})'
            a.write_formula(row,11,f'=K{x}-{prior}',f,ch)
            a.write_formula(row,12,f'=IF(L{x}>0,"افزایش",IF(L{x}<0,"کاهش","ثابت"))',f,'افزایش' if ch>0 else 'کاهش' if ch<0 else 'ثابت')
        a.autofilter(3,0,len(d)+3,13);a.set_landscape();a.fit_to_pages(1,0)
    for row,k in enumerate(sorted(timings,key=lambda k:(-k[0].toordinal(),k[1])),5):
        s.write(row,0,jal(pd.Timestamp(k[0])),light)
        for j,t in enumerate(keys):
            if k not in ix[t]:continue
            i,r=ix[t][k];c=3*j+1;ready=i>=(51 if t=='1D' else 89);f=status(r.change) if ready else none
            s.write(row,c,k[1],f)
            if ready:s.write_formula(row,c+1,f"='{t}'!K{i+5}",f,r.delta)
            else:s.write(row,c+1,'سابقه',f)
            s.write_formula(row,c+2,f"='{t}'!G{i+5}",f,r.C)
    events,proj=next(iter(fs.values())).attrs.get('market_cross',([],{}))
    w=book.add_worksheet('کراس‌ها');w.right_to_left();w.freeze_panes(2,1);w.set_column(0,max(5,len(proj)),22);w.set_column(1,1,32)
    yellow=style('#FFED85',NAVY);w.merge_range(0,0,0,max(5,len(proj)),'زرد: اولین خانه پس از کراس | زمان و مقدار تقاطع روی خط تقریبی است. خانه‌های ۱ تا ۲۵ فرضی‌اند.',head)
    w.write_row(1,0,['خانه',*proj],head)
    hits={(h,t) for _,_,a,b,v,h in events if h for t in (a,b)}
    if proj:
        for h in range(26):
            w.write(h+2,0,h,head)
            for j,(t,values) in enumerate(proj.items(),1):w.write(h+2,j,values[h],yellow if (h,t) in hits else light)
    w.write_row(29,0,['بخش','زمان یا شماره خانه تقریبی','خط اول','خط دوم','مقدار تقاطع','خانه مشخص‌شده'],head)
    for i,event in enumerate(sorted(events,key=lambda e:(bool(e[-1]),e[1])),30):
        for j,v in enumerate(event):w.write(i,j,v,yellow if j==4 else light)
    s.set_landscape();s.fit_to_pages(1,0);s.print_area(0,0,len(timings)+4,n)

def standalone(root,fs,symbol):
    with xlsxwriter.Workbook(str(root/'report.xlsx'),{'constant_memory':True,'strings_to_formulas':False,'strings_to_urls':False}) as book:sheets(book,fs,symbol,root/'market.png')
