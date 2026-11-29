from pathlib import Path
import csv, math, shutil, subprocess, sys, json
from datetime import datetime
import numpy as np
base=Path(__file__).resolve().parent;root=base.parent;work=root/'work';work.mkdir(exist_ok=True);sys.path.insert(0,str(base/'Ichimoku_SAT_v4_Circular'));from integration import generate_bundle
names={'TEPIX':'شاخص کل','FEMELI':'فملی','SHASTA':'شستا'}
def prepare(f):
 with f.open(encoding='utf-8-sig') as g:hdr,*rows=csv.reader(g)
 s=rows[0][0].split('_')[0];name=names.get(s,s);assert all(r[0]==rows[0][0] for r in rows);dates=[datetime.strptime(r[2],'%Y%m%d') for r in rows];assert all(a<b for a,b in zip(dates,dates[1:]));tag=s+'_'+rows[-1][2];w=work/tag;w.mkdir(exist_ok=True);changes=[];sat=[];original=[r[4:8] for r in rows];a=np.array([[float(x) if x.strip() and x.replace('.','',1).isdigit() else np.nan for x in v] for v in original]);mask=~np.isfinite(a)|(a<=0);x=np.arange(len(rows));
 for k in range(4):
  m=mask[:,k];a[m,k]=np.interp(x[m],x[~m],a[~m,k]) if m.any() else []
 vol=np.array([float(r[8]) if r[8].strip() else np.nan for r in rows]);missing=~np.isfinite(vol)|(vol<0)
 if missing.any():
  if missing.all():raise ValueError('No usable volume observations')
  vol[missing]=np.rint(np.interp(x[missing],x[~missing],vol[~missing]))
 with (w/'volume_audit.csv').open('w',newline='',encoding='utf-8-sig') as g:
  writer=csv.writer(g);writer.writerow(['line','date','original','analytical_estimate','method']);writer.writerows([i+2,rows[i][2],rows[i][8],int(vol[i]),'linear_by_row'] for i in x[missing])
 for i,(r,dt) in enumerate(zip(rows,dates)):
  if missing[i]:r[8]=str(int(vol[i]))
  o,h,l,c=a[i];v=[o,max(h,l,o,c),min(h,l,o,c),c];reason='interpolated' if mask[i].any() else 'envelope';
  if mask[i].any() or list(a[i])!=v:
   changes.append([i+2,r[2],*original[i],*v,reason]);r[4:8]=[str(z) for z in v]
  sat.append([dt.date().isoformat(),'00:00:00',*v,float(r[8])]);
 with (w/'input.txt').open('w',newline='',encoding='utf8') as g:wr=csv.writer(g);wr.writerow(hdr);wr.writerows(rows)
 with (w/'repair.csv').open('w',newline='',encoding='utf-8-sig') as g:wr=csv.writer(g);wr.writerow('line date old_O old_H old_L old_C new_O new_H new_L new_C method'.split());wr.writerows(changes)
 return s,name,tag,w,sat,len(changes)
def main():
 import argparse
 parser=argparse.ArgumentParser(); parser.add_argument('--full',action='store_true',help='Generate the complete 26-file report instead of the default five files');full=parser.parse_args().full
 jobs=[prepare(f) for f in sorted((root/'inputs').glob('*.txt'))];(work/'jobs.json').write_text(json.dumps({s:[name,str(w/'input.txt')] for s,name,tag,w,rows,n in jobs}),encoding='utf8');subprocess.run([sys.executable,str(base/'make_structures.py')],check=True)
 for s,name,tag,w,rows,n in jobs:
  if not full:
   out=root/'Outputs5'/tag;out.mkdir(exist_ok=True,parents=True)
   subprocess.run([sys.executable,str(base/'build_report.py'),str(w/'input.txt'),'--symbol',s,'--out',str(w/'fib')],check=True)
   shutil.copy(base/'output'/f'{s}_Structure.png',out/'00_Structure.png')
   for filename in ['01_Price_Confluence.png','02_Combined_Time_Confluence.png','03_Regression_Fibonacci.png',f'{s}_Ali_Jazebi_Report.docx']:shutil.copy(w/'fib'/filename,out/filename)
   if len(list(out.iterdir()))!=5:raise RuntimeError(f'Unexpected file count: {out}')
   continue
  out=root/'Outputs'/tag;out.mkdir(exist_ok=True,parents=True);paths,note=generate_bundle({'1day':rows},{'1day'},name,w);src=paths[0].parent;assert len(list(src.iterdir()))==18,note;shutil.copytree(src,out,dirs_exist_ok=True);subprocess.run([sys.executable,str(base/'build_report.py'),str(w/'input.txt'),'--symbol',s,'--out',str(w/'fib')],check=True);shutil.copy(base/'output'/f'{s}_Structure.png',out/'00_Structure.png');
  for p in (w/'fib').glob('*.png'):shutil.copy(p,out)
  from visuals import finish
  finish(s,name,tag,w,out,rows,n);assert len(list(out.iterdir()))==26
if __name__=='__main__':main()
