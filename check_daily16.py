"""Offline single-symbol smoke test. No Telegram, git or workflow calls."""
from pathlib import Path
import argparse
import tempfile
import shutil
from zipfile import ZipFile
from PIL import Image
from archive_photos import package, names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--symbol')
    args = parser.parse_args()
    label = args.symbol or args.source.stem.split('_')[0]
    if not label or any(c in label for c in '/\\:*?"<>|'):
        parser.error('Invalid symbol')
    if args.output.exists():
        parser.error('Use a new output directory')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        target = Path(tmp)/'Ready-to-Send'/'daily'/('001-'+label)
        if not package(args.source,label,target):
            parser.error('Need at least 52 daily bars')
        for name in names(label):
            path=target/name
            if path.suffix=='.jpg':
                with Image.open(path) as image:
                    image.verify()
            else:
                with ZipFile(path) as book:
                    if book.testzip() or 'xl/workbook.xml' not in book.namelist():
                        raise ValueError('Invalid XLSX')
        target.rename(args.output)
    print('Verified four images and one workbook:',args.output)


if __name__=='__main__':
    main()
