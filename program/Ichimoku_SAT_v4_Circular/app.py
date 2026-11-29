from pathlib import Path
import os
import queue
import subprocess
import sys
import threading
import time
import traceback
from tkinter import Listbox, filedialog, messagebox
import customtkinter as ctk
from PIL import Image

PROGRAM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROGRAM))
from studio_service import ROOT, process

TITLE = 'استراتژی اختصاصی ایچیموکو - علی جاذبی'

def pictures(folder):
    files = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in {'.png','.jpg','.jpeg','.webp'}]
    return sorted(files, key=lambda p: (0 if p.name=='26_Multi_Timeframe.png' else 1 if p.name.endswith('_Dashboard.png') else 2,p.name))

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        if sys.platform=='win32':
            import ctypes
            ctypes.windll.gdi32.AddFontResourceExW(str(PROGRAM/'Vazir.ttf'),0x10,0)
        self.title(TITLE); self.geometry('1060x680'); self.minsize(900,570)
        self.configure(fg_color='#EDF2F7'); self.font=('Vazir',13)
        self.events=queue.Queue(); self.started=None; self.folder=None; self.images=[]
        ctk.CTkLabel(self,text=TITLE,font=('Vazir',20,'bold'),fg_color='#16324F',text_color='white',height=44,corner_radius=10).pack(fill='x',padx=16,pady=(8,6))
        bar=ctk.CTkFrame(self,fg_color='white'); bar.pack(fill='x',padx=16)
        self.symbol=ctk.CTkEntry(bar,placeholder_text='نام نماد',justify='right',font=self.font,width=135); self.symbol.pack(side='right',padx=6); self.symbol.insert(0,'اهرم')
        for name,callback in [('ورود ZIP',lambda:self.start('zip')),('ورود دیتا',lambda:self.start('single')),('دریافت روزانه از بورس',lambda:self.start('market')),('آرشیو',self.archive),('پوشهٔ خروجی',self.open_folder)]:
            ctk.CTkButton(bar,text=name,font=self.font,command=callback,width=105,fg_color='#1C6C75').pack(side='right',padx=4,pady=6)
        self.status=ctk.CTkLabel(self,text='آماده',font=self.font); self.status.pack(side='bottom',fill='x')
        self.progress=ctk.CTkProgressBar(self,mode='indeterminate'); self.progress.pack(side='bottom',fill='x',padx=20); self.progress.set(0)
        self.body=ctk.CTkFrame(self,fg_color='transparent');self.body.pack(fill='both',expand=True,padx=12,pady=6)
        self.display([]); self.after(150,self.poll)

    def display(self,paths):
        for w in self.body.winfo_children():w.destroy()
        multi=len(paths)==1 and paths[0].name=='26_Multi_Timeframe.png'
        if multi and (paths[0].parent/'28_Target_Time.png').is_file():
            self.zip_view(paths[0]);return
        if multi:paths=paths*4
        self.images=[]; count=len(paths) or 4; cols=1 if count==1 else 2; rows=(count+cols-1)//cols
        for i in range(4):self.body.grid_rowconfigure(i,weight=int(i<rows),uniform='r' if i<rows else '')
        for i in range(3):self.body.grid_columnconfigure(i,weight=int(i<cols),uniform='c' if i<cols else '')
        self.update_idletasks()
        if multi:
            with Image.open(paths[0]) as source:
                rings=source.crop((0,0,source.width,2100));rings.thumbnail((self.body.winfo_width()-20,max(90,self.body.winfo_height()//3)))
                photo=ctk.CTkImage(light_image=rings,size=rings.size)
            self.images.append(photo);band=ctk.CTkLabel(self.body,text='',image=photo,cursor='hand2');band.grid(row=0,column=0,columnspan=2);band.bind('<Button-1>',lambda e:self.launch(paths[0]));self.body.grid_rowconfigure(0,weight=0,uniform='');self.body.grid_rowconfigure(2,weight=1,uniform='r')
        for i in range(count):
            p=paths[i] if paths else None
            tile=ctk.CTkFrame(self.body,fg_color='white'); tile.grid(row=i//cols+int(multi),column=cols-1-i%cols,sticky='nsew',padx=4,pady=4)
            title=p.stem if p and not multi else ('روزانه','۳۰ دقیقه','۱۵ دقیقه','۵ دقیقه')[i]
            ctk.CTkLabel(tile,text=title,font=self.font).pack()
            if p:
                with Image.open(p) as im:
                    if multi:
                        x=(im.width-3200)//2+(1628 if i%2==0 else 56);y=im.height-1920+(274 if i<2 else 990)
                        im=im.crop((x,y,x+1520,y+678))
                    im.thumbnail((max(100,self.body.winfo_width()//cols-24),max(65,self.body.winfo_height()//(rows+int(multi))-44)))
                    thumb=ctk.CTkImage(light_image=im.copy(),size=im.size)
                self.images.append(thumb); label=ctk.CTkLabel(tile,text='',image=thumb,cursor='hand2');label.pack(expand=True);label.bind('<Button-1>',lambda e,path=p:self.launch(path))

    def zip_view(self,path):
        self.images=[];self.update_idletasks();w=max(500,self.body.winfo_width()-18);h=max(260,self.body.winfo_height()-18)
        for r in range(4):self.body.grid_rowconfigure(r,weight=int(r<3),uniform='r' if r<3 else '')
        for c in range(3):self.body.grid_columnconfigure(c,weight=1,uniform='c')
        def tile(im,r,c,span=1,action=path):
            im.thumbnail((max(100,w*span//3-10),max(65,h//3-8)),Image.Resampling.LANCZOS)
            pic=ctk.CTkImage(light_image=im.copy(),size=im.size);self.images.append(pic)
            label=ctk.CTkLabel(self.body,text='',image=pic,cursor='hand2',fg_color='white');label.grid(row=r,column=c,columnspan=span,sticky='nsew',padx=2,pady=2);label.bind('<Button-1>',lambda e:self.launch(action))
        with Image.open(path) as im:
            tile(im.crop((0,0,5400,2100)),0,0,3)
            for x,y,r,c in [(3740,3260,2,2),(1940,2465,1,1),(1940,3260,2,1),(140,2465,1,0),(140,3260,2,0)]:tile(im.crop((x,y,x+1520,y+678)),r,c)
        target=path.parent/'28_Target_Time.png'
        with Image.open(target) as im:tile(im.copy(),1,2,action=target)

    def start(self,kind):
        if self.started is not None:return
        symbol=self.symbol.get().strip(); source=None
        if kind=='market' and not symbol:return messagebox.showinfo(TITLE,'نام نماد را وارد کنید')
        if kind!='market':
            source=filedialog.askopenfilename(filetypes=[('ZIP','*.zip')] if kind=='zip' else [('TXT / CSV','*.txt *.csv')])
            if not source:return
        self.started=time.monotonic();self.stage='آغاز پردازش';self.progress.start()
        def worker():
            try:self.events.put(('done',process(kind,source,symbol,lambda msg:self.events.put(('stage',msg)))))
            except Exception:self.events.put(('error',traceback.format_exc()))
        threading.Thread(target=worker,daemon=True).start()

    def poll(self):
        try:
            while True:
                event,value=self.events.get_nowait()
                if event=='stage':self.stage=value;continue
                elapsed=int(time.monotonic()-self.started);self.started=None;self.progress.stop();self.progress.set(0)
                if event=='error':
                    self.status.configure(text=f'{self.stage} | پردازش پس از {elapsed} ثانیه متوقف شد')
                    log=ROOT/'Logs'/f'error_{time.time_ns()}.log'
                    try:
                        log.parent.mkdir(parents=True,exist_ok=True);log.write_text(self.stage+'\n'+value,encoding='utf-8-sig');where=str(log)
                    except OSError as err:where=str(err)
                    messagebox.showerror(TITLE,f'{self.stage}\n{value.strip().splitlines()[-1]}\n\nگزارش خطا:\n{where}');continue
                path,symbol=value;self.folder=path.parent;self.symbol.delete(0,'end');self.symbol.insert(0,symbol);self.display([path]);self.status.configure(text=f'پایان پردازش در {elapsed} ثانیه | {self.folder}')
        except queue.Empty:pass
        except Exception as exc:messagebox.showerror(TITLE,str(exc))
        finally:
            if self.started is not None:self.status.configure(text=f'{self.stage} | {int(time.monotonic()-self.started)} ثانیه')
            self.after(150,self.poll)

    def archive(self):
        if self.started is not None:return
        folders=sorted((p for p in ROOT.glob('*/*') if p.is_dir() and (p/'Audit').is_dir() and pictures(p)),key=lambda p:p.stat().st_mtime,reverse=True)
        if not folders:return messagebox.showinfo(TITLE,'هنوز گزارشی در آرشیو نیست')
        win=ctk.CTkToplevel(self);win.title('آرشیو');win.geometry('660x530');win.transient(self);win.grab_set()
        ctk.CTkLabel(win,text='نماد و تاریخ • جدیدترین اجرا در بالا',font=self.font).pack();runs=Listbox(win,height=6,exportselection=False);runs.pack(fill='x',padx=12)
        for p in folders:runs.insert('end',str(p.relative_to(ROOT)))
        ctk.CTkLabel(win,text='۱ تا ۸ تصویر را انتخاب کنید • کلیک برای افزودن یا حذف',font=self.font).pack();box=Listbox(win,selectmode='multiple',exportselection=False);box.pack(fill='both',expand=True,padx=12)
        files=[]
        def refresh(event=None):
            if not runs.curselection():return
            files[:]=pictures(folders[runs.curselection()[0]]);box.delete(0,'end')
            for p in files:box.insert('end',p.name)
            box.selection_set(0,min(3,len(files)-1))
        def show():
            chosen=[files[j] for j in box.curselection()];
            if not 1<=len(chosen)<=8:return messagebox.showwarning(TITLE,'از ۱ تا ۸ تصویر انتخاب کنید',parent=win)
            self.folder=chosen[0].parent;self.symbol.delete(0,'end');self.symbol.insert(0,self.folder.name.rsplit('_',1)[0]);win.destroy();self.display(chosen);self.status.configure(text='نمایش از آرشیو | '+str(self.folder))
        runs.bind('<<ListboxSelect>>',refresh);runs.selection_set(0);refresh();ctk.CTkButton(win,text='نمایش در صفحهٔ اصلی',command=show,font=self.font).pack(pady=8)
        def restore():
            folder=folders[runs.curselection()[0]];p=folder/'26_Multi_Timeframe.png'
            if not p.exists():return messagebox.showinfo(TITLE,'این اجرا فقط دادهٔ روزانه دارد',parent=win)
            self.folder=folder;self.symbol.delete(0,'end');self.symbol.insert(0,folder.name.rsplit('_',1)[0]);win.destroy();self.display([p]);self.status.configure(text=str(folder))
        ctk.CTkButton(win,text='بازگردانی نمای ترکیبی',command=restore,font=self.font).pack(pady=4)

    def launch(self,path):
        try:
            if sys.platform=='win32':os.startfile(str(path))
            else:subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open',str(path)])
        except OSError as exc:messagebox.showerror(TITLE,str(exc))

    def open_folder(self):
        ROOT.mkdir(exist_ok=True);self.launch(self.folder or ROOT)

if __name__=='__main__':
    ctk.set_appearance_mode('light');App().mainloop()
