"""Build the two daily books from completed bundles, without downloading data."""
import io
from pathlib import Path
import re
from PIL import Image
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


class PhotoPDF:
    # Stream JPEG objects to disk; keep only object offsets and page IDs in memory.
    def __init__(self, stream):
        self.f=stream; self.offsets={}; self.pages=[]
        stream.write(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')

    def obj(self, n, body):
        self.offsets[n]=self.f.tell(); self.f.write(f'{n} 0 obj\n'.encode()+body+b'\nendobj\n')

    def page(self, data, w, h):
        n=3+3*len(self.pages); self.pages.append(n)
        a,b=(842,595) if w>h else (595,842); k=min(a/w,b/h); x,y=w*k,h*k
        cmd=f'q {x:.4f} 0 0 {y:.4f} {(a-x)/2:.4f} {(b-y)/2:.4f} cm /I Do Q'.encode()
        self.obj(n,f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {a} {b}] /Resources << /XObject << /I {n+1} 0 R >> >> /Contents {n+2} 0 R >>'.encode())
        self.obj(n+1,f'<< /Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length {len(data)} >>\nstream\n'.encode()+data+b'\nendstream')
        self.obj(n+2,f'<< /Length {len(cmd)} >>\nstream\n'.encode()+cmd+b'\nendstream')

    def finish(self):
        self.obj(1,b'<< /Type /Catalog /Pages 2 0 R >>'); kids=' '.join(f'{n} 0 R' for n in self.pages)
        self.obj(2,f'<< /Type /Pages /Kids [{kids}] /Count {len(self.pages)} >>'.encode()); start=self.f.tell(); count=len(self.offsets)+1
        self.f.write(f'xref\n0 {count}\n0000000000 65535 f \n'.encode())
        for n in range(1,count): self.f.write(f'{self.offsets[n]:010d} 00000 n \n'.encode())
        self.f.write(f'trailer\n<< /Size {count} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode())


def rtl(doc,text,title=False):
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    p._p.get_or_add_pPr().append(OxmlElement('w:bidi'));r=p.add_run(text);r.bold=title
    props=r._r.get_or_add_rPr();r.font.name='Tahoma';props.rFonts.set(qn('w:cs'),'Tahoma');props.append(OxmlElement('w:rtl'))
    size=OxmlElement('w:szCs');size.set(qn('w:val'),'32' if title else '22');props.append(size)
    if title: props.append(OxmlElement('w:bCs'))
    return p


def analysis(target):
    source,=target.glob('*_Integrated_Report.docx'); groups={};key=None
    for p in Document(source).paragraphs:
        t=p.text.strip(); m=re.match(r'^(\d+)\s*/\s*(.+)',t)
        if m: key=int(m[1]);groups[key]=[m[2]]
        elif key is not None and t and t!='خوانش نمودار':groups[key].append(t)
    keep=[groups[k] for k in (1,4,3,2,10) if k in groups and len(groups[k])>1]
    if not keep: raise ValueError(f'No analysis found: {source.name}')
    return keep


def books(folder, rows):
    word=Document();section=word.sections[0];section.top_margin=section.bottom_margin= Inches(.6)
    with (folder/'All-Photos.tmp').open('wb') as stream:
        pdf=PhotoPDF(stream)
        from market_overview import render
        for n,overview in enumerate(render(folder,rows)):
            if n:word.add_page_break()
            with (Image.open(overview) if isinstance(overview,Path) else overview) as im:
                w,h=im.size;buf=io.BytesIO();im.save(buf,'JPEG',quality=95,subsampling=0);pdf.page(buf.getvalue(),w,h)
                buf.seek(0);k=min(6/w,8.4/h);word.add_picture(buf,width= Inches(w*k),height= Inches(h*k))
        for i,(symbol,target) in enumerate(rows):
            paths=sorted(p for p in folder.iterdir() if p.name.startswith(target.name+'-') and re.fullmatch(r'0[1-4]-.+\.png',p.name[len(target.name)+1:]))
            if len(paths)!=4:raise ValueError('Incomplete photo set: '+target.name)
            for j,path in enumerate(paths):
                heading=rtl(word,f'{symbol}  |  '+('ساختار قیمت','مسیر بلندمدت','امواج لگاریتمی','اطلس نمودارها')[j],True)
                heading.paragraph_format.page_break_before=True
                with Image.open(path) as im:
                    im.thumbnail((3000,3000),Image.Resampling.LANCZOS);w,h=im.size;buf=io.BytesIO();im.convert('RGB').save(buf,'JPEG',quality=92,subsampling=0)
                pdf.page(buf.getvalue(),w,h);buf.seek(0);k=min(6/w,8.2/h);word.add_picture(buf,width= Inches(w*k),height= Inches(h*k))
            rtl(word,'گزارش تحلیلی '+symbol,True)
            for group in analysis(target):
                rtl(word,group[0],True)
                for line in group[1:]:rtl(word,line)
        pdf.finish()
    from word_direction import apply
    apply(word).save(str(folder/'Analysis.tmp'));(folder/'Analysis.tmp').replace(folder/'Analysis-RTL.docx');(folder/'All-Photos.tmp').replace(folder/'All-Photos.pdf')
