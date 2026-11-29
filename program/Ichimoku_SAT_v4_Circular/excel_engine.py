import csv, io, zipfile
import xlsxwriter
from pathlib import Path
NAMES={'5minute':'۵ دقیقه','15minute':'۱۵ دقیقه','30minute':'۳۰ دقیقه','60minute':'یک ساعته','1day':'روزانه'}
def export_excel(datasets, selected, symbol, out, circle_images=None):
    selected_names=[NAMES[k] for k in selected]
    mem=io.BytesIO()
    with zipfile.ZipFile(mem,'w') as archive:
        for key, rows in datasets.items():
            buf=io.StringIO();csv.writer(buf).writerows(rows)
            archive.writestr('data-'+key+'.csv',buf.getvalue())
    mem.seek(0)
    z=zipfile.ZipFile(mem)
    w=xlsxwriter.Workbook(out);w.set_calc_mode('auto')
    base={'font_name':'Vazir','font_size':11,'align':'right','valign':'vcenter','reading_order':2}
    def fmt(**kw):return w.add_format(dict(base,**kw))
    normal=fmt(num_format='#,##0.##'); text=fmt();head=fmt(bold=True,bg_color='#16324F',font_color='white',text_wrap=True);title=fmt(bold=True,font_size=16,bg_color='#16324F',font_color='white');note=fmt(text_wrap=True,font_color='#334155');total=fmt(bold=True,bg_color='#DBEAFE',num_format='0',shrink=True)
    colors={1:'#65C78A',2:'#EF8585',3:'#C3CA78',4:'#EEAA79',5:'#E2E8F0'}
    cf={k:fmt(bg_color=v,num_format='#,##0.##') for k,v in colors.items()}
    labels={1:'صعودی',2:'نزولی',3:'ثابت صعودی',4:'ثابت نزولی',5:'خنثی'}
    dash=w.add_worksheet('Summary');s=w.add_worksheet('جزئیات');s.right_to_left();s.hide_gridlines(2);s.set_column('A:A',9,text);s.set_column('B:B',23,text);s.set_column('C:E',13,normal);s.set_column('F:F',3);s.set_column('G:G',9);s.set_column('H:H',23,text);s.set_column('I:K',13,normal);s.freeze_panes(7,0)
    s.merge_range('A1:K2',symbol+' | خلاصهٔ پویای اسپن بی و کیجون‌سن',title)
    s.merge_range('A3:K3','داده‌های جدید را فقط در ستون‌های A:G و بلافاصله بعد از آخرین دادهٔ واقعی وارد کنید؛ ستون‌های H و I فرمول دارند.',note);s.set_row(2,32)
    s.merge_range('A4:K4','ظرفیت آماده: ۱۰٬۰۰۰ ردیف جدید در هر تایم‌فریم. محاسبهٔ خودکار Excel باید روشن باشد. حذف یا جابه‌جایی ستون‌ها مجاز نیست.',note);s.set_row(3,32)
    s.merge_range('A5:K5','فرمول‌های ۵۲ و ۲۶ ردیفی بدون انتقال ادامه دارند؛ MAX و MIN ورودی خالی را نادیده می‌گیرند. این محاسبات پیش‌بینی نیستند.',note);s.set_row(4,32)
    s.merge_range('A6:K6','رنگ‌ها: سبز = صعودی | قرمز = نزولی | زیتونی‌ـ‌نارنجی = ثابت صعودی | نارنجی‌ـ‌قرمز = ثابت نزولی',note)
    report=[]
    for idx,(key,name) in enumerate([('5minute','۵ دقیقه'),('15minute','۱۵ دقیقه'),('30minute','۳۰ دقیقه'),('1day','روزانه'),('60minute','یک ساعته')]):
     if key not in datasets:continue
     path=next(x for x in z.namelist() if x.endswith('-'+key+'.csv'))
     data=list(csv.reader(io.StringIO(z.read(path).decode('utf-8-sig'))));data=[[r[0],r[1]]+[float(x) for x in r[2:]] for r in data]
     n=len(data);L=n+1;cap=L+10000;end=cap+51
     t=w.add_worksheet(name);t.right_to_left();t.hide_gridlines(2);t.freeze_panes(1,2);t.set_column('A:A',15,text);t.set_column('B:B',10,text);t.set_column('C:F',14,normal);t.set_column('G:G',19,normal);t.set_column('H:I',17,normal);t.set_column('J:N',12,None,{'hidden':True});t.set_row(0,30)
     t.write_row(0,0,['تاریخ','ساعت','باز','بیشترین','کمترین','پایانی','حجم','اسپن بی','کیجون‌سن'],head)
     for i,r in enumerate(data,1):t.write_row(i,0,r)
     t.autofilter(0,0,cap-1,8)
     t.set_column('O:O',17,normal);t.set_column('P:Q',12,None,{'hidden':True})
     t.write(0,14,'تنکن‌سن ۹',head)
     t.write_formula('N1',f'COUNT($D$2:$D${cap})+1',None,L)
     values={};states={};runs={}
     for col,helper,runcol,period in [('H','J','L',52),('I','K','M',26),('O','P','Q',9)]:
      vv={};ss={};rr={};prev=None;direction=0;run=0
      for r in range(period+1,end+1):
       v='';st='';rn=''
       if r<=L+period-1:
        window=data[r-period-1:min(r-1,n)]
        v=(max(x[3] for x in window)+min(x[4] for x in window))/2
        if prev is None:st=5
        elif v>prev:st=1;direction=1
        elif v<prev:st=2;direction=-1
        else:st=3 if direction==1 else 4 if direction==-1 else 5
        prev=v
        if r>=L:
         if r==L or st!=ss[r-1]:run+=1
         rn=run
       vv[r]=v;ss[r]=st;rr[r]=rn
       t.write_formula(f'{col}{r}',f'=IF(ROW()<=$N$1+{period-1},(MAX(D{r-period+1}:D{r})+MIN(E{r-period+1}:E{r}))/2,"")',normal,v)
       f=f'=IF({col}{r}="","",IF({col}{r-1}="",5,IF({col}{r}>{col}{r-1},1,IF({col}{r}<{col}{r-1},2,IF(OR({helper}{r-1}=1,{helper}{r-1}=3),3,IF(OR({helper}{r-1}=2,{helper}{r-1}=4),4,5))))))'
       t.write_formula(f'{helper}{r}',f,None,st)
       t.write_formula(f'{runcol}{r}',f'=IF(OR(ROW()<$N$1,{col}{r}=""),"",IF(ROW()=$N$1,1,{runcol}{r-1}+IF({helper}{r}={helper}{r-1},0,1)))',None,rn)
      for code in colors:t.conditional_format(f'{col}{period+1}:{col}{end}',{'type':'formula','criteria':f'=${helper}{period+1}={code}','format':cf[code]})
      values[col]=vv;states[col]=ss;runs[col]=rr
     start=8+idx*59
     s.merge_range(start,0,start,10,'تایم‌فریم '+name,title);s.set_row(start,30)
     q="'"+name+"'!"
     s.merge_range(start+1,0,start+1,10,'',note)
     s.write_formula(start+1,0,f'="آخرین داده: "&INDEX({q}A:A,{q}$N$1)&"   ساعت: "&INDEX({q}B:B,{q}$N$1)',note,'آخرین داده: '+data[-1][0]+'   ساعت: '+data[-1][1])
     check={}
     for col,helper,runcol,period,offset,label in [('H','J','L',52,0,'اسپن بی'),('I','K','M',26,6,'کیجون‌سن')]:
      s.merge_range(start+2,offset,start+2,offset+4,label+' | به ترتیب از آخرین ردیف واقعی',head)
      s.write_row(start+3,offset,['ترتیب','وضعیت','تعداد','از فاصله','تا فاصله'],head)
      grouped=[]
      for r in range(L,L+period):
       st=states[col][r]
       if not grouped or grouped[-1][0]!=st:grouped.append([st,1,r-L])
       else:grouped[-1][1]+=1
      R=f'{q}${runcol}${period+1}:${runcol}${end}';S=f'{q}${helper}${period+1}:${helper}${end}'
      for k in range(1,period+1):
       row=start+3+k;xl=row+1
       from xlsxwriter.utility import xl_col_to_name
       a,b,c,d,e=[xl_col_to_name(offset+x) for x in range(5)]
       exists=k<=len(grouped);g=grouped[k-1] if exists else None
       s.write_formula(row,offset,f'=IF(COUNTIF({R},{k})=0,"",{k})',text,k if exists else '')
       s.write_formula(row,offset+1,f'=IF({a}{xl}="","",CHOOSE(INDEX({S},MATCH({a}{xl},{R},0)),"صعودی","نزولی","ثابت صعودی","ثابت نزولی","خنثی"))',text,labels[g[0]] if exists else '')
       s.write_formula(row,offset+2,f'=IF({a}{xl}="","",COUNTIF({R},{a}{xl}))',normal,g[1] if exists else '')
       s.write_formula(row,offset+3,f'=IF({a}{xl}="","",MATCH({a}{xl},{R},0)+{period}-{q}$N$1)',normal,g[2] if exists else '')
       s.write_formula(row,offset+4,f'=IF({a}{xl}="","",{d}{xl}+{c}{xl}-1)',normal,g[2]+g[1]-1 if exists else '')
      for code,labelstate in labels.items():s.conditional_format(start+4,offset+1,start+3+period,offset+1,{'type':'formula','criteria':f'={b}{start+5}="{labelstate}"','format':cf[code]})
      s.write(start+56,offset,'جمع',total)
      s.write_formula(start+56,offset+2,f'=SUM({c}{start+5}:{c}{start+4+period})',total,period)
      check[col]={'total':sum(g[1] for g in grouped),'runs':grouped,'last':values[col][L],'tail':values[col][L+period-1]}
     grouped=[]
     for r in range(L,L+9):
      st=states['O'][r]
      if not grouped or grouped[-1][0]!=st:grouped.append([st,1,r-L])
      else:grouped[-1][1]+=1
     check['T']={'total':9,'runs':grouped,'last':values['O'][L],'tail':values['O'][L+8]}
     report.append({'sheet':name,'rows':n,**check})
    
    # Compact live dashboard: 52 equal-width cells per card, with continuous color
    # segments. All labels and segment states are formulas, not static drawings.
    from xlsxwriter.utility import xl_col_to_name as letter
    from circular import ShiftedSheet
    offset=24 if circle_images else 0
    D=ShiftedSheet(dash,offset);D.right_to_left();D.hide_gridlines(2);D.set_zoom(60)
    if circle_images:
     # Images are snapshots; existing formula-driven cards remain below them.
     for i,image in enumerate(circle_images):
      dash.insert_image(0,i*36,str(image),{'x_scale':0.29,'y_scale':0.29,'object_position':3})
     dash.merge_range(22,0,23,107,'نمودارها تصویر زمان تولید هستند؛ پس از ورود داده در برنامه، خروجی جدید بسازید.',note)
    D.set_column(0,107,1.55);D.set_column(52,55,1.2)
    D.set_default_row(22);D.set_tab_color('#1C6C75')
    D.set_landscape();D.set_paper(9);D.fit_to_pages(1,1);D.set_margins(.2,.2,.25,.25)
    D.print_area(0,0,33+offset,107)
    D.freeze_panes(0,0)
    back=fmt(bg_color='#EDF2F7');white=fmt(bg_color='#FFFFFF')
    cardhead=fmt(bg_color='#16324F',font_color='#FFFFFF',bold=True,font_size=16)
    subtitle=fmt(bg_color='#FFFFFF',font_color='#526579',font_size=10)
    barfmt=fmt(bg_color='#E2E8F0',align='center',bold=True,font_size=11,num_format='0',shrink=True)
    small=fmt(bg_color='#FFFFFF',font_color='#526579',font_size=9)
    section=fmt(bg_color='#FFFFFF',font_color='#16324F',bold=True,font_size=12)
    segformats={k:fmt(bg_color=v,font_color='#172B3A',align='center',bold=True,font_size=11,num_format='0',shrink=True) for k,v in colors.items()}
    for r in range(34):
     for c in range(108):D.write_blank(r,c,None,back)
    D.merge_range(0,0,1,107,symbol+'  |  نقشهٔ پیوستهٔ وضعیت اندیکاتورها',title)
    D.merge_range(2,0,2,107,'خواندن نوارها از راست به چپ  •  عدد هر بخش = تعداد ردیف‌های متوالی  •  آغاز نوار = آخرین ردیف واقعی داده',note)
    positions=[('روزانه',4,0),('۳۰ دقیقه',4,56),('۱۵ دقیقه',18,0),('۵ دقیقه',18,56)]
    for name,top,left in positions:
     if name not in selected_names:continue
     if not any(x['sheet']==name for x in report):
      D.merge_range(top,left,top+1,left+51,'تایم‌فریم '+name,cardhead)
      D.merge_range(top+2,left,top+10,left+51,'دیتا وجود ندارد',subtitle)
      continue
     rec=next(x for x in report if x['sheet']==name);L=rec['rows']+1;end=L+10000+51;q="'"+name+"'!"
     positions_unused=0
     for colname in ['J','K']:
      w.define_name('State_'+str(top)+'_'+str(left)+'_'+colname, f'={q}${colname}$1:${colname}${end}')
     w.define_name('Last_'+str(top)+'_'+str(left),f'={q}$N$1')
     for rr in range(top,top+13):
      for cc in range(left,left+52):D.write_blank(rr,cc,None,white)
     D.merge_range(top,left,top+1,left+51,'تایم‌فریم '+name,cardhead)
     D.merge_range(top+2,left,top+2,left+51,'',subtitle)
     source=next(x for x in z.namelist() if x.endswith('-'+{'روزانه':'1day','۳۰ دقیقه':'30minute','۱۵ دقیقه':'15minute','۵ دقیقه':'5minute'}[name]+'.csv'))
     last=list(csv.reader(io.StringIO(z.read(source).decode('utf-8-sig'))))[-1]
     D.write_formula(top+2,left,f'="آخرین داده: "&INDEX({q}A:A,{q}$N$1)&"  |  "&INDEX({q}B:B,{q}$N$1)',subtitle,'آخرین داده: '+last[0]+'  |  '+last[1])
     for col,statecol,runcol,period,dy,label in [('H','J','L',52,4,'اسپن بی'),('I','K','M',26,8,'کیجون‌سن')]:
      row=top+dy;scale=52//period;groups=rec[col]['runs'];firststate=labels[groups[0][0]]
      D.merge_range(row,left,row,left+51,'',section)
      D.write_formula(row,left,f'="{label}  |  {period} مقدار  |  اکنون: "&CHOOSE(INDEX({q}{statecol}:{statecol},{q}$N$1),"صعودی","نزولی","ثابت صعودی","ثابت نزولی","خنثی")',section,f'{label}  |  {period} مقدار  |  اکنون: {firststate}')
      bar=row+1;D.set_row(bar,36)
      R=f'{q}${runcol}${period+1}:${runcol}${end}'
      for unit in range(52):
       offset=unit//scale;cc=left+unit
       runref=f'INDEX({q}{runcol}:{runcol},{q}$N$1+{offset})'
       count=f'COUNTIF({R},{runref})'
       start=f'(MATCH({runref},{R},0)+{period}-{q}$N$1)'
       center=f'({start}*{scale}+INT(({count}*{scale}-1)/2))'
       f=f'=IF({unit}={center},{count}&"","")'
       g=next(g for g in groups if g[2]<=offset<g[2]+g[1])
       cache=g[1] if unit==g[2]*scale+(g[1]*scale-1)//2 else ''
       D.write_formula(bar,cc,f,barfmt,str(cache))
       for code in colors:
        D.conditional_format(bar,cc,bar,cc,{'type':'formula','criteria':f'=INDEX(State_{top}_{left}_{statecol},Last_{top}_{left}+{offset})={code}','format':segformats[code]})
      D.merge_range(row+2,left,row+2,left+25,'آغاز: آخرین دادهٔ واقعی',small)
      D.merge_range(row+2,left+26,row+2,left+51,f'پایان: {period-1} ردیف بعد از آخرین داده',small)
    for i,(code,lab) in enumerate([(1,'صعودی'),(3,'ثابت صعودی'),(2,'نزولی'),(4,'ثابت نزولی')]):
     D.merge_range(32,i*27,32,i*27+25,lab,segformats[code])
    D.merge_range(33,0,33,107,'ورودی جدید: فقط ستون‌های A:G شیت تایم‌فریم  |  جزئیات ترتیب و تعداد در شیت «جزئیات»  |  ظرفیت هر شیت: ۱۰٬۰۰۰ ردیف جدید',note)
    D.activate();D.set_first_sheet()
    
    w.close()
    return report
