"""Independent market dashboard. Missing data never becomes zero."""
import queue, threading, tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from datetime import datetime
import csv
import customtkinter as ctk
from market_core import fetch, stocks, store, history, number

BG='#0b1424'; CARD='#16263c'; GREEN='#4adeb5'; RED='#fb7185'; MUTED='#9cadc4'

def fmt(v):
    return f'{v:,.0f}' if number(v) else '—'

class MarketPanel(ctk.CTkFrame):
    def __init__(self,parent):
        super().__init__(parent,fg_color=BG)
        self.db=Path(__file__).with_name('market_v02.sqlite3')
        self.queue=queue.Queue(); self.busy=False; self.closed=False; self.rows=[]; self.errors=0
        head=ctk.CTkFrame(self,fg_color='transparent'); head.pack(fill='x',padx=12,pady=4)
        ctk.CTkLabel(head,text='نبض بازار  /  SAT',font=('Tahoma',18,'bold'),text_color=GREEN).pack(side='right')
        self.button=ctk.CTkButton(head,text='به‌روزرسانی',width=110,command=self.refresh); self.button.pack(side='left')
        ctk.CTkButton(head,text='خروجی CSV',width=100,command=self.export).pack(side='left',padx=8)
        self.status=ctk.CTkLabel(self,text='در انتظار اتصال؛ هیچ عددی زنده فرض نمی‌شود',font=('Tahoma',12),wraplength=950,text_color='#facc89'); self.status.pack(fill='x',padx=16)
        self.tabs=ctk.CTkTabview(self,fg_color=BG); self.tabs.pack(fill='both',expand=True,padx=8,pady=2)
        for name in ('نمای بازار','نمادها','جریان پول','آرشیو و منابع'): self.tabs.add(name)
        overview=ctk.CTkFrame(self.tabs.tab('نمای بازار'),fg_color=BG); overview.pack(fill='both',expand=True)
        self.cards={}
        grid=ctk.CTkFrame(overview,fg_color='transparent'); grid.pack(fill='x')
        titles=['شاخص کل','شاخص هم‌وزن','ارزش معاملات / ریال','حجم معاملات','تعداد معاملات','ارزش بازار / ریال']
        for i,title in enumerate(titles):
            grid.grid_columnconfigure(i%3,weight=1)
            frame=ctk.CTkFrame(grid,fg_color=CARD,corner_radius=10); frame.grid(row=i//3,column=2-i%3,sticky='nsew',padx=4,pady=3)
            ctk.CTkLabel(frame,text=title,font=('Tahoma',11),height=18,text_color=MUTED).pack(pady=(5,0))
            label=ctk.CTkLabel(frame,text='—',font=('Tahoma',15,'bold'),height=22); label.pack(padx=6,pady=1)
            sub=ctk.CTkLabel(frame,text='داده دریافت نشده',font=('Tahoma',10),height=17,text_color=MUTED); sub.pack(pady=(0,4))
            self.cards[title]=(label,sub)
        self.breadth=ctk.CTkLabel(overview,text='وسعت بازار: در انتظار دیده‌بان',font=('Tahoma',12,'bold'),height=20); self.breadth.pack(pady=4)
        self.bar=tk.Canvas(overview,height=26,bg=BG,highlightthickness=0); self.bar.pack(fill='x',padx=12)
        self.bar.bind('<Configure>',lambda e:self.draw_bar())
        ctk.CTkLabel(overview,text='دامنه: سهام عادی معامله‌شده با شناسه IRO1/IRO3؛ نه همهٔ اوراق بازار\nمبنای مثبت/منفی: آخرین قیمت نسبت به قیمت روز قبل. شامل اختیار معامله نیست.',font=('Tahoma',10),height=30,text_color=MUTED).pack(pady=3)
        self.leaders=ctk.CTkLabel(overview,text='پیشتازان: —',font=('Tahoma',11),height=36,wraplength=900,justify='right'); self.leaders.pack(fill='x',padx=10,pady=3)
        ctk.CTkLabel(overview,text='اثرگذاری بر شاخص: منبع تأیید نشده؛ با ارزش معاملات جایگزین نمی‌شود.',text_color='#facc89',font=('Tahoma',10),height=18).pack(pady=3)
        page=self.tabs.tab('نمادها')
        tools=ctk.CTkFrame(page,fg_color='transparent'); tools.pack(fill='x',pady=8)
        self.search=ctk.CTkEntry(tools,placeholder_text='جست‌وجوی نماد یا نام'); self.search.pack(side='right',fill='x',expand=True,padx=6); self.search.bind('<KeyRelease>',lambda e:self.render_rows())
        self.sort=ctk.CTkOptionMenu(tools,values=['بیشترین رشد','بیشترین افت','بیشترین ارزش معاملات'],command=lambda _:self.render_rows()); self.sort.pack(side='left')
        style=ttk.Style(); style.theme_use('clam'); style.configure('Market.Treeview',background=CARD,fieldbackground=CARD,foreground='white',rowheight=34,font=('Tahoma',12)); style.configure('Market.Treeview.Heading',background='#243a56',foreground='white',font=('Tahoma',12,'bold'))
        frame=ctk.CTkFrame(page); frame.pack(fill='both',expand=True)
        self.table=ttk.Treeview(frame,columns=('time','value','change','last','symbol'),show='headings',style='Market.Treeview')
        for key,title,width in [('time','ساعت منبع',95),('value','ارزش / ریال',180),('change','تغییر ٪',95),('last','آخرین / ریال',130),('symbol','نماد',150)]:
            self.table.heading(key,text=title); self.table.column(key,width=width,anchor='e',minwidth=60)
        scroll=ttk.Scrollbar(frame,orient='vertical',command=self.table.yview); scroll.pack(side='right',fill='y'); self.table.configure(yscrollcommand=scroll.set); self.table.pack(fill='both',expand=True)
        self.table.tag_configure('up',foreground=GREEN); self.table.tag_configure('down',foreground=RED)
        self.watch_status=ctk.CTkLabel(page,text='تاریخ دیده‌بان مستقل از تاریخ شاخص است.',text_color='#facc89',font=('Tahoma',12)); self.watch_status.pack(pady=8)
        money=ctk.CTkScrollableFrame(self.tabs.tab('جریان پول'),fg_color=BG); money.pack(fill='both',expand=True)
        ctk.CTkLabel(money,text='خالص ارزش خرید − فروش حقیقی',font=('Tahoma',22,'bold'),text_color=GREEN).pack(pady=20)
        for title in ('سهام و حق‌تقدم','صندوق‌های سهامی','صندوق‌های درآمد ثابت','صندوق‌های اهرمی','صندوق‌های طلا','صندوق‌های نقره'):
            card=ctk.CTkFrame(money,fg_color=CARD,corner_radius=14); card.pack(fill='x',padx=12,pady=6)
            ctk.CTkLabel(card,text=title,font=('Tahoma',17,'bold')).pack(side='right',padx=18,pady=18)
            ctk.CTkLabel(card,text='—  ارزش واقعی در دسترس نیست',font=('Tahoma',13),text_color='#facc89').pack(side='left',padx=18)
        ctk.CTkLabel(money,text='این بخش هنوز داده ندارد. حجم × آخرین قیمت، ورود پول واقعی نیست.\nصندوق‌ها بدون طبقه‌بندی معتبر جمع زده نمی‌شوند.',font=('Tahoma',13),text_color=MUTED).pack(pady=20)
        arc=self.tabs.tab('آرشیو و منابع')
        self.chart_title=ctk.CTkLabel(arc,text='شاخص کل / آخرین نمونهٔ ذخیره‌شدهٔ هر روز',font=('Tahoma',17,'bold')); self.chart_title.pack(pady=12)
        self.chart=tk.Canvas(arc,bg=CARD,highlightthickness=0,height=250); self.chart.pack(fill='both',expand=True,padx=12); self.chart.bind('<Configure>',lambda e:self.draw_chart())
        ctk.CTkLabel(arc,text='منبع: cdn.tsetmc.com • MarketOverview / ClosingPrice.GetMarketWatch\nآرشیو فقط هنگام اجرای برنامه؛ نمونه‌های تکراری دوباره ثبت نمی‌شوند.\nنمودار، تاریخچهٔ رسمی یا قیمت پایانی روز نیست؛ روزهای غایب بازسازی نمی‌شوند.\nزمان دریافت UTC است؛ زمان دقیق انتشار شاخص تأیید نشده. دسترسی عمومی، مجوز تجاری نیست.',font=('Tahoma',12),text_color=MUTED,wraplength=900).pack(pady=15)
        self.bind('<Destroy>',self.destroyed); self.after(200,self.poll); self.after(400,self.tick)
        self.draw_chart()

    def destroyed(self,event):
        if event.widget is self:self.closed=True

    def tick(self):
        if self.closed:return
        self.refresh(); self.after(min(180,30*2**min(self.errors,3))*1000,self.tick)

    def refresh(self):
        if self.closed or self.busy:return
        self.busy=True; self.button.configure(state='disabled'); self.status.configure(text='در حال دریافت؛ اعداد قبلی مربوط به دریافت پیشین‌اند')
        def run():
            for kind in ('overview','watch'):
                try:
                    data=fetch(kind)
                    try: stamp=store(self.db,kind,data); warning=''
                    except Exception as exc: stamp=datetime.utcnow().isoformat(); warning=' | خطای آرشیو: '+str(exc)[:70]
                    self.queue.put((kind,data,stamp,warning))
                except Exception as exc:self.queue.put((kind,None,None,str(exc)[:130]))
            self.queue.put(('done',None,None,None))
        threading.Thread(target=run,daemon=True).start()

    def poll(self):
        if self.closed:return
        try:
            while True:
                kind,data,stamp,error=self.queue.get_nowait()
                if kind=='done':self.busy=False; self.button.configure(state='normal'); continue
                target=self.status if kind=='overview' else self.watch_status
                if data is None:
                    self.errors+=1; target.configure(text='قطع دریافت؛ مقادیر قبلی معتبر به‌عنوان زنده نیستند | '+error); continue
                self.errors=0
                if kind=='overview':
                    for title,key in zip(self.cards,('indexLastValue','indexEqualWeightedLastValue','marketActivityQTotCap','marketActivityQTotTran','marketActivityZTotTran','marketValue')):
                        label,sub=self.cards[title]; label.configure(text=fmt(data.get(key)))
                        sub.configure(text='گزارش کلی بورس / کل معاملات')
                        if key.startswith('index'):
                            delta=data.get('indexChange' if key=='indexLastValue' else 'indexEqualWeightedChange'); v=data.get(key)
                            text='تغییر نامشخص'
                            if number(v) and number(delta) and v-delta>0:text=f'{delta:+,.2f}  |  {delta/(v-delta)*100:+.2f}٪'
                            sub.configure(text=text,text_color=GREEN if number(delta) and delta>=0 else RED)
                    day=str(data.get('marketActivityDEven')); h=str(data.get('marketActivityHEven','')).zfill(6)
                    target.configure(text=f"{data.get('marketStateTitle','نامشخص')} | فعالیت منبع: {day} {h[:2]}:{h[2:4]}:{h[4:]} | دریافت UTC: {stamp[:19]}\nتازگی شاخص تأیید نشده؛ برچسب زنده ندارد{error}")
                    self.draw_chart()
                else:
                    self.rows=stocks(data); self.render_rows(); self.draw_bar()
                    target.configure(text=f'دریافت UTC: {stamp[:19]} | {len(self.rows)} سهم در دامنه | تاریخ انتشار مشترک تأیید نشده{error}')
                    ordered=sorted(self.rows,key=lambda r:r['change'],reverse=True)
                    text=lambda rs:'   •   '.join(f"{r['symbol']}  {r['change']:+.2f}٪" for r in rs)
                    self.leaders.configure(text='بیشترین رشد: '+text(ordered[:5])+'\nبیشترین افت: '+text(list(reversed(ordered[-5:]))))
        except queue.Empty:pass
        self.after(200,self.poll)

    def selected(self):
        query=self.search.get().strip(); rows=[r for r in self.rows if query in r['symbol'] or query in r['name']]
        mode=self.sort.get(); key='value' if mode=='بیشترین ارزش معاملات' else 'change'
        return sorted(rows,key=lambda r:r[key] if number(r[key]) else -float('inf'),reverse=mode!='بیشترین افت')

    def render_rows(self):
        self.table.delete(*self.table.get_children())
        for r in self.selected():
            h=str(r['time'] or '').zfill(6)
            self.table.insert('', 'end',values=(f'{h[:2]}:{h[2:4]}:{h[4:]}',fmt(r['value']),f"{r['change']:+.2f}",fmt(r['last']),r['symbol']),tags=('up' if r['change']>=0 else 'down',))

    def draw_bar(self):
        self.bar.delete('all'); n=len(self.rows)
        if not n:self.breadth.configure(text='وسعت بازار: دادهٔ معتبر در دامنه موجود نیست'); return
        up=sum(r['change']>0 for r in self.rows); down=sum(r['change']<0 for r in self.rows); flat=n-up-down
        self.breadth.configure(text=f'مثبت {up}   |   بدون تغییر {flat}   |   منفی {down}   •   مجموع {n}')
        x=0; width=self.bar.winfo_width()
        for count,color in ((down,RED),(flat,MUTED),(up,GREEN)):
            end=x+width*count/n; self.bar.create_rectangle(x,2,end,24,fill=color,outline=''); x=end

    def draw_chart(self):
        self.chart.delete('all')
        try: points=[(d,r['indexLastValue']) for d,r in history(self.db) if number(r.get('indexLastValue'))]
        except Exception:points=[]
        w=max(self.chart.winfo_width(),400); h=max(self.chart.winfo_height(),200)
        if len(points)<2:self.chart.create_text(w/2,h/2,text='برای نمودار روزانه حداقل دو روز داده لازم است',fill=MUTED,font=('Tahoma',14)); return
        values=[v for _,v in points]; low=min(values); high=max(values); span=high-low or 1
        coords=[]
        for i,(day,value) in enumerate(points):coords.extend((70+i*(w-100)/(len(points)-1),h-40-(value-low)/span*(h-75)))
        self.chart.create_line(*coords,fill=GREEN,width=3)
        for y,value in ((35,high),(h-40,low)):self.chart.create_text(5,y,text=fmt(value),anchor='w',fill=MUTED)
        self.chart.create_text(75,h-15,text=points[0][0],fill=MUTED,anchor='w'); self.chart.create_text(w-20,h-15,text=points[-1][0],fill=MUTED,anchor='e')

    def export(self):
        if not self.rows:messagebox.showinfo('خروجی','داده‌ای دریافت نشده'); return
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if not path:return
        try:
            with open(path,'w',encoding='utf-8-sig',newline='') as f:
                writer=csv.writer(f); writer.writerow(['نماد','نام','آخرین ریال','تغییر درصد','ارزش ریال','ساعت منبع','تاریخ منبع'])
                for r in self.selected():writer.writerow([("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for v in (r['symbol'],r['name'],r['last'],r['change'],r['value'],r['time'],r['day'])])
        except Exception as exc:messagebox.showerror('خطا',str(exc))
