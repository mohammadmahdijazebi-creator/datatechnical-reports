from pathlib import Path
import json
j=json.loads((Path(__file__).resolve().parents[1]/'work/jobs.json').read_text(encoding='utf8'));NAMES={s:v[0] for s,v in j.items()}
def inputs():return {s:Path(v[1]) for s,v in j.items()}
