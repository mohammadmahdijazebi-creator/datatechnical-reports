from pathlib import Path
import os, shutil, subprocess


def convert(docx):
    src = Path(docx).resolve()
    pdf = src.with_suffix('.pdf')
    office = shutil.which('soffice') or shutil.which('libreoffice')
    for key in ('ProgramW6432','ProgramFiles','ProgramFiles(x86)','LOCALAPPDATA'):
        if not office and os.environ.get(key):
            for sub in ('LibreOffice/program','Programs/LibreOffice/program'):
                exe = Path(os.environ[key])/sub/'soffice.exe'
                if exe.is_file():
                    office = str(exe); break
    if office:
        # Use ASCII basenames even when the public report name is Persian.
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            stage=Path(tmp).resolve(); draft=stage/'report.docx'; shutil.copyfile(src,draft)
            result=subprocess.run([office,'-env:UserInstallation='+(stage/'profile').as_uri(),'--headless','--convert-to','pdf:writer_pdf_Export','--outdir',str(stage),str(draft)],capture_output=True,text=True,timeout=300)
            if result.returncode or not (stage/'report.pdf').is_file():raise RuntimeError('LibreOffice conversion failed: '+(result.stdout+result.stderr)[-1000:])
            shutil.copyfile(stage/'report.pdf',pdf)
    elif os.name == 'nt':
        script = '''$ErrorActionPreference='Stop'
$word=$null
$doc=$null
try {
 $word=New-Object -ComObject Word.Application
 $word.Visible=$false
 $word.DisplayAlerts=0
 $doc=$word.Documents.Open($env:SAT_DOCX,$false,$true)
 $doc.ExportAsFixedFormat($env:SAT_PDF,17)
} finally {
 if ($doc) {$doc.Close(0)}
 if ($word) {$word.Quit()}
}'''
        subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],env=dict(os.environ,SAT_DOCX=str(src),SAT_PDF=str(pdf)),check=True,timeout=180)
    else:
        raise RuntimeError('برای تبدیل به PDF به Word دسکتاپ در ویندوز یا LibreOffice نیاز است.')
    with pdf.open('rb') as f:
        if f.read(5)!=b'%PDF-': raise RuntimeError('فایل PDF معتبر ساخته نشد')
    return pdf
