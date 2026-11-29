from pathlib import Path
import math
import pandas as pd
import xlsxwriter

def series(rows,period,lag):
    values=[]
    for i in range(len(rows)+2*lag):
        window=rows[max(0,i-period+1):i+1]
        values.append((max(x['high'] for x in window)+min(x['low'] for x in window))/2 if i>=period-1 and window else None)
    shifted=[values[i-lag] if i>=lag else None for i in range(len(values))]
    states=[]
    for i in range(len(values)):
        status=''
        if i and all(v is not None for v in (values[i],values[i-1],shifted[i],shifted[i-1])):
            a=(values[i]>values[i-1])-(values[i]<values[i-1])
            b=(shifted[i]>shifted[i-1])-(shifted[i]<shifted[i-1])
            status=states[-1] if not a or not b else ('همگرایی ' if a==b else 'واگرایی ')+('صعودی' if a>0 else 'نزولی')
        states.append(status)
    return values,shifted,states



def export_combined(df, ticker, target):
    target=Path(target)
    required=['Adj High','Adj Low','Adj Close']
    if not set(required).issubset(df.columns):
        raise ValueError('ستون‌های تعدیل‌شده برای اکسل موجود نیست؛ CSV حفظ شد')
    prices=df[required].apply(pd.to_numeric,errors='coerce')
    if prices.isna().any().any() or not all(math.isfinite(float(v)) for v in prices.to_numpy().flat):
        raise ValueError('قیمت نامعتبر در سابقه؛ CSV حفظ شد')
    dates=[str(v) for v in df.index]
    rows=[dict(date=d,high=float(h),low=float(l),close=float(c)) for d,(h,l,c) in zip(dates,prices.to_numpy())]
    data=df.reset_index()
    close=prices['Adj Close']; changes=close.pct_change(fill_method=None)*100
    company=str(df['Name'].iloc[-1]) if 'Name' in df else ticker
    metrics=[('نماد',ticker),('شرکت',company),('تعداد جلسات',len(df)),('اولین تاریخ',dates[0]),('آخرین تاریخ',dates[-1]),
        ('اولین قیمت پایانی تعدیل‌شده',float(close.iloc[0])),('آخرین قیمت پایانی تعدیل‌شده',float(close.iloc[-1])),
        ('کمترین قیمت پایانی',float(close.min())),('بیشترین قیمت پایانی',float(close.max())),('میانگین قیمت پایانی',float(close.mean())),
        ('بازده کل درصد',float((close.iloc[-1]/close.iloc[0]-1)*100) if close.iloc[0] else None),
        ('میانگین بازده روزانه درصد',float(changes.mean())),('انحراف معیار روزانه درصد',float(changes.std())),
        ('حجم کل',float(df['Volume'].sum()) if 'Volume' in df else None),('بیشترین حجم روزانه',float(df['Volume'].max()) if 'Volume' in df else None)]
    import re
    safe=re.sub(r'[\[\]:*?/\\\\]', '_',str(ticker))[:22]
    temp=target.with_suffix('.pending.xlsx')
    try:
        with xlsxwriter.Workbook(str(temp),{'strings_to_formulas':False,'strings_to_urls':False}) as w:
            header=w.add_format({'bold':True,'bg_color':'#DDEBF7'})
            def cell(s,r,c,v):
                if pd.isna(v):return
                if isinstance(v,(float,int)):
                    if math.isfinite(v):s.write_number(r,c,v)
                else:s.write_string(r,c,str(v))
            summary=w.add_worksheet('Summary');summary.right_to_left();summary.set_column(0,14,22)
            for c,(k,v) in enumerate(metrics):summary.write(0,c,k,header);cell(summary,1,c,v)
            stat=w.add_worksheet('Statistics');stat.right_to_left();stat.set_column(0,3,28)
            stat.write_row(0,0,['نماد','شرکت','شاخص','مقدار'],header)
            for r,(k,v) in enumerate(metrics,1):
                stat.write_row(r,0,[ticker,company,k]);cell(stat,r,3,v)
            ds=w.add_worksheet('Data - '+safe);ds.right_to_left();ds.freeze_panes(1,1);ds.set_column(0,len(data.columns)-1,18)
            ds.write_row(0,0,[str(c) for c in data.columns],header)
            for r,record in enumerate(data.itertuples(index=False,name=None),1):
                for c,v in enumerate(record):cell(ds,r,c,v)
            ds.autofilter(0,0,len(data),len(data.columns)-1)
            cs=w.add_worksheet('Chart - '+safe);cs.right_to_left();cs.write_row(0,0,['تاریخ','قیمت پایانی تعدیل‌شده'],header)
            for r,(d,v) in enumerate(zip(dates,close),1):cs.write_string(r,0,d);cs.write_number(r,1,float(v))
            chart=w.add_chart({'type':'line'})
            chart.add_series({'name':ticker,'categories':[cs.name,1,0,len(df),0],'values':[cs.name,1,1,len(df),1]})
            chart.set_title({'name':'تاریخچه قیمت تعدیل‌شده ـ '+ticker});cs.insert_chart('D2',chart,{'x_scale':1.8,'y_scale':1.5})
            add_tenkan(w,rows,target)
            from chart_exports import add_ichimoku
            add_ichimoku(w,cs,rows,target)
            w.get_worksheet_by_name('راهنما').write(10,0,'تمام محاسبات قیمت بر مبنای High/Low/Close تعدیل‌شده است؛ CSV شامل تمام ستون‌های اصلی است.')
        temp.replace(target)
        # Image failures must never delete the successfully generated workbook.
        warning=target.with_suffix('.images_warning.txt')
        try:
            from chart_exports import export_jpg
            export_jpg(rows,ticker,target)
            from combined_export import export_combined_image
            export_combined_image(df,ticker,target)
            if warning.exists():warning.unlink()
        except Exception as exc:
            warning.write_text('اکسل حفظ شد؛ خروجی تصاویر کامل نشد: '+str(exc),encoding='utf-8')
        # Independent fifth export: even a failure of an older image cannot suppress it.
        neely_warning=target.with_suffix('.neely_warning.txt')
        try:
            from neely_export import export_neely_image
            export_neely_image(df,ticker,target)
            if neely_warning.exists():neely_warning.unlink()
        except Exception as exc:
            neely_warning.write_text('خروجی‌های قبلی حفظ شدند؛ تصویر پنجم ساخته نشد: '+str(exc),encoding='utf-8')
        # Additive daily CSV and image: failures never remove prior outputs.
        cash_warning=target.with_suffix('.cash_targets_warning.txt')
        try:
            from cash_targets_export import export_cash_targets
            export_cash_targets(df,ticker,target)
            if cash_warning.exists():cash_warning.unlink()
        except Exception as exc:
            cash_warning.write_text('خروجی‌های قبلی حفظ شدند؛ خروجی کش‌دیتا/اهداف کامل نشد: '+str(exc),encoding='utf-8')
    finally:
        if temp.exists():temp.unlink()


def add_tenkan(w, rows, out):
    s=w.add_worksheet('Data'); s.right_to_left(); s.freeze_panes(1,1)
    s.set_column('A:A',12); s.set_column('B:D',11)
    s.set_column('E:F',13); s.set_column('G:G',18)
    s.set_column('H:I',13); s.set_column('J:J',18)
    s.set_column('K:L',13); s.set_column('M:M',18)
    s.set_zoom(85)
    s.set_landscape(); s.fit_to_pages(1,0)
    header=w.add_format({'text_wrap':True,'bold':True})
    s.set_row(0,34)
    cap=max(5000,len(rows)+1016)
    headers=['تاریخ','High','Low','Close','تنکنسن ۹جلسه‌ای','تنکنسن ۸ جلسه قبل','وضعیت ۹جلسه‌ای','تنکنسن ۷جلسه‌ای','تنکنسن ۶ جلسه قبل','وضعیت ۷جلسه‌ای','تنکنسن سه روزه','تنکنسن ۲ جلسه قبل','وضعیت ۳جلسه‌ای']
    s.add_table(0,0,cap,12,{'name':'Prices','columns':[{'header':h,'header_format':header} for h in headers]})
    num=w.add_format({'num_format':'#,##0.##'})
    for i,row in enumerate(rows,1):
        s.write_string(i,0,row['date'])
        for c,k in enumerate(['high','low','close'],1): s.write_number(i,c,row[k],num)
    end=f'COUNT($B$2:$B${cap+1})+1'
    def cached(values,r):
        return values[r-2] if r-2<len(values) and values[r-2] is not None else ''
    collections=[]
    for period,lag,col,shift,status,idx in [(9,8,'E','F','G',4),(7,6,'H','I','J',7),(3,2,'K','L','M',10)]:
        tv,lv,states=series(rows,period,lag)
        collections.append((period,lag,col,shift,tv,lv))
        for r in range(period+1,cap+2):
            s.write_formula(r-1,idx,f'=IF(AND(ROW()<={end}+{lag},COUNT(B{r-period+1}:B{r})>0),(MAX(B{r-period+1}:B{r})+MIN(C{r-period+1}:C{r}))/2,"")',num,cached(tv,r))
            if r>=period+lag+1:
                s.write_formula(r-1,idx+1,f'=IF(ISNUMBER({col}{r-lag}),{col}{r-lag},"")',num,cached(lv,r))
            if r>=period+lag+2:
                p=r-1
                s.write_formula(r-1,idx+2,f'=IF(COUNT({col}{p}:{shift}{r})<4,"",IF(OR({col}{r}={col}{p},{shift}{r}={shift}{p}),{status}{p},IF({col}{r}>{col}{p},IF({shift}{r}>{shift}{p},"همگرایی صعودی","واگرایی صعودی"),IF({shift}{r}<{shift}{p},"همگرایی نزولی","واگرایی نزولی"))))',None,cached(states,r))
        for c,start in [(col,period+2),(shift,period+lag+2)]:
            for op,color,mark in [('>','#008000','▲'),('<','#D00000','▼'),('=','#B58A00','●')]:
                fmt=w.add_format({'font_color':color,'num_format':f'#,##0.## "{mark}"'})
                s.conditional_format(f'{c}{start}:{c}{cap+1}',{'type':'formula','criteria':f'=AND(ISNUMBER({c}{start}),ISNUMBER({c}{start-1}),{c}{start}{op}{c}{start-1})','format':fmt})
        r=period+lag+2;p=r-1
        s.conditional_format(f'{status}{r}:{status}{cap+1}',{'type':'formula','criteria':f'=AND(COUNT({col}{p}:{shift}{r})=4,OR({col}{r}={col}{p},{shift}{r}={shift}{p}))','format':w.add_format({'font_color':'#B58A00'}),'stop_if_true':True})
        for word,color in [('صعودی','#008000'),('نزولی','#D00000')]:
            s.conditional_format(f'{status}{r}:{status}{cap+1}',{'type':'formula','criteria':f'=ISNUMBER(SEARCH("{word}",{status}{r}))','format':w.add_format({'font_color':color})})
    guide=w.add_worksheet('راهنما'); guide.right_to_left(); guide.set_column('A:A',115)
    notes=['نمودار:۱۰۰ کندل واقعی آخر، به‌اضافه ادامه محاسباتی. داده تاریخی حذف نمی‌شود.', 'تنکنسن۹جلسه‌ای با انتقال۸جلسه؛ تنکنسن۷جلسه‌ای با انتقال۶جلسه؛ تنکنسن۳جلسه‌ای با انتقال۲جلسه.', 'هر دو سبز: همگرایی صعودی؛ هر دو قرمز: همگرایی نزولی.', 'فعلی سبز و انتقالی قرمز: واگرایی صعودی؛ برعکس: واگرایی نزولی.', 'اگر یکی یا هر دو زرد باشند، عین متن وضعیت قبلی با رنگ زرد تکرار می‌شود. قبل از نخستین وضعیت معتبر خالی است.', 'ادامه انتهایی با پنجره ناقص است، نه مقدار قطعی آینده؛ با ورود قیمت جدید تغییر می‌کند.', 'برای به‌روزرسانی، دادهٔ نماد را دوباره دریافت کنید؛ اکسل از سابقهٔ دریافتی بازسازی می‌شود.', 'ویرایش دستی خروجی در بازسازی حفظ نمی‌شود. خروجی را قبل از اجرا ببندید.', 'ورود دستی داده در ردیفهای خالی جدول نمودار را تا ظرفیت جدول پویا نگه می‌دارد. اجرای مجدد ظرفیت را افزایش می‌دهد.']
    for i,note in enumerate(notes):guide.write(i,0,note)
    # Hidden chart labels: real dates followed by numbered incomplete-window positions.
    s.set_column('O:O',14,None,{'hidden':True})
    labels=[r['date'] for r in rows]+[f'+{i}' for i in range(1,17)]
    for r in range(2,cap+2):
        s.write_formula(r-1,14,f'=IF(A{r}<>"",A{r},IF(ROW()<={end}+16,"+"&(ROW()-({end})),""))',None,cached(labels,r))
    count=f'COUNT(Data!$B$2:$B${cap+1})'
    start=f'MAX(2,{count}-98)'
    prefix="'"+out.name.replace("'","''")+"'!"
    for period,lag,col,shift,tv,lv in collections:
        first=max(0,len(rows)-100)
        chart=w.add_chart({'type':'line'})
        for name,c,color,label,values in [(f'Tenkan{period}',col,'red',f'تنکنسن {period}',tv),(f'LagSeries_{period}',shift,'blue',f'{lag} جلسه قبل',lv)]:
            # Each line ends at its own last numeric value. Never chart trailing "" formulas.
            tail=lag if c==col else 2*lag
            stop=f'{count}+{tail+1}'
            last=len(rows)+tail
            cat=f'ChartDates_{name}'
            w.define_name(cat,f'=INDEX(Data!$O:$O,{start}):INDEX(Data!$O:$O,{stop})')
            w.define_name(name,f'=INDEX(Data!${c}:${c},{start}):INDEX(Data!${c}:${c},{stop})')
            chart.add_series({'name':label,'values':'='+prefix+name,'values_data':values[first:last],'categories':'='+prefix+cat,'categories_data':labels[first:last],'line':{'color':color}})
        chart.show_hidden_data();chart.show_blanks_as('gap')
        chart.set_title({'name':f'تنکنسن {period} ـ ۱۰۰ کندل آخر و ادامه محاسباتی'})
        chart.set_x_axis({'name':'تاریخ / ادامه محاسباتی','num_font':{'rotation':-45}})
        cs=w.add_chartsheet(f'نمودار {period}');cs.set_chart(chart)


# Additive wrapper: original exporter and all its source lines remain unchanged.
_export_combined_before_equilibrium = export_combined

def export_combined(df, ticker, target):
    result = _export_combined_before_equilibrium(df, ticker, target)
    warning = Path(target).with_suffix('.equilibrium_warning.txt')
    try:
        from equilibrium_export import export_equilibrium
        export_equilibrium(df, ticker, target)
        if warning.exists():
            warning.unlink()
    except Exception as exc:
        warning.write_text('خروجی‌های قبلی حفظ شدند؛ نمودار تعادل آماری ساخته نشد: '+str(exc), encoding='utf-8')
    return result


# v0.2.8 additive report wrapper; the complete v0.2.7 source above is retained.
_export_combined_before_reports = export_combined

def export_combined(df, ticker, target):
    target = Path(target)
    before = {str(p): (p.stat().st_mtime_ns, p.stat().st_size)
              for p in target.parent.glob(target.stem+'_*') if p.is_file()}
    result = _export_combined_before_reports(df, ticker, target)
    warning = target.with_suffix('.report_warning.txt')
    try:
        # Only prior reports are replaced; original outputs are never removed.
        for ext in ('.docx', '.pdf'):
            old = target.with_name(target.stem+'_08_Report'+ext)
            if old.exists(): old.unlink()
        from ichimoku_dashboard import export_dashboards
        dashboard_warning = target.with_suffix('.dashboard_warning.txt')
        try:
            export_dashboards(df, ticker, target)
            if dashboard_warning.exists(): dashboard_warning.unlink()
        except Exception as exc:
            dashboard_warning.write_text('داشبوردهای جدید ساخته نشدند؛ خروجی‌های قبلی حفظ شدند: '+str(exc), encoding='utf-8')
        # KALA25 produces only the integrated Word/PDF report.
        if warning.exists(): warning.unlink()
    except Exception as exc:
        warning.write_text('خروجی‌های قبلی حفظ شدند؛ گزارش کامل ساخته نشد: '+str(exc), encoding='utf-8')
    return result
