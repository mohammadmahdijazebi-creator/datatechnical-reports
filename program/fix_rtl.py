"""Normalize paragraph direction without changing text, pictures or page setup."""
from pathlib import Path
from zipfile import ZipFile
from lxml import etree
import argparse

W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
def q(s): return '{'+W+'}'+s

def fix_document(source, destination):
    source, destination=Path(source),Path(destination)
    with ZipFile(source) as zin:
        entries=[(info,zin.read(info.filename)) for info in zin.infolist()]
    count=0
    with ZipFile(destination,'w') as zout:
        for info,data in entries:
            if info.filename=='word/document.xml' or (info.filename.startswith(('word/header','word/footer')) and info.filename.endswith('.xml')):
                root=etree.fromstring(data)
                for p in root.iter(q('p')):
                    if not ''.join(p.itertext()).strip() or not p.findall('.//'+q('t')): continue
                    pr=p.find(q('pPr'))
                    if pr is None: pr=etree.Element(q('pPr'));p.insert(0,pr)
                    for name in ('bidi','jc'):
                        for el in list(pr.findall(q(name))):pr.remove(el)
                    # OOXML schema order: bidi precedes spacing, ind, jc and rPr.
                    bidi=etree.Element(q('bidi'));bidi.set(q('val'),'1')
                    later={'adjustRightInd','snapToGrid','spacing','ind','contextualSpacing','mirrorIndents','suppressOverlap','jc','textDirection','textAlignment','textboxTightWrap','outlineLvl','divId','cnfStyle','rPr','sectPr','pPrChange'}
                    idx=next((i for i,e in enumerate(pr) if etree.QName(e).localname in later),len(pr));pr.insert(idx,bidi)
                    jc=etree.Element(q('jc'));jc.set(q('val'),'start') # logical start is right for RTL paragraphs
                    after={'textDirection','textAlignment','textboxTightWrap','outlineLvl','divId','cnfStyle','rPr','sectPr','pPrChange'}
                    idx=next((i for i,e in enumerate(pr) if etree.QName(e).localname in after),len(pr));pr.insert(idx,jc)
                    count+=1
                data=etree.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
            zout.writestr(info,data)
    return count

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('source');ap.add_argument('destination');a=ap.parse_args()
    print('RTL paragraphs:',fix_document(a.source,a.destination))
