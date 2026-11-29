"""Create one dark market atlas from the nine Studio chart images (same export layout).
Usage: python image_atlas.py INPUT_FOLDER --symbol NAME --out NEW.png
Dependencies: Pillow>=10, numpy. Persian titles require a RAQM-enabled Pillow build.
No OCR or model inference: values and scenarios are copied as image regions.
"""
import argparse
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, features

keys=['00_structure','01_price_confluence','02_combined_time_confluence','03_regression_fibonacci','sat_04_combined_time','sat_05_neely_channel','sat_06_cash_wave_targets','cash_long_term','27_log_waves']
labels=['ساختار و مرز ابطال','هم‌پوشانی قیمت','هم‌پوشانی زمان','رگرسیون و فیبوناچی','قیمت، مومنتوم و حجم','کانال فرضی نیلی','اهداف مشروط موجی','موج‌شماری بلندمدت','مسیر مشروط لگاریتمی']

def tone(im):
    # Reverse luminance while retaining hue: red levels remain red, green stays green.
    # Process strips to bound temporary array memory on Windows.
    result=Image.new('RGB',im.size)
    for y in range(0,im.height,128):
        box=(0,y,im.width,min(y+128,im.height))
        result.paste(_strip(im.crop(box)),box[:2])
    return result

def _strip(im):
    a=np.asarray(im.convert('RGB'),dtype=np.float32)/255
    lum=a @ np.array([.299,.587,.114],np.float32)
    shade=(1-lum)[...,None]
    rgb=np.array([13,29,44])+shade*np.array([212,207,193])+(a-lum[...,None])*220
    return Image.fromarray(np.uint8(np.clip(rgb,0,255)))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);p.add_argument('--symbol',required=True);p.add_argument('--out',required=True,type=Path);p.add_argument('--font');a=p.parse_args()
    if a.out.exists():p.error('Output exists. Choose a new filename.')
    raqm=features.check('raqm')
    if not raqm:
        import arabic_reshaper
        from bidi.algorithm import get_display
    font=next((x for x in [a.font,'C:/Windows/Fonts/tahoma.ttf','/usr/share/fonts/truetype/tahoma.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','/System/Library/Fonts/Supplemental/Arial Unicode.ttf'] if x and Path(x).is_file()),None)
    if not font:p.error('Provide a Persian font with --font PATH')
    @lru_cache(None)
    def f(s):return ImageFont.truetype(font,s)
    imgs=[]
    for k in keys:
        hits=[x for x in a.folder.iterdir() if k in x.stem.lower() and x.suffix.lower() in {'.webp','.png','.jpg','.jpeg'}];
        if len(hits)!=1:p.error(f'Expected one {k} image, found {len(hits)}. Use a folder for one symbol only.')
        with Image.open(hits[0]) as im:imgs.append(tone(ImageOps.exif_transpose(im)))
    W=3072; out=Image.new('RGB',(W,4070),'#071522');d=ImageDraw.Draw(out)
    def text(x,y,t,s,c='#e4edf5',rtl=True):
        if rtl and not raqm:t=get_display(arabic_reshaper.reshape(t))
        d.text((x,y),t,font=f(s),fill=c,anchor='rt' if rtl else 'lt',direction=('rtl' if rtl else 'ltr') if raqm else None)
    def card(x,y,w,h,title,num,col):
        d.rounded_rectangle((x,y,x+w,y+h),22,fill='#0d1d2c',outline='#354a60',width=3);text(x+w-24,y+21,title,36,col);text(x+24,y+24,num,25,col,False)
    def paste(im,box,crop=None):
        if crop:im=im.crop(tuple(round(v*im.size[j%2]) for j,v in enumerate(crop)))
        x,y,w,h=box;im=ImageOps.contain(im,(w,h),Image.Resampling.LANCZOS);out.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2))
    mint='#65debe';gold='#f4bd68';blue='#85cfff';rose='#ff989c'
    text(3020,42,a.symbol+' | جمع‌بندی ترکیبی تحلیل تکنیکال - علی جاذبی',63);text(52,48,'AJ   /   MARKET ATLAS',36,blue,False)
    text(3020,142,'نمای روزانه   /   ساختار، قیمت و زمان',34,'#9db0c1');text(52,152,'01     /     EQUITY RESEARCH',24,'#9db0c1',False)
    card(48,228,2040,1270,'کانال قیمت و نقاط ساختاری','01   /   PRICE CHANNEL',blue);paste(imgs[1],(76,318,1984,1150),(.045,.117,.773,.851))
    mark=Image.new('RGBA',(480,110));ImageDraw.Draw(mark).text((0,0),'Ali Jazebi',font=f(88),fill=(220,240,255,45));out.paste(mark,(470,750),mark)
    card(2118,228,906,900,'حمایت‌ها و مقاومت‌های فیبوناچی','02',mint);paste(imgs[1],(2145,309,852,790),(.786,.14,.961,.82))
    card(2118,1150,906,348,'پنجره‌های زمانی','03',gold);paste(imgs[2],(2150,1223,841,240),(.77,.503,.962,.729))
    text(3020,1555,'نقشه‌های مکمل | شواهد هر روش را جدا بخوانید',46);text(50,1562,'02     /     SOURCE PLATES',29,blue,False)
    # Each source remains visible in full, including axes and conditional assumptions.
    for j,(im,label) in enumerate(zip(imgs,labels)):
        row,col=divmod(j,3);x=48+(2-col)*1000;y=1650+row*770
        card(x,y,976,744,label,f'{j+1:02}',[blue,mint,gold,rose][j%4]);paste(im,(x+12,y+80,952,650))
    text(3020,3986,'سناریوها مشروط‌اند؛ پنجرهٔ زمانی جهت حرکت را تعیین نمی‌کند. این تصویر سیگنال معامله نیست.',34,'#aec0cf');text(50,3990,'ALI JAZEBI    /    MARKET ATLAS',25,blue,False)
    with a.out.open('xb') as stream:out.save(stream,'PNG')
if __name__=='__main__':main()
