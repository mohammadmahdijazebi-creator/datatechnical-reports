from pathlib import Path
import os, shutil, subprocess, tempfile
from docx import Document
from docx.oxml import OxmlElement,parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from fix_rtl import fix_document
from PIL import Image
base=Path(__file__).resolve().parent
out=base.parent/'Outputs'
files=['کالا_Dashboard.png','27_Log_Waves.png','26_KALA_Cash_Long_Term.png','00_Structure.png','03_Regression_Fibonacci.png','02_Combined_Time_Confluence.png','01_Price_Confluence.png']+['کالا_SAT_'+s for s in ['06_Cash_Wave_Targets.jpg','07_Equilibrium.png','04_Combined_Time.jpg','05_Neely_Channel.jpg','01_Chart.jpg','03_Tenkan_9_7_3.jpg','10_Divergence_Heatmap.jpg','09_Ichimoku_Regression.jpg']]
def prop(el,name,val):
 t=OxmlElement('w:'+name);t.set(qn('w:val'),str(val));el.append(t)
def text(p,s,size,color,bold=False):
 p.alignment=A.RIGHT;prop(p._p.get_or_add_pPr(),'bidi',1);r=p.add_run(s);r.font.name='Vazir';r.font.size=Pt(size);r.font.color.rgb=RGBColor.from_string(color);r.bold=bold;rp=r._r.get_or_add_rPr();rp.rFonts.set(qn('w:cs'),'Vazir');prop(rp,'rtl',1);prop(rp,'szCs',size*2);prop(rp,'bCs',int(bold));p.paragraph_format.space_after=Pt(4);p.paragraph_format.line_spacing=1.13

def main(out,name,s,date,blocks):
 files=[(f.replace('کالا',name) if 'کالا' in f else f.replace('KALA',s)) for f in globals()['files']]
 doc=Document();sec=doc.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7);sec.left_margin=sec.right_margin=Cm(1.5);sec.top_margin=Cm(2);sec.bottom_margin=Cm(1.7);sec.header_distance=Cm(.7);sec.footer_distance=Cm(.65)
 hp=sec.header.paragraphs[0];text(hp,name+'   /   گزارش تحلیل تصویری بازار سرمایه   - علی جاذبی',10,'205969',True)
 wm=hp.add_run();wm._r.append(parse_xml('''<w:pict xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:v="urn:schemas-microsoft-com:vml"><v:shape id="Watermark" type="#_x0000_t136" style="position:absolute;width:170pt;height:32pt;rotation:345;mso-position-horizontal:center;mso-position-horizontal-relative:page;mso-position-vertical:absolute;mso-position-vertical-relative:page;margin-top:694pt;z-index:-251654144" fillcolor="#e5edef" stroked="f"><v:path textpathok="t"/><v:textpath on="t" fitshape="t" style="font-family:Arial" string="Ali Jazebi"/></v:shape></w:pict>'''))
 fp=sec.footer.paragraphs[0];text(fp,f'{name}   /   آخرین مشاهده: {date}     •     تحلیل مشروط، نه توصیهٔ معامله',9,'537279');doc.core_properties.author='علی جاذبی';doc.core_properties.title=name+' | گزارش تحلیل تصویری'
 assert len(blocks)==len(files)==15
 for i,(name,block) in enumerate(zip(files,blocks),1):
  title,a,b=block.splitlines();p=doc.add_paragraph();p.paragraph_format.page_break_before=i>1;text(p,str(i).zfill(2).translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))+'   /   '+title,17,'12384F',True)
  p=doc.add_paragraph();p.alignment=A.CENTER;p.paragraph_format.space_after=Pt(5);img=out/name
  with Image.open(img) as im:w,h=im.size
  p.add_run().add_picture(str(img),width=Cm(min(18,15.8*w/h)));text(doc.add_paragraph(),'خوانش نمودار',11,'10766C',True);text(doc.add_paragraph(),a,11,'19364A');text(doc.add_paragraph(),b,11,'19364A')
 from pdf_tools import convert
 with tempfile.TemporaryDirectory() as t:
  t=Path(t);f=t/f'{s}_Integrated_Report.docx';doc.save(t/'draft.docx');fix_document(t/'draft.docx',f);pdf=convert(f);assert pdf.stat().st_size>10000;shutil.copy2(f,out/f.name);shutil.copy2(pdf,out/pdf.name)
if __name__=='__main__':main()
