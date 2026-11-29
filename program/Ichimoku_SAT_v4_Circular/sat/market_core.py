import json, math, sqlite3
from datetime import datetime, timezone
from urllib.request import Request, urlopen

BASE = 'https://cdn.tsetmc.com/api/'
PATHS = {'overview': 'MarketData/GetMarketOverview/1', 'watch': 'ClosingPrice/GetMarketWatch'}

def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)

def fetch(kind):
    with urlopen(Request(BASE + PATHS[kind], headers={'Accept':'application/json', 'User-Agent':'SAT/0.2'}), timeout=20) as r:
        data = json.load(r)
    key = 'marketOverview' if kind == 'overview' else 'marketwatch'
    value = data.get(key)
    if not isinstance(value, dict if kind == 'overview' else list) or not value:
        raise ValueError('پاسخ خالی یا ساختار نامعتبر')
    return value

def stocks(rows):
    # Conservative scope: ordinary IRO1/IRO3 equities only; not all market instruments.
    result = []
    seen = set()
    for r in rows:
        if not isinstance(r, dict): continue
        code = str(r.get('insCode', ''))
        if not str(r.get('insID','')).startswith(('IRO1','IRO3')) or not code or code in seen: continue
        seen.add(code)
        last, previous = r.get('pdv'), r.get('py')
        if not number(last) or not number(previous) or previous <= 0 or last <= 0: continue
        if not number(r.get('ztt')) or r['ztt'] <= 0: continue
        result.append(dict(symbol=str(r.get('lva','')).strip(), name=str(r.get('lvc','')).strip(),
            last=last, change=(last/previous-1)*100, value=r.get('qtc') if number(r.get('qtc')) else None,
            volume=r.get('qtj') if number(r.get('qtj')) else None, time=r.get('hEven'), day=r.get('dEven')))
    return result

def store(path, kind, data):
    stamp = datetime.now(timezone.utc).isoformat()
    day = None
    if kind == 'overview':
        day = str(data.get('marketActivityDEven',0))
        try: datetime.strptime(day,'%Y%m%d')
        except ValueError: day = None
    # Unknown watch date remains NULL; never borrow another endpoint's date.
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE IF NOT EXISTS samples(id INTEGER PRIMARY KEY, kind TEXT, day TEXT, received TEXT, payload TEXT)')
        db.execute('CREATE INDEX IF NOT EXISTS sample_kind_day ON samples(kind,day)')
        payload = json.dumps(data,ensure_ascii=False,allow_nan=False)
        prev = db.execute('SELECT payload FROM samples WHERE kind=? ORDER BY id DESC LIMIT 1',(kind,)).fetchone()
        if not prev or prev[0] != payload:
            db.execute('INSERT INTO samples(kind,day,received,payload) VALUES(?,?,?,?)',(kind,day,stamp,payload))
    return stamp

def history(path):
    with sqlite3.connect(path) as db:
        rows = db.execute("SELECT day,payload FROM samples WHERE kind='overview' AND day IS NOT NULL ORDER BY id").fetchall()
    daily = {}
    for day,payload in rows:
        daily[day] = json.loads(payload)
    return sorted(daily.items())[-90:]
