"""Persian on-image callouts only; does not alter calculations or reports."""
import numpy as np
import arabic_reshaper
from bidi.algorithm import get_display
from matplotlib.font_manager import FontProperties, fontManager
from matplotlib.patches import ConnectionPatch


def fa(text):
    text=str(text).translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))
    return '\n'.join(get_display(arabic_reshaper.reshape(line)) for line in text.split('\n'))


def annotate_dashboard(fig, axes, panels, d, mode, n):
    available={f.name for f in fontManager.ttflist}
    family=next((f for f in ['Vazir','Tahoma','DejaVu Sans'] if f in available),'DejaVu Sans')
    font=FontProperties(family=family)
    for panel in panels:panel.set_axis_off()
    def card(panel,y,title,body,color):
        panel.text(.97,y,fa(title),ha='right',va='top',fontproperties=font,fontsize=17,color=color,weight='bold',transform=panel.transAxes)
        gap=.09 if panel is panels[0] else (.17 if panel is panels[1] else .25)
        panel.text(.97,y-gap,fa(body),ha='right',va='top',fontproperties=font,fontsize=12.5,linespacing=1.8,color='#edf5ff',transform=panel.transAxes,
                   bbox=dict(boxstyle='round,pad=.8',facecolor='#0a2039',edgecolor=color,linewidth=1.6))
    def arrow(panel,y,ax,point,color):
        con=ConnectionPatch(xyA=(.38,y),coordsA=panel.transAxes,xyB=point,coordsB=ax.transData,arrowstyle='-|>',mutation_scale=18,lw=1.8,color=color,alpha=.9)
        fig.add_artist(con)
        ax.scatter(*point,s=90,facecolors='none',edgecolors=color,lw=2,zorder=10)
    p=float(d['c'].iloc[-1]);a=float(d['a'].iloc[-27]);b=float(d['b'].iloc[-27]);lo,hi=sorted([a,b])
    distance=100*(p/b-1);f=d['future'];best=int(np.argmin(abs(f)))+1
    position='بالای ابر' if p>hi else ('پایین ابر' if p<lo else 'داخل ابر')
    upper=d['fit'][-1]+2*d['sigma'];lower=d['fit'][-1]-2*d['sigma']
    reg='بالای کانال' if p>upper else ('پایین کانال' if p<lower else 'داخل کانال')
    card(panels[0],.98,'موقعیت فعلی قیمت',f'آخرین پایانی: {p:,.2f}\nقیمت {position} و {reg} رگرسیون است.\nفاصله از اسپن بی فعلی: {distance:+.2f} درصد\nتنکنسن: {d["t"].iloc[-1]:,.2f}  |  کیجونسن: {d["k"].iloc[-1]:,.2f}\nمرزهای ابر امروز: {lo:,.2f} تا {hi:,.2f}\nخط نقطه‌چین سفید = آخرین جلسه مشاهده‌شده','#ff7893')
    arrow(panels[0],.78,axes[0],(n-1,p),'#ff7893')
    card(panels[0],.43,'ابر و کانال؛ چگونه بخوانیم؟',f'فلش سبز: اسپن بی فعلی، برابر {b:,.2f}\nنزدیکی به ابر فقط کاهش فاصله هندسی است؛\nبه‌تنهایی سیگنال خرید یا کف قطعی نیست.\nشیب رگرسیون: {d["slope"]:,.2f} واحد در جلسه\nکانال: دو انحراف معیار پیرامون خط روند\nابر آینده از داده موجود ساخته شده است.','#46e5b1')
    arrow(panels[0],.27,axes[0],(n-1,b),'#46e5b1')
    axes[0].axhline(p,color='#ff7893',ls='--',lw=.8,alpha=.55)
    if mode==0:
        body=f'هر ستون = یک افق از ۱ تا ۲۶ جلسه بعد\nقیمت در تمام افق‌ها ثابت فرض شده است.\nافق ۱: {f[0]:+.2f}٪  |  افق ۲۶: {f[-1]:+.2f}٪\nفلش بنفش: کمترین قدرمطلق فاصله در افق {best}\nرنگ گرم‌تر = فاصله بیشتر از اسپن بی\nرنگ سردتر = فاصله کمتر؛ نه تضمین ایمنی'
        point=(best,1)
        for j in range(26):
            axes[1].text(j+1,1,f'{abs(f[j]):.1f}%',ha='center',va='center',fontsize=8,color='white',rotation=90,bbox=dict(facecolor='#06182b',alpha=.5,edgecolor='none',pad=2))
    else:
        body=f'هر ستون = یک جلسه تاریخی مشاهده‌شده\nهر ردیف = افق ۱ تا ۲۶ جلسه برای همان تاریخ\nکادر سفید سمت راست = آخرین جلسه داده\nفلش بنفش: افق {best} در ستون آخر\nفاصله در این خانه: {f[best-1]:+.2f} درصد\nگرم = فاصله بیشتر؛ سرد = فاصله کمتر\nمحور افقی این پنل، قیمت آینده نیست.'
        point=(n-1,best)
        from matplotlib.patches import Rectangle
        axes[1].add_patch(Rectangle((n-1.5,.5),1,26,fill=False,edgecolor='white',lw=2))
    card(panels[1],.98,'موقعیت روی هیت‌مپ و راهنمای رنگ',body,'#c58aff')
    arrow(panels[1],.55,axes[1],point,'#c58aff')
    card(panels[2],.98,'جمع‌بندی مشروط؛ نه پیش‌بینی',f'کمترین فاصله: {f[best-1]:+.2f}٪ در افق {best} جلسه\nاین افق، موعد قطعی برگشت قیمت نیست.\nکاهش فاصله الزاماً به معنی افت قیمت نیست.\nرنگ‌ها احتمال سود یا زیان را نشان نمی‌دهند.','#49caff')
    arrow(panels[2],.5,axes[2],(best,f[best-1]),'#49caff')
    # Read the actual artist's normalization: labels and marker colors must agree
    # with the heatmap, including when a large historical outlier sets its scale.
    image=axes[1].images[0]
    def zone(value):
        import colorsys
        rgba=image.cmap(image.norm(abs(float(value))))
        hue,saturation,brightness=colorsys.rgb_to_hsv(*rgba[:3])
        if hue < .045 or hue >= .95:name='قرمز'
        elif hue < .13:name='نارنجی'
        elif hue < .20:name='زرد'
        elif hue < .43:name='سبز'
        elif hue < .55:name='فیروزه‌ای'
        elif hue < .72:name='آبی'
        else:name='بنفش'
        return name,rgba
    current_name,current_color=zone(f[0])
    final_name,final_color=zone(f[-1])
    def overlay(ax,text,point,position,color):
        ax.annotate(fa(text),xy=point,xycoords='data',xytext=position,
                    textcoords='axes fraction',ha='center',va='center',
                    fontproperties=font,fontsize=12,weight='bold',color='white',
                    bbox=dict(boxstyle='round,pad=.65',fc='#061322',ec=color,lw=2.5,alpha=.96),
                    arrowprops=dict(arrowstyle='-|>',color=color,lw=2.5,
                                    connectionstyle='arc3,rad=.12'),zorder=25)
        ax.scatter(*point,s=210,facecolors='none',edgecolors='white',lw=2.5,zorder=26)
        ax.scatter(*point,s=45,color=[color],edgecolors='black',zorder=27)
    current_point=(1,1) if mode==0 else (n-1,1)
    final_point=(26,1) if mode==0 else (n-1,26)
    overlay(axes[1],f'با آخرین قیمت، اینجا هستیم!\nقیمت مبنا: {p:,.2f} | خانه افق +۱\nناحیه {current_name}؛ فاصله {f[0]:+.2f} درصد',
            current_point,(.25,.76),current_color)
    overlay(axes[1],f'همین قیمت در افق +۲۶\nناحیه {final_name}؛ فاصله {f[-1]:+.2f} درصد\nمشروط به ثابت ماندن قیمت؛ نه پیش‌بینی',
            final_point,(.69,.30),final_color)
    overlay(axes[0],f'آخرین قیمت: {p:,.2f}\n{position} | {reg}\nروی هیت‌مپ در افق +۱: ناحیه {current_name}',
            (n-1,p),(.42,.79),current_color)
    axes[1].text(.01,.02,fa('رنگ‌ها نسبت به مقیاس همین نمودارند؛ قرمز به‌تنهایی اثبات ریسک بالا نیست.'),
                 transform=axes[1].transAxes,fontproperties=font,fontsize=10,color='white',
                 bbox=dict(facecolor='#061322',alpha=.85,edgecolor='none'),zorder=28)
    axes[0].set_title(fa('قیمت، ایچیموکو و کانال رگرسیون | فلش‌ها به داده واقعی اشاره دارند'),fontproperties=font,fontsize=13,pad=12)
    axes[1].set_title(fa('هیت‌مپ فاصله مشروط از اسپن بی | رنگ بر اساس قدرمطلق فاصله'),fontproperties=font,fontsize=13,pad=12)
    axes[2].set_title(fa('مسیر فاصله با فرض ثابت ماندن آخرین قیمت'),fontproperties=font,fontsize=12)
