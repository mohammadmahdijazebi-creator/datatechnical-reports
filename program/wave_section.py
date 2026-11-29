import json, shutil
from adaptive_waves import analyze, plt, fa, F, fmt


def section(symbol, work, out):
    folder = work / 'waves'
    analyze(work / 'input.txt', folder)
    info = json.loads((folder / (symbol + '.json')).read_text(encoding='utf8'))
    dest = out / '27_Log_Waves.png'
    title = 'امواج الیوت و سناریوی لگاریتمی'
    if 'log_panel' not in info:
        msg = f"پیوت‌های تأییدشده: {info['macro']} اصلی و {info['micro']} فرعی؛ برای شمارش کافی نیست."
        fig = plt.figure(figsize=(12, 4))
        fig.text(.5,.55,fa(symbol+' | '+title),ha='center',fontproperties=F,fontsize=20)
        fig.text(.5,.35,fa(msg),ha='center',fontproperties=F,fontsize=14)
        fig.savefig(dest, dpi=150); plt.close(fig)
        return title, msg, 'به همین دلیل مسیر آینده یا هدف قیمت رسم نشده است.'
    shutil.copy2(folder / (symbol + '.png'), dest)
    panel = info['log_panel']
    count = panel['count']
    phase = f'ساختار تا موج {count} با پیوت‌ها سازگار است' if count else 'تفکیک موج ۱ از A با پیوت‌های موجود قطعی نیست'
    a = f"{phase}. آخرین پایانی {fmt(info['last_close'])} و سطح ابطال مسیر {fmt(panel['invalidation'])} است."
    b = 'مسیر خط‌چین سناریویی مشروط است، نه زمان‌بندی تحقق هدف.'
    if info['assumed_scale_break']:
        b += ' پیش از اتکا به اهداف طلا، فرض تغییر مقیاس ۱۰ به ۱ را با تاریخچهٔ تعدیل‌شده بررسی کنید.'
    return title, a, b
