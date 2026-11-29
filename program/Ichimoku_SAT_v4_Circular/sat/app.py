import os,json,queue,threading,multiprocessing,time
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor,as_completed
from tkinter import messagebox,filedialog
import customtkinter as ctk
from backend import call,safe_name,symbol_folder
from market_summary import MarketPanel

ROOT=Path(__file__).resolve().parent
ctk.set_appearance_mode('dark')
ctk.set_default_color_theme('blue')

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title('SAT | Samir Academy Trade');self.geometry('1180x800');self.minsize(960,680)
        self.configure(fg_color='#0b1120');self.events=queue.Queue();self.cancel=threading.Event();self.busy=False
        self.records=[];self.failed=[];self.output=ROOT/'downloads';self.cache=ROOT/'catalog.json'
        self.font=('Tahoma',14)
        header=ctk.CTkFrame(self,fg_color='#131e32',corner_radius=18);header.pack(fill='x',padx=22,pady=18)
        ctk.CTkLabel(header,text='SAT',font=('Arial',48,'bold'),text_color='#40dbc0').pack(side='right',padx=25,pady=15)
        ctk.CTkLabel(header,text='سامانه پیشرفته آکادمی ترید سمیر\nSamir Academy Trade',font=('Tahoma',22,'bold'),justify='right').pack(side='right',padx=12)
        ctk.CTkLabel(header,text='STAGE 01  /  DATA CENTER',text_color='#8cabc9',font=('Arial',12)).pack(side='left',padx=22)
        body=ctk.CTkFrame(self,fg_color='transparent');body.pack(fill='both',expand=True,padx=22)
        nav=ctk.CTkFrame(body,width=180,fg_color='#131e32');nav.pack(side='right',fill='y',padx=(14,0));nav.pack_propagate(False)
        ctk.CTkButton(nav,text='خلاصه بازار',font=('Tahoma',20,'bold'),fg_color='#167b91',height=50,command=self.show_market).pack(padx=12,pady=(18,0),fill='x')
        self.market_panel=MarketPanel(body)
        ctk.CTkButton(nav,text='دیتا',font=('Tahoma',20,'bold'),fg_color='#128a80',hover_color='#0c6c64',height=50,command=self.toggle).pack(padx=12,pady=18,fill='x')
        ctk.CTkLabel(nav,text='نسخهٔ آزمایشی ۰٫۲٫۰ — CSV + Excel\nfinpy_tse 1.2.10',font=self.font,text_color='#91a5bd').pack(side='bottom',pady=20)
        self.panel=ctk.CTkFrame(body,fg_color='#101a2c');self.panel.pack(side='left',fill='both',expand=True)
        toolbar=ctk.CTkFrame(self.panel,fg_color='transparent');toolbar.pack(fill='x',padx=16,pady=12)
        ctk.CTkLabel(toolbar,text='انتخاب صنعت',font=('Tahoma',18,'bold')).pack(side='right',padx=8)
        self.sector=ctk.CTkOptionMenu(toolbar,values=['ابتدا فهرست را دریافت کنید'],width=320,font=self.font,command=self.render);self.sector.pack(side='right',padx=8)
        ctk.CTkButton(toolbar,text='دریافت / تازه‌سازی فهرست',font=self.font,command=self.refresh).pack(side='left')
        actions=ctk.CTkFrame(self.panel,fg_color='transparent');actions.pack(fill='x',padx=16,pady=8)
        for text,cmd,color in [('دانلود کل صنعت',self.industry,'#147c78'),('دانلود تمام صنایع',self.all_symbols,'#3755a3'),('تلاش مجدد خطاها',lambda:self.download(self.failed),'#785e30'),('دریافت دیتای دستی',self.manual_import,'#246b86')]:
            ctk.CTkButton(actions,text=text,font=self.font,fg_color=color,command=cmd).pack(side='right',padx=5)
        self.search=ctk.CTkEntry(self.panel,placeholder_text='جست‌وجوی نماد یا شرکت در صنعت انتخاب‌شده',justify='right',font=self.font)
        self.search.pack(fill='x',padx=18,pady=8);self.search.bind('<KeyRelease>',lambda e:self.render())
        self.list=ctk.CTkScrollableFrame(self.panel,fg_color='#0c1424',label_text='برای دانلود سابقهٔ کامل روی نماد کلیک کنید',label_font=self.font)
        self.list.pack(fill='both',expand=True,padx=18,pady=8)
        bottom=ctk.CTkFrame(self,fg_color='transparent');bottom.pack(fill='x',padx=22,pady=8)
        ctk.CTkButton(bottom,text='انتخاب پوشهٔ ذخیره',font=self.font,command=self.choose).pack(side='right',padx=5)
        ctk.CTkButton(bottom,text='بازکردن پوشه',font=self.font,command=self.open_folder).pack(side='right',padx=5)
        ctk.CTkButton(bottom,text='توقف دانلود',font=self.font,fg_color='#a13c53',command=self.cancel.set).pack(side='left')
        self.status=ctk.CTkLabel(self,text='آماده | خروجی: '+str(self.output),font=self.font,anchor='e');self.status.pack(fill='x',padx=25)
        self.progress=ctk.CTkProgressBar(self);self.progress.pack(fill='x',padx=25,pady=5);self.progress.set(0)
        self.log=ctk.CTkTextbox(self,height=110,font=('Tahoma',12));self.log.pack(fill='x',padx=22,pady=(5,14))
        self.protocol('WM_DELETE_WINDOW',self.close)
        if self.cache.exists():
            try:self.install(json.loads(self.cache.read_text(encoding='utf-8')))
            except Exception:self.note('فهرست ذخیره‌شده قابل خواندن نیست؛ تازه‌سازی کنید.')
        self.after(100,self.poll)
        self.after(350,self.startup_refresh)

    def startup_refresh(self):
        if self.busy:
            self.after(500,self.startup_refresh)
            return
        self.refresh()

    def note(self,text):self.log.insert('end',text+'\n');self.log.see('end')
    def show_market(self):
        self.panel.pack_forget()
        self.market_panel.pack(side='left',fill='both',expand=True)
    def toggle(self):
        self.market_panel.pack_forget()
        self.panel.pack(side='left',fill='both',expand=True)
    def install(self,records):
        self.records=records;sectors=sorted(set(r['sector'] for r in records))
        self.sector.configure(values=sectors);self.sector.set(sectors[0]);self.render()
        self.note(f'فهرست: {len(records)} نماد، {len(sectors)} صنعت؛ پوشش طبق منبع دریافتی')
        source=self.cache.with_suffix('.source.txt')
        if source.exists():self.note(source.read_text(encoding='utf-8'))
    def render(self,*args):
        for child in self.list.winfo_children():child.destroy()
        q=self.search.get().strip();rows=[r for r in self.records if r['sector']==self.sector.get() and (not q or q in r['ticker'] or q in r['name'])]
        for r in rows:
            ctk.CTkButton(self.list,text=f"{r['ticker']}   |   {r['name']}",anchor='e',font=self.font,fg_color='#1b2b44',hover_color='#244d64',height=36,command=lambda r=r:self.download([r])).pack(fill='x',pady=3,padx=5)
    def start(self,job):
        if self.busy:messagebox.showinfo('SAT','ابتدا منتظر پایان عملیات بمانید یا آن را متوقف کنید.');return
        self.busy=True;self.cancel.clear();self.progress.set(0)
        self.started=time.monotonic();self.progress.configure(mode='indeterminate');self.progress.start()
        def run():
            try:job()
            except Exception as exc:self.events.put(('error',str(exc)))
            finally:self.events.put(('done',None))
        threading.Thread(target=run,daemon=True).start()
    def refresh(self):
        def job():
            self.events.put(('note','دریافت فهرست اصلی؛ حداکثر انتظار این مسیر ۹۰ ثانیه است…'))
            temp=self.cache.with_suffix('.pending.json')
            try:
                call('catalog',None,temp,self.cancel,90)
                source='فهرست اصلی بورس، فرابورس و پایه'
            except Exception as exc:
                if self.cancel.is_set():raise
                self.events.put(('note','مسیر اصلی ناموفق: '+str(exc)))
                self.events.put(('note','تلاش با دیده‌بان بازار؛ حداکثر ۹۰ ثانیه. پوشش این مسیر محدود به نمادهای برگشتی دیده‌بان است.'))
                call('watch',None,temp,self.cancel,90)
                source='مسیر جایگزین دیده‌بان؛ این فهرست لزوماً شامل تمام نمادهای تاریخی نیست'
            records=json.loads(temp.read_text(encoding='utf-8'))
            if not records:raise ValueError('فهرست دریافتی خالی است؛ فهرست قبلی حفظ شد')
            temp.replace(self.cache)
            self.cache.with_suffix('.source.txt').write_text(source,encoding='utf-8')
            self.events.put(('catalog',records));self.events.put(('note',source))
        self.start(job)
    def industry(self):self.download([r for r in self.records if r['sector']==self.sector.get()])
    def all_symbols(self):
        if self.records and messagebox.askyesno('دانلود همه صنایع',f'سابقهٔ {len(self.records)} نماد دریافت شود؟ این عملیات زمان‌بر است.'):
            self.download(self.records)
    def download(self,records):
        records=list({r['ticker']:r for r in records}.values())
        if not records:messagebox.showinfo('SAT','ابتدا فهرست نمادها را دریافت یا یک صنعت را انتخاب کنید.');return
        folder=self.output
        def job():
            folder.mkdir(parents=True,exist_ok=True);fail=[];report=[];done=0
            def one(r):
                if self.cancel.is_set():return r,'متوقف شد'
                target=folder/safe_name(r['sector'])/(symbol_folder(r['ticker'])+'_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))/(safe_name(r['ticker'])+'.csv')
                try:
                    call('history',r['ticker'],target,self.cancel,600)
                    self.image_result(target.with_suffix('.xlsx'))
                    return r,''
                except Exception as exc:return r,str(exc)
            self.events.put(('note',f'شروع دریافت {len(records)} نماد با حداکثر ۳ دانلود موازی'))
            with ThreadPoolExecutor(max_workers=3) as pool:
                futures=[pool.submit(one,r) for r in records]
                for future in as_completed(futures):
                    r,error=future.result();done+=1
                    if error:fail.append(r)
                    report.append(dict(**r,error=error,success=not bool(error)))
                    self.events.put(('progress',(done,len(records))))
                    self.events.put(('note',r['ticker']+(' | خطا: '+error if error else ' | ذخیره شد')))
            stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
            (folder/f'report_{stamp}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
            self.events.put(('failed',fail));self.events.put(('note',f'پایان: {done-len(fail)} موفق / {len(fail)} ناموفق یا متوقف'))
        self.start(job)
    def manual_import(self):
        if self.busy:
            messagebox.showinfo('SAT','ابتدا منتظر پایان عملیات بمانید یا آن را متوقف کنید.');return
        source=filedialog.askopenfilename(title='انتخاب دیتای دستی یک نماد',filetypes=[('داده TXT / CSV','*.txt *.csv'),('TXT','*.txt'),('CSV','*.csv')])
        if not source:return
        stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        folder=self.output/'manual'/(symbol_folder(Path(source).stem)+'_'+stamp)
        target=folder/(safe_name(Path(source).stem)+'_'+stamp+'.xlsx')
        def job():
            folder.mkdir(parents=True,exist_ok=True)
            self.events.put(('note','ساخت اکسل از فایل دستی: '+source))
            self.events.put(('note','اگر ستون تعدیل‌شده موجود نباشد، قیمت فایل بدون تعدیل استفاده و در اکسل مشخص می‌شود.'))
            try:
                call('manual',source,target,self.cancel,600)
                self.events.put(('note','اکسل دستی ذخیره شد: '+str(target)))
                self.image_result(target)
                self.events.put(('progress',(1,1)))
            except Exception:
                for p in (target,target.with_suffix('.pending.xlsx')):
                    if p.exists():p.unlink()
                raise
        self.start(job)

    def image_result(self,target):
        warning=target.with_suffix('.images_warning.txt')
        if warning.exists():
            self.events.put(('note',warning.read_text(encoding='utf-8')))
        else:
            self.events.put(('note','چهار تصویر JPG کنار اکسل ذخیره شد: '+target.stem))

    def choose(self):
        if self.busy:return
        folder=filedialog.askdirectory()
        if folder:self.output=Path(folder);self.status.configure(text=str(self.output))
    def open_folder(self):
        self.output.mkdir(parents=True,exist_ok=True)
        if os.name=='nt':os.startfile(str(self.output))
        else:messagebox.showinfo('پوشه',str(self.output))
    def poll(self):
        try:
            while True:
                kind,value=self.events.get_nowait()
                if kind=='catalog':self.install(value)
                elif kind=='progress':self.progress.stop();self.progress.configure(mode='determinate');self.progress.set(value[0]/value[1]);self.status.configure(text=f'{value[0]} / {value[1]}')
                elif kind=='failed':self.failed=value
                elif kind=='done':
                    self.busy=False;self.progress.stop();self.progress.configure(mode='determinate')
                    self.status.configure(text='متوقف شد' if self.cancel.is_set() else 'عملیات پایان یافت؛ نتیجه را در گزارش پایین ببینید')
                elif kind=='error':self.note(value);messagebox.showerror('خطای دریافت',value)
                else:self.note(value)
        except queue.Empty:pass
        if self.busy:self.status.configure(text=f'در حال پردازش | {int(time.monotonic()-self.started)} ثانیه گذشته | توقف در دسترس است')
        self.after(100,self.poll)
    def close(self):
        if self.busy:
            if not messagebox.askyesno('خروج','دانلود متوقف و برنامه بسته شود؟'):return
            self.cancel.set();self.after(300,self.wait_close)
        else:self.destroy()
    def wait_close(self):
        if self.busy:self.after(300,self.wait_close)
        else:self.destroy()

if __name__=='__main__':
    multiprocessing.freeze_support();App().mainloop()
