"""Apply Persian direction to generated Word reports (including new paragraphs)."""
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def flag(parent, tag, before, **attrs):
    key=qn('w:'+tag); item=parent.find(key)
    if item is None: item=OxmlElement('w:'+tag)
    else: parent.remove(item)
    parent.insert_element_before(item,*('w:'+name for name in before.split()))
    for k,v in attrs.items():item.set(qn('w:'+k),v)


def paragraph(pr):
    flag(pr,'bidi','adjustRightInd snapToGrid spacing ind contextualSpacing mirrorIndents suppressOverlap jc textDirection textAlignment outlineLvl rPr sectPr',val='1')
    flag(pr,'jc','textDirection textAlignment outlineLvl rPr sectPr',val='start')


def run(pr):
    flag(pr,'rtl','cs em lang eastAsianLayout specVanish oMath',val='1')
    flag(pr,'lang','eastAsianLayout specVanish oMath',val='fa-IR',bidi='fa-IR')
    # Older generators appended complex-script size/bold after the RTL flag.
    for name,before in [('szCs','highlight u effect bdr shd fitText vertAlign rtl cs em lang'),('bCs','i iCs caps smallCaps strike color sz szCs rtl cs lang')]:
        if pr.find(qn('w:'+name)) is not None:flag(pr,name,before)


def apply(doc):
    normal=doc.styles['Normal'].element
    paragraph(normal.get_or_add_pPr());run(normal.get_or_add_rPr())
    for sec in doc.sections:flag(sec._sectPr,'bidi','rtlGutter docGrid printerSettings sectPrChange',val='1')
    for p in doc.paragraphs:
        pr=p._p.get_or_add_pPr();paragraph(pr)
        for r in p.runs:
            if r.text:run(r._r.get_or_add_rPr())
    return doc
