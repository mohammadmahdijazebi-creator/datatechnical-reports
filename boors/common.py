from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from datetime import date
import jdatetime
from bidi.algorithm import get_display
import arabic_reshaper
from zoneinfo import ZoneInfo
from datetime import datetime

def analysis_day():return datetime.now(ZoneInfo('Asia/Tehran')).date()
def fa(s):return get_display(arabic_reshaper.reshape(s))
ROOT=Path(__file__).resolve().parent
HANDLE='@CharsooyeBazarBourse'
def jalali(s):return jdatetime.date.fromgregorian(date=date.fromisoformat(str(s)[:10])).strftime('%Y/%m/%d')
def font(size):return ImageFont.truetype(str(ROOT/'Vazir.ttf'),size,layout_engine=ImageFont.Layout.BASIC)
def badge(d,x,y,r,color):
    d.ellipse((x-r,y-r,x+r,y+r),fill=color)
    d.polygon([(x+r*a/15,y+r*b/15) for a,b in [(-10,0),(10,-8),(7,8),(0,4),(-3,7),(-3,2),(6,-5),(-5,1)]],fill='white')

names=dict(AHROM='اهرم',SHASTA='شستا',TEPIX='شاخص کل',BOURSE='بورس',KALA='کالا',FEMELI='فملی',FEOLAD='فولاد',FEOLAY='فولای',FARABOURSE='فرابورس',TALA='طلا',Tala18Geram='طلای ۱۸ عیار',Tala24Geram='طلای ۲۴ عیار')
