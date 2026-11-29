"""Additive Ichimoku and JPG exports. Existing price/tenkan sheets are read only."""
from pathlib import Path
import numpy as np


def ichimoku(rows):
    import pandas as pd
    h=pd.Series([r['high'] for r in rows]); l=pd.Series([r['low'] for r in rows])
    mid=lambda p:(h.rolling(p).max()+l.rolling(p).min())/2
    n=len(rows); t=mid(9); k=mid(26)
    a=((t+k)/2).reindex(range(n+26)).shift(26)
    b=mid(52).reindex(range(n+26)).shift(26)
    ch=pd.Series([r['close'] for r in rows]).shift(-26)
    return t,k,a,b,ch


def add_ichimoku(w,cs,rows,target):
    from xlsxwriter.utility import xl_col_to_name
    from math import isfinite
    n=len(rows); cap=max(5000,n+1016)
    s=w.add_worksheet('Ichimoku'); s.right_to_left()
    s.write_row(0,0,['تاریخ / ادامه','تنکنسن ۹','کیجونسن ۲۶','سنکو A','سنکو B','چیکو','پایه ابر','ابر صعودی','ابر نزولی','Close'])
    t,k,a,b,ch=ichimoku(rows)
    count=f'COUNT(Data!$B$2:$B${cap+1})'
    vals=[t,k,a,b,ch]
    cached_series=[[],[],[],[],[],[],[],[],[],[]]
    for i in range(cap):
        r=i+2; dr=r-26
        s.write_formula(i+1,0,f'=IF(Data!A{r}<>"",Data!A{r},IF(ROW()<={count}+27,"+"&(ROW()-{count}-1),""))',None,rows[i]['date'] if i<n else (f'+{i-n+1}' if i<n+26 else ''))
        formulas=[f'IF(AND(ROW()>=10,ROW()<={count}+1),(MAX(Data!B{r-8}:B{r})+MIN(Data!C{r-8}:C{r}))/2,NA())' if r>=10 else 'NA()',
                  f'IF(AND(ROW()>=27,ROW()<={count}+1),(MAX(Data!B{r-25}:B{r})+MIN(Data!C{r-25}:C{r}))/2,NA())' if r>=27 else 'NA()',
                  f'IFERROR((B{dr}+C{dr})/2,NA())' if dr>=2 else 'NA()',
                  f'IF(ROW()<={count}+27,(MAX(Data!B{dr-51}:B{dr})+MIN(Data!C{dr-51}:C{dr}))/2,NA())' if dr>=53 else 'NA()',
                  f'IF(ROW()+26<={count}+1,Data!D{r+26},NA())']
        cached_series[0].append(rows[i]['date'] if i<n else f'+{i-n+1}')
        for c,(f,v) in enumerate(zip(formulas,vals),1):
            cache=float(v.iloc[i]) if i<len(v) and isfinite(v.iloc[i]) else '#N/A'
            cached_series[c].append(cache)
            s.write_formula(i+1,c,'='+f,None,cache)
        av=float(a.iloc[i]) if i<len(a) else float('nan'); bv=float(b.iloc[i]) if i<len(b) else float('nan')
        good=isfinite(av) and isfinite(bv)
        for c,f,v in [(6,f'IFERROR(MIN(D{r},E{r}),0)',min(av,bv) if good else 0),
                      (7,f'IFERROR(MAX(D{r}-E{r},0),0)',max(av-bv,0) if good else 0),
                      (8,f'IFERROR(MAX(E{r}-D{r},0),0)',max(bv-av,0) if good else 0),
                      (9,f'IF(ROW()<={count}+1,Data!D{r},NA())',rows[i]['close'] if i<n else '#N/A')]:
            cached_series[c].append(v)
            s.write_formula(i+1,c,'='+f,None,v)
    prefix="'"+Path(target).name.replace("'","''")+"'!"
    # Workbook-scoped names avoid fixed ranges when Data gains rows.
    for c in range(10):
        letter=xl_col_to_name(c)
        w.define_name('Ichi_'+letter,f'=INDEX(Ichimoku!${letter}:${letter},MAX(2,{count}-698)):INDEX(Ichimoku!${letter}:${letter},MIN({cap+1},{count}+27))')
    first=max(0,n-700); last=n+26
    def ser(c,name,color=None):
        letter=xl_col_to_name(c)
        d={'name':name,'categories':'='+prefix+'Ichi_A','values':'='+prefix+'Ichi_'+letter,
           'categories_data':cached_series[0][first:last],'values_data':cached_series[c][first:last]}
        if color:d['line']={'color':color,'width':1.2}
        return d
    chart=w.add_chart({'type':'area','subtype':'stacked'})
    base=ser(6,'پایه');base.update({'fill':{'none':True},'line':{'none':True}});chart.add_series(base)
    for c,label,color in [(7,'ابر صعودی','#C6EFCE'),(8,'ابر نزولی','#FFC7CE')]:
        d=ser(c,label);d.update({'fill':{'color':color},'line':{'none':True}});chart.add_series(d)
    lines=w.add_chart({'type':'line'})
    for c,label,color in [(9,'قیمت پایانی','#404040'),(1,'تنکنسن','#FF0000'),(2,'کیجونسن','#0000FF'),(3,'سنکو A','#66AA77'),(4,'سنکو B','#CC8888'),(5,'چیکو','#8064A2')]:lines.add_series(ser(c,label,color))
    chart.combine(lines);chart.show_hidden_data();chart.set_title({'name':'ایچیموکو — ۷۰۰ کندل آخر + انتقال ۲۶ جلسه'})
    chart.set_size({'width':864,'height':480});chart.set_legend({'position':'bottom','delete_series':[0]})
    cs.insert_chart('D26',chart)
    s.hide()


def export_jpg(rows,ticker,target):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import arabic_reshaper
    from bidi.algorithm import get_display
    from combined_excel import series
    from openpyxl import load_workbook
    from matplotlib import font_manager
    # Shape each line once; use the bundled Persian font on every machine.
    def fa(text):
        return '\n'.join(get_display(arabic_reshaper.reshape(line),base_dir='R')
                         if any('\u0600'<=c<='\u06ff' for c in line) else line
                         for line in str(text).split('\n'))
    font_path=Path(__file__).resolve().parent/'fonts'/'Vazir.ttf'
    font_manager.fontManager.addfont(str(font_path))
    plt.rcParams['font.family']=[font_manager.FontProperties(fname=str(font_path)).get_name(),'DejaVu Sans']
    target=Path(target); n=len(rows)
    def save(fig,suffix):
        p=target.with_name(target.stem+'_'+suffix+'.jpg')
        temp=p.with_suffix('.pending.jpg')
        try:fig.savefig(temp,dpi=160,bbox_inches='tight',facecolor='white');temp.replace(p)
        finally:
            plt.close(fig)
            if temp.exists():temp.unlink()
    def dates(ax,start,stop):
        ticks=np.unique(np.linspace(start,max(start,stop-1),min(9,stop-start),dtype=int))
        ax.set_xticks(ticks);ax.set_xticklabels([rows[i]['date'] if i<n else f'+{i-n+1}' for i in ticks],rotation=25,fontsize=8);ax.grid(alpha=.2)
    close=np.array([r['close'] for r in rows]);t,k,a,b,ch=ichimoku(rows)
    fig,axes=plt.subplots(2,1,figsize=(16,10))
    axes[0].plot(close,lw=1);axes[0].set_title(fa('تاریخچه قیمت — '+ticker));dates(axes[0],0,n)
    ax=axes[1]; start=max(0,n-700); x=np.arange(start,n+26)
    ax.fill_between(x,a.iloc[start:].to_numpy(),b.iloc[start:].to_numpy(),where=(a.iloc[start:]>=b.iloc[start:]).to_numpy(),color='#C6EFCE',interpolate=True)
    ax.fill_between(x,a.iloc[start:].to_numpy(),b.iloc[start:].to_numpy(),where=(a.iloc[start:]<b.iloc[start:]).to_numpy(),color='#FFC7CE',interpolate=True)
    for values,color,label in [(close,'#404040','قیمت'),(t,'red','تنکنسن'),(k,'blue','کیجونسن'),(a,'#66AA77','سنکو A'),(b,'#CC8888','سنکو B'),(ch,'#8064A2','چیکو')]:
        ax.plot(np.arange(start,len(values)),np.asarray(values)[start:],color=color,lw=.9,label=fa(label))
    ax.legend(ncol=6,fontsize=8);ax.set_title(fa('ایچیموکو — ۷۰۰ کندل آخر + انتقال ۲۶ جلسه؛ نه پیش‌بینی قیمت'));dates(ax,start,n+26)
    fig.tight_layout();save(fig,'01_Chart')
    # Read the actual cached cells: do not recompute or change the existing formulas.
    wb=load_workbook(target,data_only=True,read_only=True)
    try:
        sheet=wb['Data']; first=max(2,n-18)
        data=list(sheet.iter_rows(min_row=first,max_row=n+18,max_col=13,values_only=True))
        previous=next(sheet.iter_rows(min_row=max(2,first-1),max_row=max(2,first-1),max_col=13,values_only=True))
        headers=[c.value for c in next(sheet.iter_rows(max_row=1,max_col=13))]
    finally:wb.close()
    text=[]
    for idx,row in enumerate(data,first):
        line=[]
        for c,v in enumerate(row):
            if c==0 and not v:v=f'+{idx-n-1} (ادامه)' if idx<=n+18 else ''
            if v is None:v=''
            elif isinstance(v,(int,float)):v=format(v,',.2f').rstrip('0').rstrip('.')
            if c in (4,5,7,8,10,11) and isinstance(row[c],(int,float)):
                prev=data[idx-first-1] if idx>first else previous
                if isinstance(prev[c],(int,float)):
                    v+=' '+('▲' if row[c]>prev[c] else '▼' if row[c]<prev[c] else '●')
            line.append(fa(v))
        text.append(line[::-1])
    fig,ax=plt.subplots(figsize=(23,13));ax.axis('off')
    table=ax.table(cellText=text,colLabels=[fa(h.replace(' ','\n',1)) for h in headers[::-1]],loc='center',cellLoc='center',bbox=[0,0,1,.94])
    table.auto_set_font_size(False);table.set_fontsize(8);table.scale(1,1.65)
    for (r,c),cell in table.get_celld().items():
        cell.set_edgecolor('#CCD5DD')
        if r==0:cell.set_facecolor('#DDEBF7');cell.set_height(.065)
        elif first+r-1>n+1:cell.set_facecolor('#FFF4DB')
        elif r%2==0:cell.set_facecolor('#F3F6FA')
        if r>0:
            original_col=12-c; row=data[r-1]; prev=data[r-2] if r>1 else previous
            v=row[original_col]; pv=prev[original_col]
            if original_col in (4,5,7,8,10,11) and isinstance(v,(int,float)) and isinstance(pv,(int,float)):
                cell.get_text().set_color('#008000' if v>pv else '#D00000' if v<pv else '#B58A00')
            elif original_col in (6,9,12) and v:
                cols=(original_col-2,original_col-1)
                flat=any(isinstance(row[j],(int,float)) and row[j]==prev[j] for j in cols)
                cell.get_text().set_color('#B58A00' if flat else '#008000' if 'صعودی' in str(v) else '#D00000')
    ax.set_title(fa(ticker+' — آخرین داده‌ها و ۱۷ ردیف بعد؛ ادامهٔ محاسباتی، نه قیمت قطعی آینده'),fontsize=15,pad=25)
    save(fig,'02_Data')
    fig,axes=plt.subplots(3,1,figsize=(16,13))
    for ax,(period,lag) in zip(axes,[(9,8),(7,6),(3,2)]):
        tv,lv,_=series(rows,period,lag);start=max(0,n-100)
        for v,tail,color,label in [(tv,lag,'red',f'تنکنسن {period}'),(lv,2*lag,'blue',f'{lag} جلسه قبل')]:
            ax.plot(np.arange(start,n+tail),[np.nan if z is None else z for z in v[start:n+tail]],color=color,lw=1,label=fa(label))
        ax.axvline(n-1,color='gray',ls=':',lw=1);ax.legend();ax.set_title(fa(f'نمودار {period} — ۱۰۰ کندل آخر و ادامه محاسباتی'));dates(ax,start,n+2*lag)
    fig.tight_layout();save(fig,'03_Tenkan_9_7_3')
