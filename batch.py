"""Release archive builder. CI persists the cursor only after artifact upload."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import tempfile
import traceback

from inventory import inventory
from package_reports import bundle, finish  # also configures program import path
from studio_service import single
from full26 import build


def run():
    archive = Path('input.rar')
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    statefile = Path('market-progress') / (digest + '.json')
    statefile.parent.mkdir(exist_ok=True)
    legacy = Path('file-progress.json')
    state = json.loads(statefile.read_text()) if statefile.exists() else {}
    if not state and legacy.exists():
        old = json.loads(legacy.read_text())
        if (old.get('active') or {}).get('sha') == digest:
            state['next'] = old['active']['next']
    if state.get('complete'):
        print('This archive has already been checked.'); return
    limit = int(os.environ.get('BATCH_SIZE') or 3)
    if not 1 <= limit <= 50: raise ValueError('BATCH_SIZE must be 1..50')
    root = Path.cwd()
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        date, rows, excluded = inventory(archive, Path(tmp)/'inputs')
        start = state.get('next', 0)
        if not 0 <= start <= len(rows): raise ValueError('Invalid cursor')
        end = min(start + limit, len(rows))
        iso = f'{date[:4]}-{date[4:6]}-{date[6:]}'
        deliveries, failed, short = [], [], []
        for i in range(start, end):
            label, name, path = rows[i]
            with tempfile.TemporaryDirectory(dir=tmp) as work:
                stage = Path(work)/'package'
                try:
                    data, _ = single(path)
                    if len(data['1day']) < 52:
                        short.append(name); continue
                    (_, image), _ = build(data, label, Path(work)/'build', print)
                    _, target = bundle(image.parent, label, stage, iso, i+1)
                except (MemoryError, OSError) as exc:
                    if isinstance(exc, MemoryError) or exc.errno in (28, 12, 30): raise
                    traceback.print_exc(); failed.append([name, str(exc)[-1500:]]); continue
                except Exception as exc:
                    traceback.print_exc(); failed.append([name, str(exc)[-1500:]]); continue
                dest = root/target.relative_to(stage)
                dest.parent.mkdir(parents=True, exist_ok=True); target.rename(dest)
                shutil.copytree(stage/'Four-Photos', root/'Four-Photos', dirs_exist_ok=True)
                deliveries.append((label, dest))
        finish(root, iso, deliveries)
        info = dict(date=date, sha=digest, start=start, next=end, total=len(rows), built=len(deliveries), failed=failed, short_history=short, excluded=excluded)
        Path('batch-info.json').write_text(json.dumps(info, ensure_ascii=False, indent=2))
        state.setdefault('failed', []).extend(failed)
        state.update(next=end, total=len(rows), complete=end == len(rows))
        statefile.write_text(json.dumps(state, ensure_ascii=False, indent=2))
        print(f'Checked {end}/{len(rows)}; built {len(deliveries)}; failed {len(failed)} in this batch')

if __name__ == '__main__': run()
