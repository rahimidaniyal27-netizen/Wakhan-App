"""AFGHAN SELF — the bot beside self.py, sharing state/self.db. Two separate jobs:
1) its own chat is the shop window for everybody: buy, guide, support. No settings there.
2) the settings panel of the owner (state/owner.txt): handed over by inline mode, self.py posts it in Saved Messages.
Token in state/bot.json. Usage: selfbot.py run"""
import asyncio
import html
import json
import logging
import os
import sys
import time
import zipfile
import zlib
from pathlib import Path

import selfplus as X
from self import FONTS, FORMATS, REV, STATE, SWITCHES, Store, fill_time, master, styled   # one source for settings and rules

LOG = logging.getLogger("selfbot")
SUPPORT_WAIT = 1800              # after «support», the next messages of 30 minutes go to the owner
SUPPORT_PERSON, SUPPORT_ALL = 5, 60        # messages in 10 minutes
KEEP_DAYS = [1, 3, 7]
MEDIA_MB = [10, 20, 50]
GAPS = [15, 30, 60, 120]
STEPS = [5, 10, 30]
HOURS = [1, 6, 24]
PEOPLE = "شخص را از دکمه‌ها انتخاب کن.\nاگر نیست: @username او را بنویس، مخاطبش را بفرست، یا یک پیامش را اینجا فوروارد کن."
ASK = {"away": "متن تازهٔ منشی را همین‌جا بنویس. {نام} جای نام طرف می‌آید.",
       "kw": "پاسخ را همین‌جا این‌طور بنویس:\nسلام = سلام، خوبی؟\n\nاگر کلمه هرجای جمله بود:\nهرجا سلام = سلام، خوبی؟\n\nبرای چند جواب نوبتی، بین آن‌ها | بگذار.",
       "names": "نام‌ها را همین‌جا بنویس و با | جدا کن:\nاحمد | احمد جان",
       "bio": "متن بیو را همین‌جا بنویس، تا 70 حرف.\n{ساعت} و {تاریخ} خودشان پر می‌شوند.\n\nبرای چند بیوی نوبتی، بین آن‌ها || بگذار:\nکابل {ساعت} || همیشه شکر",
       "short": "میان‌بر را همین‌جا این‌طور بنویس:\nادرس = کابل، شهر نو، کوچهٔ 4\n\nبعد در هر چت فقط بنویس: ادرس\nیا میان جمله: بیا به /ادرس/",
       "hello": "متن پیام اول را همین‌جا بنویس. {نام} جای نام طرف می‌آید.",
       "words": "کلمه‌ها را همین‌جا بنویس و با | جدا کن:\nرحیمی | واخان\n\nتا 30 کلمه.",
       "react": PEOPLE,
       "sign": "امضایت را همین‌جا بنویس، تا 100 حرف.",
       "rem": "یادآور را همین‌جا این‌طور بنویس:\n8:00 دوا بخور\n\nیا هفته‌ای یک بار:\nهر جمعه 18:30 به مادر زنگ بزن\n\nساعت آلمان.",
       "skip": PEOPLE, "silent": PEOPLE}
SHOP = "<b>AFGHAN SELF</b>\nسلف برای حساب تلگرام خودت. یکی را انتخاب کن:"
SHOP_BUY = "<b>خرید سلف</b>\nقیمت و روش پرداخت را پشتیبانی برایت می‌نویسد. با دکمهٔ پایین، درخواستت به پشتیبانی می‌رسد."
SHOP_GUIDE = ("<b>راهنما</b>\n\n"
              "<b>محافظت پیوی:</b> پیام پاک‌شده و ویرایش‌شده در «ذخیره‌شده‌ها» می‌ماند.\n"
              "<b>منشی:</b> وقتی نیستی، یک بار جواب خودکار می‌دهد و بعد می‌گوید چه کسانی نوشتند.\n"
              "<b>پاسخ کلمه‌ای:</b> برای کلمه‌هایی که خودت تعیین می‌کنی، جواب آماده می‌فرستد.\n"
              "<b>پروفایل:</b> ساعت پشت نام، نام چرخشی و بیو.\n\n"
              "تنظیمات در پنل است: صاحب سلف در «ذخیره‌شده‌ها»ی خودش می‌نویسد: پنل\n\n"
              "<i>عکس و پیام زمان‌دار و چت محافظت‌شده ذخیره نمی‌شود. هیچ سلفی برای حساب کاملاً بی‌خطر نیست.\n"
              "کد ورود و رمز حسابت را هیچ‌وقت در این چت ننویس.</i>")
SHOP_SUPPORT = "<b>پشتیبانی</b>\nپیامت را همین‌جا بنویس؛ جواب هم همین‌جا می‌آید. کد ورود یا رمز نفرست."


# section -> (title, its switch, explanation)
SECTIONS = {
    "del": ("ضد حذف", "del", "پیام پیوی که طرف پاک کند، با نام و زمان در «ذخیره‌شده‌ها» می‌ماند. عکس و ویدیو تا حجمی که انتخاب کنی. پیام زمان‌دار و چت محافظت‌شده ذخیره نمی‌شود."),
    "edit": ("ضد ویرایش", "edit", "اگر کسی پیام پیوی‌اش را ویرایش کند، متن قبلی و تازه نگه داشته می‌شود."),
    "away": ("منشی", "away", "وقتی نیستی، هر کس در پیوی پیام بدهد یک بار جواب خودکار می‌گیرد. با خاموش کردن، نام کسانی که پیام دادند می‌آید."),
    "kw": ("پاسخ کلمه‌ای", "kw_on", "وقتی کسی در پیوی کلمه‌ای را که تعیین کردی بنویسد، جواب آماده می‌گیرد."),
    "clock": ("ساعت در نام", "clock", "ساعت را پشت نام خانوادگی‌ات نشان می‌دهد. با خاموش کردن، نام خودت برمی‌گردد. کمتر از 5 دقیقه نیست تا حسابت محدود نشود."),
    "names": ("نام چرخشی", "names_on", "نام کوچکت نوبتی بین نام‌هایی که نوشتی عوض می‌شود. با خاموش کردن، نام خودت برمی‌گردد."),
    "bio": ("بیو", "bio_on", "بیوی تو با این متن پر می‌شود. با خاموش کردن، بیوی خودت برمی‌گردد."),
    "short": ("میان‌بر", None, "در هر چت کلمهٔ کوتاه را بنویس؛ همان پیام به متن کامل تبدیل می‌شود. میان جمله این‌طور بنویس: بیا به /ادرس/"),
    "fmt": ("قالب متن", "fmt_on", "پیام‌هایی که خودت می‌نویسی با این قالب نشان داده می‌شود. تلگرام کنارشان «ویرایش‌شده» می‌نویسد. پیام به ربات‌ها و پیام لینک‌دار عوض نمی‌شود."),
    "sign": ("امضا", "sign_on", "زیر پیام‌هایی که خودت می‌نویسی اضافه می‌شود. تلگرام کنارشان «ویرایش‌شده» می‌نویسد."),
    "lock": ("قفل پیوی", "lock_on", "نوع پیامی که قفل کنی، وقتی به پیوی‌ات بیاید فقط از پیش تو پاک می‌شود. افراد «استثنا» آزاد هستند."),
    "night": ("منشی شب", "night_on", "در این ساعت‌ها منشی خودش روشن می‌شود و صبح نام کسانی که نوشتند می‌آید. ساعت آلمان."),
    "hello": ("پیام اول", "hello_on", "کسی که در مخاطب‌هایت نیست و بار اول پیام می‌دهد، یک بار این متن را می‌گیرد."),
    "react": ("واکنش خودکار", "react_on", "پیام پیوی افرادی که انتخاب می‌کنی، خودکار این واکنش را می‌گیرد. تا 8 واکنش در دقیقه."),
    "read": ("تیک خودکار", "read_on", "پیام‌های پیوی همان لحظه خوانده‌شده نشان داده می‌شود. با این کار نشانهٔ «خوانده‌نشده» خودت هم می‌رود."),
    "act": ("اکشن", "act_on", "وقتی کسی در پیوی پیام بدهد، چند لحظه این حالت را از تو می‌بیند."),
    "ment": ("خبر منشن", "ment_on", "هر جا در گروپی تو را منشن کنند یا به پیامت جواب بدهند، متن و لینکش به «ذخیره‌شده‌ها» می‌آید. در گروپ چیزی نوشته نمی‌شود."),
    "words": ("کلمه‌یاب", "words_on", "اگر در یکی از گروپ‌هایت کسی این کلمه‌ها را بنویسد، متن و لینکش به «ذخیره‌شده‌ها» می‌آید."),
    "cloud": ("ابری", None, "عکس، ویس، فایل یا متن آماده با یک نام.\nنگه داشتن: ریپلای کن و بنویس <code>سلف ابری نام</code>\nفرستادن: در هر چت بنویس <code>سلف ابری نام</code>"),
    "autotr": ("ترجمهٔ خودکار", "autotr_on", "هر چه در یک چت بنویسی، به زبانی که انتخاب کردی تبدیل می‌شود. متن را خود تلگرام ترجمه می‌کند.\n"
               "در همان چت بنویس: <code>سلف ترجمه خودکار آلمانی</code>\nپایان: <code>سلف ترجمه خودکار خاموش</code>"),
    "report": ("گزارش روزانه", "report_on", "هر شب بعد از ساعت 22: چند پیام رسید، از چند نفر، چند تا پاک یا ویرایش شد و چه کسانی بیشتر نوشتند."),
    "login": ("نگهبان ورود", "login_on", "هر 10 دقیقه دستگاه‌های واردشده به حسابت را می‌بیند. اگر دستگاه تازه‌ای وارد شود، فوری به «ذخیره‌شده‌ها» خبر می‌آید."),
    "rem": ("یادآور تکراری", None, "سر ساعت در «ذخیره‌شده‌ها» یادت می‌آورد: هر روز یا یک روز هفته. ساعت آلمان."),
    "backup": ("پشتیبان", None, "فایل در «ذخیره‌شده‌ها» می‌آید: تنظیمات، پاسخ‌ها، میان‌برها و یادآورها. پیام دیگران در آن نیست، ولی نام افراد فهرست‌ها هست.\nبرگرداندن: روی فایل ریپلای کن و بنویس <code>سلف بازیابی</code>"),
    "info": ("ارز و هوا", None, "در هر چت بنویس؛ پیامت به جواب تبدیل می‌شود. فقط نام شهر یا نام پول به سایت می‌رود."),
    "fun": ("سرگرمی", None, "در هر چت بنویس. روی دستور بزن تا کاپی شود."),
    "tools": ("دستورهای چت", None, "هر دستور را با «سلف» در هر چت بنویس. روی دستور بزن تا کاپی شود."),
    "look": ("تنظیمات پنل", None, "شکل و جای همین پنل را انتخاب کن. ایموجی خودت روی دکمه‌ها فقط در گروپ خصوصی «پنل سلف» می‌آید و پریمیوم می‌خواهد. بعد از عوض کردن جا، دوباره بنویس: پنل"),
    "skip": ("استثنا", None, "افراد معاف: پیامشان نگه داشته نمی‌شود و منشی نمی‌گیرند."),
    "silent": ("سکوت", None, "پیام تازهٔ این افراد فقط از پیش تو پاک می‌شود؛ طرف خبر نمی‌شود."),
    "mem": ("حافظه", None, "پیام‌های پیوی چند روز اینجا می‌مانند تا اگر پاک شدند نشانت داده شوند؛ بعد خودشان پاک می‌شوند."),
}
# section -> one line for the table of its group and for the pop-up after switching on
BRIEF = {
    "del": "پیامی که طرف در پیوی پاک کند، برایت در «ذخیره‌شده‌ها» می‌ماند.",
    "edit": "اگر طرف پیامش را عوض کند، متن قبلی و تازه را می‌بینی.",
    "login": "اگر دستگاه تازه‌ای وارد حسابت شود، فوری خبر می‌شوی.",
    "mem": "پیام‌هایی که برای «ضد حذف» نگه داشته شده.",
    "away": "وقتی نیستی، به هر کس یک بار جواب خودکار می‌دهد.",
    "night": "منشی را هر شب خودش روشن و صبح خاموش می‌کند.",
    "kw": "به کلمه‌هایی که تو تعیین کنی، جواب آماده می‌دهد.",
    "hello": "به ناآشنایی که بار اول پیام می‌دهد، خوش‌آمد می‌گوید.",
    "lock": "عکس، لینک یا فایلی را که قفل کنی، از پیوی‌ات پاک می‌کند.",
    "react": "به پیام کسانی که انتخاب کنی، خودکار ❤ یا 👍 می‌دهد.",
    "read": "پیام پیوی را همان لحظه «خوانده‌شده» می‌کند.",
    "act": "وقتی کسی پیام بدهد، «در حال نوشتن» از تو می‌بیند.",
    "ment": "اگر در گروپی صدایت کنند، پیام و لینکش برایت می‌آید.",
    "words": "اگر در گروپ‌هایت کلمهٔ دلخواهت بیاید، خبر می‌شوی.",
    "clock": "ساعت زنده را پشت نامت نشان می‌دهد.",
    "names": "نامت را نوبتی بین چند نام عوض می‌کند.",
    "bio": "بیویت را با ساعت و تاریخ زنده، یا چند متن نوبتی، پر می‌کند.",
    "fmt": "نوشته‌هایت را خودکار ضخیم، کج یا پنهان می‌کند.",
    "sign": "زیر پیام‌هایت امضایت را می‌گذارد.",
    "autotr": "هر چه بنویسی، به زبان آن چت تبدیل می‌شود.",
    "short": "یک کلمهٔ کوتاه می‌نویسی، متن درازش می‌آید.",
    "cloud": "عکس، ویس یا فایل آماده را با یک نام می‌فرستی.",
    "skip": "سلف به این افراد کاری ندارد.",
    "silent": "پیام این افراد از پیش تو پاک می‌شود، بی خبر آن‌ها.",
    "tools": "حذف پیام‌هایت، ترجمه، ویس به متن، پیام زمان‌دار و بیشتر.",
    "info": "نرخ ارز، هوای شهرها، تاریخ و حساب.",
    "fun": "انیمیشن قلب، تاس، فوتبال و فونت زیبا.",
    "rem": "هر روز یا هر هفته سر ساعت یادت می‌آورد.",
    "report": "هر شب می‌گوید چند پیام آمد و چه کسی بیشتر نوشت.",
    "backup": "از تنظیمات یک فایل می‌سازد تا گم نشود.",
}
# section -> how he can see it work
TRY = {
    "del": "از یک نفر بخواه پیامی بفرستد و برای هر دو پاکش کند.",
    "edit": "از یک نفر بخواه پیامی بفرستد و ویرایشش کند.",
    "login": "«تازه کردن» را بزن؛ دستگاه‌هایت پایین می‌آید.",
    "away": "روشنش کن و از یک حساب دیگر پیام بده. اگر در همان چت تازه نوشته‌ای، جواب نمی‌دهد.",
    "night": "ساعت شبت را انتخاب کن. صبح گزارش می‌آید.",
    "kw": "بساز: سلام = سلام، خوبی؟ بعد از حساب دیگر بنویس: سلام",
    "hello": "کسی که شماره‌اش را نداری، بار اول پیام بدهد.",
    "lock": "«لینک» را قفل کن؛ ناآشنایی که لینک بفرستد، پیامش می‌رود.",
    "react": "از «افراد» یک نفر را انتخاب کن؛ پیام بعدی‌اش واکنش می‌گیرد.",
    "read": "از حساب دیگر پیام بده؛ دو تیک همان لحظه می‌آید.",
    "act": "از حساب دیگر پیام بده و بالای چت را ببین.",
    "ment": "در یک گروپ کسی به پیامت جواب بدهد.",
    "words": "نامت را اضافه کن؛ کسی در گروپ بنویسدش.",
    "clock": "روشن کن و یک دقیقه بعد پروفایلت را ببین.",
    "names": "دست‌کم دو نام بنویس، بعد روشن کن.",
    "bio": "بنویس: کابل {ساعت} و روشن کن.",
    "fmt": "روشن کن و در یک پیوی چیزی بنویس.",
    "sign": "امضا بنویس، روشن کن و در یک پیوی چیزی بنویس.",
    "autotr": "در یک چت بنویس: سلف ترجمه خودکار آلمانی",
    "report": "«گزارش همین حالا» را بزن.",
}
TOOLS = ("<code>سلف حذف 10</code>\n10 پیام آخر خودت برای هر دو طرف پاک می‌شود\n\n<code>سلف زمان‌دار 30 دقیقه سلام</code>\nمتن بعداً خودش فرستاده می‌شود\n\n"
         "<code>سلف یادآوری 2 ساعت زنگ بزن</code>\nدر «ذخیره‌شده‌ها» یادت می‌آورد\n\n<code>سلف بی‌جواب</code>\nکسانی که منتظر جواب تو هستند\n\n"
         "<code>سلف خواندن</code>\nهمهٔ پیام‌های آن چت خوانده می‌شود\n\n<code>سلف تایپ دوستت دارم</code>\nحرف به حرف نوشته می‌شود\n\n"
         "<b>با ریپلای روی یک پیام:</b>\n<code>ذخیره</code> پیام را نگه می‌دارد\n<code>سلف ترجمه آلمانی</code> ترجمه می‌کند\n<code>سلف متن</code> ویس را به نوشته تبدیل می‌کند (پریمیوم)\n"
         "<code>سلف اطلاعات</code> عدد و یوزرنیم شخص\n<code>سلف بلاک</code> و <code>سلف رفع بلاک</code>")
INFO = ("<code>سلف ارز</code>\nنرخ دالر به افغانی، یورو و دیگر پول‌ها\n\n<code>سلف ارز 100 یورو</code>\n100 یورو چند افغانی است\n\n<code>سلف هوا کابل</code>\nهوای همین لحظهٔ شهر\n\n"
        "<code>سلف تاریخ</code>\nتاریخ شمسی و ساعت کابل و آلمان\n\n<code>سلف حساب 12*5+3</code>\nماشین حساب\n\n<code>سلف آمار</code>\nچند پیوی، گروپ و کانال داری\n\n"
        "<code>سلف گزارش</code>\nگزارش پیوی امروز\n\n<code>سلف پینگ</code>\nسلف بیدار است؟")
FUN = ("<b>انیمیشن</b>\n<code>سلف قلب</code> · <code>سلف ماه</code> · <code>سلف بارگیری</code>\n\n<b>بازی</b>\n<code>سلف تاس</code> · <code>سلف دارت</code> · <code>سلف فوتبال</code>\n"
       "<code>سلف بسکتبال</code> · <code>سلف بولینگ</code> · <code>سلف شانس</code>\n\n<b>فونت انگلیسی</b>\n<code>سلف فونت 3 Wakhan</code>\nشمارهٔ فونت از 1 تا 8 است.")
GUIDE = {
    "prot": ("محافظت", "<code>ضد حذف روشن</code>\n<code>ضد حذف خاموش</code>\n<code>ضد ویرایش روشن</code>\n<code>ضد ویرایش خاموش</code>\n<code>پاک کردن حافظه</code>"),
    "away": ("منشی", "<code>منشی روشن</code>\n<code>منشی خاموش</code>\n<code>متن منشی = نوشتهٔ تو با {نام}</code>"),
    "kw": ("پاسخ کلمه‌ای", "<code>پاسخ سلام = سلام، خوبی؟</code>\n<code>پاسخ هرجا قیمت = برایت می‌نویسم</code>\n<code>حذف پاسخ سلام</code>\n"
                          "<code>پاسخ‌ها روشن</code>\n<code>پاسخ‌ها خاموش</code>"),
    "prof": ("پروفایل", "<code>ساعت روشن</code>\n<code>ساعت خاموش</code>\n<code>نام‌ها = احمد | احمد جان</code>\n<code>نام چرخشی روشن</code>\n<code>نام چرخشی خاموش</code>\n"
                        "<code>بیو = متن {ساعت} {تاریخ}</code>\n<code>بیو روشن</code>\n<code>بیو خاموش</code>"),
    "people": ("افراد", "<code>استثنا @username</code>\n<code>حذف استثنا @username</code>\n<code>سکوت @username</code>\n<code>حذف سکوت @username</code>"),
    "save": ("روی پیام دیگران", "روی یک پیام ریپلای کن و بنویس:\n\n<code>ذخیره</code>\nپیام به «ذخیره‌شده‌ها» می‌آید.\n\n<code>سلف ترجمه</code>\n<code>سلف ترجمه آلمانی</code>\n"
             "نوشته‌ات به ترجمه تبدیل می‌شود و همه در آن چت می‌بینند. زبان‌ها: دری، پشتو، انگلیسی، آلمانی، ترکی، عربی، روسی، اردو، فرانسوی.\n\n<code>سلف اطلاعات</code>\nعدد و یوزرنیم شخص به «ذخیره‌شده‌ها» می‌آید."),
    "mine": ("پیام‌های خودم", "<code>سلف حذف 10</code>\n10 پیام آخر خودت در آن چت برای هر دو طرف پاک می‌شود، تا 100.\n\n<code>سلف زمان‌دار 30 دقیقه سلام</code>\nمتن بعداً در همان چت فرستاده می‌شود.\n\n"
             "<code>سلف یادآوری 2 ساعت زنگ بزن</code>\nدر «ذخیره‌شده‌ها» یادت می‌آورد. دقیقه، ساعت و روز می‌شود.\n\nاین‌ها را در «ذخیره‌شده‌ها» بنویس:\n<code>میان‌بر ادرس = کابل، شهر نو</code>\n<code>حذف میان‌بر ادرس</code>\n\n"
             "<code>قالب روشن</code>\n<code>امضا = متن تو</code>\n<code>امضا روشن</code>"),
    "chat": ("پیوی و گروپ", "<code>قفل پیوی روشن</code>\n<code>منشی شب روشن</code>\n<code>پیام اول روشن</code>\n<code>پیام اول = سلام {نام}</code>\n<code>واکنش خودکار روشن</code>\n"
             "<code>تیک خودکار روشن</code>\n<code>اکشن روشن</code>\n<code>خبر منشن روشن</code>\n<code>کلمه‌یاب روشن</code>\n<code>گزارش روزانه روشن</code>\n<code>نگهبان ورود روشن</code>\n\nبرای خاموش کردن، به جای «روشن» بنویس «خاموش»."),
    "rem": ("یادآور و پشتیبان", "<code>سلف هر روز 8:00 دوا بخور</code>\n<code>سلف هر جمعه 18:30 به مادر زنگ بزن</code>\nسر ساعت آلمان در «ذخیره‌شده‌ها» یادت می‌آورد.\n\n<code>سلف پشتیبان</code>\nفایل تنظیمات می‌آید.\n\n"
            "<code>سلف بازیابی</code>\nدر «ذخیره‌شده‌ها»، با ریپلای روی همان فایل."),
    "tools": ("دستورهای چت", TOOLS),
    "info": ("ارز و هوا", INFO),
    "fun": ("سرگرمی", FUN),
    "self": ("سلف", "<code>پنل</code>\n<code>راهنما</code>\n<code>سلف روشن</code>\n<code>سلف خاموش</code>"),
}
RED, GREEN, BLUE = "danger", "success", "primary"
ICON = {"del": "🗑", "edit": "✏️", "lock": "🔒", "mem": "💾", "away": "🤖", "night": "🌙", "kw": "💬", "hello": "👋", "react": "❤️", "read": "👀", "act": "🎬",
        "clock": "⏰", "names": "🔄", "bio": "📝", "ment": "🔔", "words": "🔎", "short": "⚡️", "cloud": "☁️", "fmt": "🎨", "sign": "✍️", "autotr": "🌐",
        "report": "📊", "login": "🛡", "skip": "🕊", "silent": "🔇", "tools": "🧰", "rem": "⏰", "backup": "📦", "info": "💱", "fun": "🎲", "look": "⚙️"}
# the first page shows only these groups; every part stands in exactly one of them
GROUPS = {
    "prot": ("محافظت", "🛡", ("del", "edit", "login", "mem")),
    "ans": ("منشی و پاسخ", "🤖", ("away", "night", "kw", "hello")),
    "pv": ("پیوی", "💬", ("lock", "react", "read", "act")),
    "group": ("گروپ", "👥", ("ment", "words")),
    "prof": ("پروفایل", "👤", ("clock", "names", "bio")),
    "text": ("نوشتن", "✍️", ("fmt", "sign", "autotr", "short", "cloud")),
    "people": ("افراد", "🕊", ("skip", "silent")),
    "more": ("ابزارها", "🧰", ("tools", "info", "fun", "rem", "report", "backup")),
}
GROUP_OF = {sec: "@" + g for g, (_, _, secs) in GROUPS.items() for sec in secs}
LISTS = ("kw", "skip", "silent", "short", "react", "words", "cloud", "autotr", "rem")
PERSONS = ("skip", "silent", "react")
LOOK = {"icons": 1, "color": 1}


def look(s):
    LOOK.update(icons=s["p_icons"], color=s["p_color"])


def esc(x):
    return html.escape(str(x), quote=False)


def btn(text, data, style=None):
    from aiogram.types import InlineKeyboardButton
    return InlineKeyboardButton(text=text, callback_data=data, **({"style": style} if style and LOOK["color"] else {}))


def kb(rows):
    from aiogram.types import InlineKeyboardMarkup
    return InlineKeyboardMarkup(inline_keyboard=[row[::-1] for row in rows])      # Telegram fills a row from the left; Dari is read from the right


def is_on(s):
    return any(s[k] for k in SWITCHES)


def short(t, n=300):
    return t if len(t) <= n else t[:n].rstrip() + "…"


def pairs(buttons):
    return [buttons[i:i + 2] for i in range(0, len(buttons), 2)]


def home(s, db):
    look(s)
    icon = lambda e: e + " " if LOOK["icons"] else ""
    on, count = is_on(s), sum(bool(key and s[key]) for _, key, _ in SECTIONS.values())
    return "<b>سلف افغان</b>\n\n<b>وضعیت:</b> %s\n<b>بخش‌های روشن:</b> %d\n<b>پیام در حافظه:</b> %d" % ("🟢 روشن" if on else "⚪️ خاموش", count, db.count()), kb([
        *pairs([btn(icon(e) + title, "v:@" + g) for g, (title, e, _) in GROUPS.items()]),
        [btn(icon("⚙️") + "تنظیمات پنل", "v:look", BLUE), btn(icon("📖") + "راهنما", "g:", BLUE)],
        [btn("خاموش کردن سلف", "c:off", RED) if on else btn("روشن کردن سلف", "x:on", GREEN)],
        [btn("بستن", "close")]])


def group(g, s, db):
    """a table: the name on the right opens the part, the button on the left switches it or shows how much is in it"""
    look(s)
    title, e, secs = GROUPS[g]
    rows = []
    for sec in secs:
        name, key, _ = SECTIONS[sec]
        if key:
            state = btn("روشن" + ("" if LOOK["color"] else " ✓"), "t:" + sec, GREEN) if s[key] else btn("خاموش", "t:" + sec)
        else:
            n = {"mem": db.count, "short": lambda: len(db.short_all()), "cloud": lambda: len(db.cloud_all()), "rem": lambda: len(db.rem_all())}.get(sec, lambda: len(s.get(sec) or ()))()
            state = btn("دیدن" if sec in ("tools", "info", "fun", "backup") else "%d %s" % (n, "پیام" if sec == "mem" else "نفر" if sec in PERSONS else "مورد"), "v:" + sec)
        rows.append([btn(name, "v:" + sec), state])
    return "<b>%s%s</b>\n\n%s\n\n<i>%sروی نام بزن تا تنظیمات و توضیحش باز شود.</i>" % (
        e + " " if LOOK["icons"] else "", title, "\n".join("<b>%s:</b> %s" % (SECTIONS[x][0], BRIEF[x]) for x in secs),
        "دکمهٔ چپ روشن و خاموش می‌کند. " if any(SECTIONS[x][1] for x in secs) else ""), kb(
        rows + [[btn("بازگشت", "v:home", BLUE)]])


def guide(which=""):
    if which in GUIDE:
        title, text = GUIDE[which]
        return "<b>راهنمای %s</b>\n%s\n\n%s" % (title, "در هر چت کار می‌کند:" if which in ("save", "mine", "tools", "info", "fun", "rem") else "این‌ها را در «ذخیره‌شده‌ها» بنویس:", text), kb([[btn("بازگشت", "g:", BLUE)]])
    return "<b>راهنمای دستورها</b>\nبخش مورد نظرت را انتخاب کن:", kb(pairs([btn(v[0], "g:" + k) for k, v in GUIDE.items()]) + [[btn("بازگشت", "v:home", BLUE)]])


def section(sec, s, db, now=None):
    """one part of the self: what it is, on or off, and its own settings"""
    look(s)
    title, key, about = SECTIONS[sec]
    rows, more = [], ""
    pick = lambda items, now_, act, n: [[btn(("● " if k == now_ else "") + fa, "x:%s:%s" % (act, k), GREEN if k == now_ else None) for k, fa in items[i:i + n]]
                                        for i in range(0, len(items), n)]
    if key:
        rows.append([btn("خاموش کردن", "x:" + sec, RED) if s[key] else btn("روشن کردن", "x:" + sec, GREEN)])
    if sec == "del":
        rows += [[btn("نگهداری: %d روز" % s["keep_days"], "x:keepdays"), btn("رسانه: تا %d MB" % s["media_mb"], "x:mediamb")]]
    elif sec == "mem":
        more = "\n<b>در حافظه:</b> %d پیام" % db.count()
        rows += [[btn("نگهداری: %d روز" % s["keep_days"], "x:keepdays:mem")], [btn("پاک کردن حافظه", "c:clearmem", RED)]]
    elif sec == "away":
        more = "\n<b>متن:</b> " + esc(short(s["away_text"]))
        rows += [[btn("ویرایش متن", "a:away", BLUE)],
                 [btn("هر نفر: %d دقیقه" % s["away_gap"], "x:gap"), btn("در حال نوشتن: " + ("روشن" if s["typing"] else "خاموش"), "x:typing")],
                 [btn("کی: " + ("فقط وقتی آنلاین نیستم" if s["away_off"] else "همیشه"), "x:awayoff")]]
    elif sec == "kw":
        more = "\n<b>پاسخ‌ها:</b> %d" % len(db.kw_all())
        rows += [[btn("افزودن پاسخ", "a:kw", BLUE), btn("فهرست پاسخ‌ها", "l:kw:0", BLUE)]]
    elif sec == "clock":
        rows += [[btn("هر %d دقیقه" % s["clock_step"], "x:step"), btn("فونت: " + styled("12:45", s["font"]), "x:font")]]
    elif sec == "names":
        more = "\n<b>نام‌ها:</b> " + (esc(short(" | ".join(s["names"]))) or "—")
        rows += [[btn("ویرایش نام‌ها", "a:names", BLUE)], [btn("هر نام: %d ساعت" % s["names_hours"], "x:hours")]]
    elif sec == "bio":
        more = "\n<b>متن:</b> " + (esc(fill_time(s["bio"], s["font"], now or time.time()).replace(" || ", "\n")) or "—")
        rows += [[btn("ویرایش بیو", "a:bio", BLUE)], [btn("هر بیو: %d ساعت" % s["bio_hours"], "x:biohours"), btn("فونت: " + styled("12:45", s["font"]), "x:font:bio")]]
    elif sec == "lock":
        more = "\n<b>قفل‌ها:</b> " + ("، ".join(X.LOCKS[k] for k in s["locks"] if k in X.LOCKS) or "—")
        items = [btn(fa + (" 🔒" if k in s["locks"] else ""), "x:lk:" + k, RED if k in s["locks"] else None) for k, fa in X.LOCKS.items()]
        rows += [items[i:i + 2] for i in range(0, len(items), 2)]
        rows += [[btn("برای: " + ("ناآشناها" if s["lock_who"] == "new" else "همه"), "x:lockwho", BLUE), btn("استثنا", "l:skip:0", BLUE)]]
    elif sec == "night":
        rows += pick([(k, "%s تا %s" % tuple(k.split("-"))) for k in X.NIGHTS], s["night"], "nightk", 2)
        rows += [[btn("متن منشی", "v:away", BLUE)]]
    elif sec == "hello":
        more = "\n<b>متن:</b> " + esc(short(s["hello_text"]))
        rows += [[btn("ویرایش متن", "a:hello", BLUE)]]
    elif sec == "react":
        more = "\n<b>افراد:</b> %d" % len(s["react"])
        rows += pick([(str(i), e) for i, e in enumerate(X.EMOJIS)], str(X.EMOJIS.index(s["react_emoji"])) if s["react_emoji"] in X.EMOJIS else "", "emo", 4)
        rows += [[btn("افراد", "l:react:0", BLUE)]]
    elif sec == "act":
        rows += pick(list(X.ACTIONS.items()), s["act"], "actk", 2)
    elif sec == "words":
        more = "\n<b>کلمه‌ها:</b> " + (esc(short("، ".join(s["words"]))) or "—")
        rows += [[btn("افزودن کلمه", "a:words", BLUE), btn("فهرست", "l:words:0", BLUE)]]
    elif sec == "autotr":
        more = "\n<b>چت‌ها:</b> %d" % len(s["autotr"])
        rows += [[btn("فهرست چت‌ها", "l:autotr:0", BLUE)]]
    elif sec == "report":
        rows += [[btn("گزارش همین حالا", "r:", BLUE)]]
    elif sec == "login":
        known = db.val("logins") or []
        more = "\n<b>دستگاه‌ها:</b> " + ("%d" % len(known) if known else "دکمهٔ «تازه کردن» را بزن")
        for a in known[:12]:
            rows.append([btn(short(a["n"], 28) + " · " + a["p"], "noop"), btn("همین سلف", "noop") if a["me"] else btn("پایان", "c:kill:" + a["h"], RED)])
        rows += [[btn("تازه کردن", "n:", BLUE)]]
    elif sec == "tools":
        more = "\n" + TOOLS
    elif sec in ("info", "fun"):
        more = "\n" + (INFO if sec == "info" else FUN)
    elif sec == "backup":
        rows += [[btn("ساختن پشتیبان", "b:", GREEN)]]
    elif sec == "look":
        rows += [[btn("آیکون‌ها: " + ("روشن" if s["p_icons"] else "خاموش"), "x:p_icons"), btn("رنگ: " + ("روشن" if s["p_color"] else "خاموش"), "x:p_color")]]
        rows += [[btn("جای پنل: " + ("گروپ خصوصی" if s["p_group"] else "ذخیره‌شده‌ها"), "x:p_group")]]
        if db.val("emoji"):
            rows += [[btn("ایموجی اختصاصی: " + ("روشن" if s["p_pack"] else "خاموش"), "x:p_pack")]]
            more = "\n<b>بستهٔ ایموجی تو:</b> t.me/addemoji/%s" % db.val("emoji_pack")
    elif sec == "fmt":
        rows += [[btn("قالب: " + FORMATS.get(s["fmt"], FORMATS["bold"])[0], "x:fmtstyle"), btn("کجا: " + ("پیوی" if s["own_scope"] == "pv" else "همه‌جا"), "x:scope:fmt")]]
    elif sec == "sign":
        more = "\n<b>متن:</b> " + (esc(s["sign"]) or "—")
        rows += [[btn("ویرایش امضا", "a:sign", BLUE)], [btn("کجا: " + ("پیوی" if s["own_scope"] == "pv" else "همه‌جا"), "x:scope:sign")]]
    rows.append([btn("بازگشت", "v:" + GROUP_OF.get(sec, "home"), BLUE)])
    state = "\n<b>وضعیت:</b> %s" % ("فعال" if s[key] else "غیرفعال") if key else ""
    if sec in TRY:
        about += "\n\n<b>امتحان کن:</b> " + TRY[sec]
    return "<b>%s%s</b>\n%s%s\n\n<blockquote>%s</blockquote>" % (ICON[sec] + " " if LOOK["icons"] else "", title, state, more, about), kb(rows)


def listing(tab, s, db, at):
    """a list with a delete button on each row, 8 per page"""
    look(s)
    title, key, about = SECTIONS[tab]
    if tab == "kw":
        items = [("dk:%d:%d" % (r["id"], at), r["key"] + (" (هرجا)" if r["mode"] == "any" else "")) for r in db.kw_all()]
    elif tab == "short":
        items = [("dshort:%d:%d" % (r["id"], at), r["key"]) for r in db.short_all()]
    elif tab == "cloud":
        items = [("dcloud:%d:%d" % (r["id"], at), r["key"]) for r in db.cloud_all()]
    elif tab == "rem":
        items = [("drem:%d:%d" % (r["id"], at), X.rem_name(r)) for r in db.rem_all()]
    elif tab == "words":
        items = [("dwords:%d:%d" % (zlib.crc32(w.encode()), at), w) for w in s["words"]]
    elif tab == "autotr":
        items = [("dautotr:%s:%d" % (cid, at), "%s: %s" % (X.LANG_NAME.get(v.split("|")[0], "؟"), v.split("|", 1)[-1])) for cid, v in s["autotr"].items()]
    else:
        items = [("d%s:%s:%d" % (tab, uid, at), n) for uid, n in s[tab].items()]
    pages = max(1, (len(items) + 7) // 8)
    at = min(max(0, at), pages - 1)
    rows = [[btn(short(n, 30), "noop"), btn("حذف", d, RED)] for d, n in items[at * 8:at * 8 + 8]]
    if pages > 1:
        rows.append([btn("قبلی", "l:%s:%d" % (tab, (at - 1) % pages)), btn("%d از %d" % (at + 1, pages), "noop"),
                     btn("بعدی", "l:%s:%d" % (tab, (at + 1) % pages))])
    if tab in ASK:
        rows.append([btn({"kw": "افزودن پاسخ", "short": "افزودن میان‌بر", "words": "افزودن کلمه", "rem": "افزودن یادآور"}.get(tab, "افزودن شخص"), "a:" + tab, GREEN)])
    rows.append([btn("بازگشت", "v:" + (tab if key else GROUP_OF[tab]), BLUE)])
    return "<b>%s</b>\n\n<b>تعداد:</b> %d\n\n<blockquote>%s</blockquote>" % (title, len(items), about), kb(rows)


def remove(db, tab, arg):
    x, _, at = arg.partition(":")
    if tab == "k":
        tab = "kw"
        for r in db.kw_all():
            if str(r["id"]) == x:
                db.kw_del(r["key"])
    elif tab == "short":
        for r in db.short_all():
            if str(r["id"]) == x:
                db.short_del(r["key"])
    elif tab == "cloud":
        for r in db.cloud_all():
            if str(r["id"]) == x:
                db.cloud_del(r["key"])
    elif tab == "rem":
        db.rem_del(int(x))
    elif tab == "words":
        db.update(lambda s: s.update(words=[w for w in s["words"] if str(zlib.crc32(w.encode())) != x]))
    else:
        db.update(lambda s: s[tab].pop(x, None))
    return listing(tab, db.conf(), db, int(at or 0))


def view_of(what, s, db):
    if what.endswith("list") and what[:-4] in LISTS:
        return listing(what[:-4], s, db, 0)
    if what in ("skip", "silent", "short", "cloud", "rem"):
        return listing(what, s, db, 0)
    if what == "help":
        return guide()
    if what[:1] == "@" and what[1:] in GROUPS:
        return group(what[1:], s, db)
    return section(what, s, db) if what in SECTIONS else home(s, db)


def ask(what, s, db):
    """the question for a text; for people also the last writers as buttons"""
    rows = []
    look(s)
    if what in PERSONS:
        rows = [[btn(short(n, 30), "ap:%s:%d" % (what, uid))] for uid, n in db.recent_people() if str(uid) not in s[what]]
    return "<b>%s</b>\n\n%s" % (SECTIONS[what][0], esc(ASK[what])), kb(rows + [[btn("لغو", "v:" + what, RED)]])


def turn(options, v):
    return options[(options.index(v) + 1) % len(options)] if v in options else options[0]


def change(s, act):
    """one press on a value button; returns (section, note, went through?)"""
    act, _, where = act.partition(":")
    if act in SECTIONS and SECTIONS[act][1]:
        key = SECTIONS[act][1]
        if act in ("names", "bio", "sign") and not s[key] and not s[act]:
            return act, "اول با دکمهٔ «ویرایش» متنش را بنویس.", False
        s[key] ^= 1
        if act == "away" and not s["away"] and X.night_now(s, time.time()):
            s["night_on"] = 0
            return act, "منشی و منشی شب خاموش شد", True
        note = "%s %s شد" % (SECTIONS[act][0], "روشن" if s[key] else "خاموش")
        return act, note + ("؛ تا یک دقیقهٔ دیگر در پروفایل دیده می‌شود" if act in ("clock", "names", "bio") else ""), True
    if act == "off":
        master(s, False)
        return "home", "همه خاموش شد", True
    if act == "on":
        master(s, True)
        return "home", "سلف روشن شد", True
    if act == "lk" and where in X.LOCKS:
        s["locks"] = [k for k in s["locks"] if k != where] if where in s["locks"] else s["locks"] + [where]
        return "lock", "✓", True
    if act == "lockwho":
        s["lock_who"] = "all" if s["lock_who"] == "new" else "new"
        return "lock", "✓", True
    if act == "nightk" and where in X.NIGHTS:
        s["night"] = where
        return "night", "✓", True
    if act == "actk" and where in X.ACTIONS:
        s["act"] = where
        return "act", "✓", True
    if act == "emo" and where.isdigit() and int(where) < len(X.EMOJIS):
        s["react_emoji"] = X.EMOJIS[int(where)]
        return "react", "✓", True
    if act in ("p_icons", "p_color", "p_pack", "p_group"):
        s[act] ^= 1
        return "look", "✓", True
    if act == "awayoff":
        s["away_off"] ^= 1
        return "away", "✓", True
    if act == "typing":
        s["typing"] ^= 1
        return "away", "✓", True
    if act == "scope":
        s["own_scope"] = "all" if s["own_scope"] == "pv" else "pv"
        return where if where in SECTIONS else "fmt", "✓", True
    for name, key, options, sec in (("fmtstyle", "fmt", list(FORMATS), "fmt"), ("keepdays", "keep_days", KEEP_DAYS, "del"), ("mediamb", "media_mb", MEDIA_MB, "del"), ("gap", "away_gap", GAPS, "away"),
                                    ("step", "clock_step", STEPS, "clock"), ("hours", "names_hours", HOURS, "names"), ("biohours", "bio_hours", HOURS, "bio"), ("font", "font", list(FONTS), "clock")):
        if act == name:
            s[key] = turn(options, s[key])
            return where if where in SECTIONS else sec, "✓", True
    return "home", "✓", True


def missing(sec, s, db):
    """what a part still needs before it can do anything"""
    if sec == "kw" and not db.kw_all():
        return "هنوز پاسخی نیست. بخش را باز کن و «افزودن پاسخ» را بزن."
    if sec == "react" and not s["react"]:
        return "هنوز شخصی نیست. بخش را باز کن و از «افراد» انتخاب کن."
    if sec == "words" and not s["words"]:
        return "هنوز کلمه‌ای نیست. بخش را باز کن و «افزودن کلمه» را بزن."
    if sec == "lock" and not s["locks"]:
        return "هنوز چیزی قفل نیست. بخش را باز کن و نوعش را انتخاب کن."
    if sec == "autotr" and not s["autotr"]:
        return "هنوز چتی نیست. در همان چت بنویس: سلف ترجمه خودکار آلمانی"
    return ""


def own_emoji(view, ids):
    """the same page with his own emoji pack: in the text, and as the icon of each button that starts with such a sign"""
    from aiogram.types import InlineKeyboardButton
    text, k = view
    if not ids:
        return view

    def one(b):
        sign, _, rest = b.text.partition(" ")
        i = ids.get(sign.rstrip("\ufe0f"))
        return InlineKeyboardButton(**{**b.model_dump(exclude_none=True), "text": rest, "icon_custom_emoji_id": i}) if i and rest else b
    return X.emo(text, ids), k and kb([[one(b) for b in row][::-1] for row in k.inline_keyboard])


async def make_pack(bot, db, owner, name):
    """his emoji pack, made once by the bot from emoji.zip; without it everything works with ordinary emoji"""
    from aiogram.exceptions import TelegramBadRequest
    from aiogram.types import BufferedInputFile, InputSticker
    f = Path(__file__).with_name("emoji.zip")
    if not f.exists():
        return
    z = zipfile.ZipFile(f)
    signs = {chr(int(n[3:-4], 16)): n for n in sorted(z.namelist())}
    pack = "afghanself_by_" + name
    if db.val("emoji_pack") == pack and set(db.val("emoji") or {}) == set(signs):
        return
    item = lambda c: InputSticker(sticker=BufferedInputFile(z.read(signs[c]), signs[c]), format="static", emoji_list=[c])
    fresh = False
    try:
        have = await bot.get_sticker_set(pack)
    except TelegramBadRequest:
        await bot.create_new_sticker_set(user_id=owner, name=pack, title="AFGHAN SELF", stickers=[item(c) for c in signs], sticker_type="custom_emoji")
        have, fresh = await bot.get_sticker_set(pack), True
    ids = {(x.emoji or "").rstrip("\ufe0f"): x.custom_emoji_id for x in have.stickers if x.custom_emoji_id}
    for c in [c for c in signs if c not in ids] if not fresh else []:
        await bot.add_sticker_to_set(user_id=owner, name=pack, sticker=item(c))
        await asyncio.sleep(1)
        ids = {(x.emoji or "").rstrip("\ufe0f"): x.custom_emoji_id for x in (await bot.get_sticker_set(pack)).stickers if x.custom_emoji_id}
    ids = {c: i for c, i in ids.items() if c in signs}
    db.set_val("emoji", ids)
    db.set_val("emoji_pack", pack)
    db.set_val("emoji_ok", None)
    db.set_val("emoji_shop", None)
    db.set_val("emoji_group", None)
    LOG.info("emoji pack: %d of %d", len(ids), len(signs))
    if fresh:
        db.set_val("emoji_news", "🎨 <b>بستهٔ ایموجی تو ساخته شد</b>\n%d ایموجی: https://t.me/addemoji/%s\n\nلینک را باز کن و «افزودن» را بزن تا در چت‌های خودت هم بیاید." % (len(ids), pack))


def shop():
    LOOK["color"] = 1
    return SHOP, kb([[btn("🛒 خرید سلف", "s:buy", GREEN)], [btn("📖 راهنما", "s:guide"), btn("💬 پشتیبانی", "s:support")]])


def install(dp, db, owner):
    from aiogram import F
    from aiogram.types import InlineQueryResultArticle, InputTextMessageContent
    support = {}                 # uid -> ts: whose messages go to the owner now
    sent = []                    # (ts, uid) of the last 10 minutes
    private = F.chat.type == "private"

    def mine(ev):
        return ev.from_user and ev.from_user.id == owner

    def allowed(uid):
        now = time.time()
        sent[:] = [x for x in sent if now - x[0] < 600]
        if len(sent) >= SUPPORT_ALL or sum(x[1] == uid for x in sent) >= SUPPORT_PERSON:
            return False
        sent.append((now, uid))
        return True

    def person(u):
        return '<a href="tg://user?id=%d">%s</a>%s' % (u.id, esc(short(u.full_name, 60)), " · @" + u.username if u.username else "")

    async def to_owner(bot, u, title, message=None):
        """a card for the owner; an answer (reply) to it goes back to this person"""
        async def note(mid):
            now = int(time.time())
            db.c.execute("delete from support where ts<?", (now - 30 * 86400,))
            db.c.execute("insert or replace into support values(?,?,?)", (mid, u.id, now))
            db.c.commit()
        await note((await bot.send_message(owner, "%s\n👤 %s\n<i>برای جواب، روی این پیام ریپلای کن.</i>" % (title, person(u)), parse_mode="HTML")).message_id)
        if message is not None:
            await note((await message.copy_to(owner)).message_id)

    def in_talk(uid):
        """asked for support just now, or a talk of the last 7 days goes on"""
        last = db.c.execute("select max(ts) from support where uid=?", (uid,)).fetchone()[0] or 0
        return time.time() - support.get(uid, 0) < SUPPORT_WAIT or time.time() - last < 7 * 86400

    async def polite(flag, view, send):
        """with his own emoji; when Telegram refuses them, the same page with ordinary ones, and so from now on"""
        from aiogram.exceptions import TelegramBadRequest
        ids = db.val("emoji") if db.val(flag) != 0 and db.conf()["p_pack"] else None
        if not ids:
            return await send(*view)
        try:
            return await send(*own_emoji(view, ids))
        except TelegramBadRequest as e:
            if "not modified" in str(e) or "query is too old" in str(e):
                raise
            await send(*view)
            db.set_val(flag, 0)
            LOG.info("own emoji refused: %s", flag)

    async def post_panel(bot):
        """the panel self.py asked for, sent by the bot itself into the private group; the one before it goes away"""
        j = db.val("panel_job")
        if not j:
            return
        db.set_val("panel_job", None)
        if time.time() - j["ts"] > 30:
            return
        view, got = view_of(j["tab"], db.conf(), db), []

        async def send(t, k):
            got[:] = [await bot.send_message(j["chat"], t, reply_markup=k, parse_mode="HTML")]
        try:
            await polite("emoji_group", view, send)
        except Exception as e:
            LOG.warning("panel in group: %s", str(e)[:100])
            gone = type(e).__name__ == "TelegramForbiddenError" or "chat not found" in str(e)
            return db.set_val("panel_done", {"n": j["n"], "mid": 0, "gone": gone})
        m = got[0]
        db.set_val("panel_done", {"n": j["n"], "mid": m.message_id})
        old = db.val("panel_msg")
        db.set_val("panel_msg", [j["chat"], m.message_id])
        try:
            icons = lambda k: any((b.model_extra or {}).get("icon_custom_emoji_id") for r in k.inline_keyboard for b in r)
            ids = db.val("emoji") if db.val("emoji_group") is None and db.conf()["p_pack"] else None
            if ids and icons(own_emoji(view, ids)[1]):
                ok = bool(m.reply_markup and icons(m.reply_markup))
                db.set_val("emoji_group", int(ok))
                if not ok:                       # Telegram took the icons off without an error
                    await bot.edit_message_text(view[0], chat_id=j["chat"], message_id=m.message_id, reply_markup=view[1], parse_mode="HTML")
                    db.set_val("emoji_news", "⚙️ تلگرام ایموجی خودت را روی دکمه‌های گروپ هم قبول نکرد؛ پنل با ایموجی عادی است.")
            if old and old[0] == j["chat"]:
                await bot.delete_message(old[0], old[1])
        except Exception as e:
            LOG.info("panel in group, after: %s", type(e).__name__)
    dp["post_panel"] = post_panel

    async def show(q, view):
        try:
            if q.inline_message_id:
                await polite("emoji_ok", view, lambda t, k: q.bot.edit_message_text(t, inline_message_id=q.inline_message_id, reply_markup=k, parse_mode="HTML"))
            elif q.message is not None:
                await polite("emoji_group" if q.message.chat.id == db.val("panel_chat") else "emoji_shop", view, lambda t, k: q.message.edit_text(t, reply_markup=k, parse_mode="HTML"))
        except Exception as e:                       # the same page again is not an error worth showing
            LOG.info("edit: %s", type(e).__name__)

    # ---- the panel for Saved Messages ----
    @dp.inline_query()
    async def on_inline(q):
        if not mine(q):
            return await q.answer([], cache_time=0, is_personal=True)
        tab = (q.query.split() or [""])[-1]
        await polite("emoji_ok", view_of(tab, db.conf(), db), lambda text, k: q.answer([InlineQueryResultArticle(
            id="panel", title="پنل سلف", reply_markup=k, input_message_content=InputTextMessageContent(message_text=text, parse_mode="HTML"))], cache_time=0, is_personal=True))

    # ---- the bot's own chat: shop window ----
    @dp.message(private, F.reply_to_message, F.from_user.id == owner)
    async def on_answer(m):
        r = db.c.execute("select uid from support where mid=?", (m.reply_to_message.message_id,)).fetchone()
        if not r:
            return await m.answer("این پیام مشتری نیست؛ روی پیام خود مشتری ریپلای کن.")
        try:
            await m.copy_to(r[0])
        except Exception as e:
            LOG.info("answer: %s", type(e).__name__)
            return await m.answer("❌ نرسید؛ شاید ربات را بسته است.")
        await m.answer("✅ فرستاده شد.")

    @dp.message(private)
    async def on_message(m):
        uid = m.from_user.id
        if uid != owner and not (m.text or "").startswith("/") and in_talk(uid):
            if not allowed(uid):
                return await m.answer("پیام‌هایت زیاد شد؛ چند دقیقه بعد دوباره بنویس.")
            try:
                await to_owner(m.bot, m.from_user, "💬 <b>پیام پشتیبانی</b>", m)
            except Exception as e:
                LOG.warning("support: %s", type(e).__name__)
                return await m.answer("❌ پیام نرسید؛ کمی بعد دوباره بنویس.")
            return await m.answer("✅ به پشتیبانی رسید.")
        if uid == owner and m.text in ("پنل", "سلف", "panel"):
            return await m.answer("پنل در «ذخیره‌شده‌ها» باز می‌شود. همان‌جا بنویس: پنل")
        support.pop(uid, None)
        await polite("emoji_shop", shop(), lambda t, k: m.answer(t, reply_markup=k, parse_mode="HTML"))

    @dp.callback_query(F.data.startswith("s:"))
    async def on_shop(q):
        what, uid = q.data[2:], q.from_user.id
        LOOK["color"] = 1
        back = [btn("بازگشت", "s:home", BLUE)]
        support.pop(uid, None)
        if what == "buy":
            await show(q, (SHOP_BUY, kb([[btn("درخواست خرید", "s:order", GREEN)], back])))
        elif what == "guide":
            await show(q, (SHOP_GUIDE, kb([back])))
        elif what == "support":
            if uid == owner:
                return await q.answer("پیام مشتری‌ها همین‌جا می‌آید. برای جواب، روی پیامشان ریپلای کن.", show_alert=True)
            for k in [k for k, t in support.items() if time.time() - t > SUPPORT_WAIT]:
                support.pop(k)
            support[uid] = time.time()
            await show(q, (SHOP_SUPPORT, kb([back])))
        elif what == "order":
            if uid == owner:
                return await q.answer("این دکمه برای مشتری است؛ درخواستش همین‌جا به تو می‌رسد.", show_alert=True)
            key = "order:%d" % uid
            if time.time() - db.at(key) < 3600 or not allowed(uid):
                return await q.answer("درخواستت قبلاً رسیده؛ منتظر جواب باش.", show_alert=True)
            try:
                await to_owner(q.bot, q.from_user, "🛒 <b>درخواست خرید سلف</b>")
            except Exception as e:
                LOG.warning("order: %s", type(e).__name__)
                return await q.answer("نرسید؛ کمی بعد دوباره بزن.", show_alert=True)
            db.set_at(key, time.time())
            support[uid] = time.time()
            await show(q, ("✅ درخواستت رسید. جواب همین‌جا می‌آید؛ اگر چیزی می‌خواهی اضافه کنی، بنویس.", kb([back])))
        else:
            await show(q, shop())
        await q.answer()

    # ---- buttons of the panel ----
    @dp.callback_query()
    async def on_cb(q):
        if not mine(q):
            return await q.answer("فقط صاحب سلف.", show_alert=True)
        if not q.inline_message_id and not (q.message and q.message.chat.id == db.val("panel_chat")):      # a panel of an older version, still standing in the bot's chat
            await show(q, shop())
            return await q.answer("پنل حالا در «ذخیره‌شده‌ها» است. همان‌جا بنویس: پنل", show_alert=True)
        op, _, arg = (q.data or "").partition(":")
        if op == "noop":
            return await q.answer()
        db.set_val("wait", None)                      # any other button ends the waiting for a text
        note = None
        if op == "close":
            await show(q, ("پنل بسته شد. برای باز کردن بنویس: پنل", None))
        elif op == "v":
            await show(q, view_of(arg, db.conf(), db))
        elif op == "n":
            db.set_val("login_look", 1)               # self.py asks Telegram; the panel only shows
            await q.answer("چند لحظه صبر کن…")
            for _ in range(8):
                await asyncio.sleep(1)
                if not db.val("login_look"):
                    break
            return await show(q, section("login", db.conf(), db))
        elif op == "c" and arg.startswith("kill:"):
            a = next((a for a in db.val("logins") or [] if a["h"] == arg[5:] and not a["me"]), None)
            if a:
                await show(q, ("<b>این دستگاه از حسابت بیرون شود؟</b>\n📱 %s\n🌍 %s" % (esc(a["n"]), esc(a["p"])), kb([
                    [btn("بله", "k:" + a["h"], RED), btn("نه", "v:login", BLUE)]])))
        elif op == "k":
            if any(a["h"] == arg and not a["me"] for a in db.val("logins") or []):
                db.set_val("login_kill", {"h": arg, "ts": time.time()})
                note = "نتیجه به «ذخیره‌شده‌ها» می‌آید"
            await show(q, view_of("home", db.conf(), db))
        elif op == "b":
            db.set_val("job", {"k": "backup", "ts": time.time()})
            note = "فایل پشتیبان تا چند لحظه در «ذخیره‌شده‌ها» می‌آید"
        elif op == "r":
            look(db.conf())
            await show(q, (db.report_text(), kb([[btn("تازه کردن", "r:")], [btn("بازگشت", "v:report", BLUE)]])))
        elif op == "g":
            look(db.conf())
            await show(q, guide(arg))
        elif op == "l":
            tab, _, at = arg.partition(":")
            if tab in LISTS:
                await show(q, listing(tab, db.conf(), db, int(at or 0)))
        elif op == "a" and arg in ASK:
            db.set_val("wait", {"what": arg, "ts": time.time()})      # self.py takes the text from Saved Messages
            await show(q, ask(arg, db.conf(), db))
        elif op == "ap":
            tab, _, uid = arg.partition(":")
            name = dict(db.recent_people(50)).get(int(uid))
            if tab in PERSONS and name:
                db.add_person(tab, int(uid), name)
                note = "افزوده شد"
            await show(q, listing(tab if tab in PERSONS else "skip", db.conf(), db, 0))
        elif op == "c" and arg in ("clearmem", "off"):
            t = "همهٔ پیام‌های نگه‌داشته‌شده پاک شود؟" if arg == "clearmem" else "همهٔ کارهای سلف خاموش شود؟"
            await show(q, (t, kb([[btn("بله", "x:" + arg, RED), btn("نه", "v:mem" if arg == "clearmem" else "v:home", BLUE)]])))
        elif op == "dk" or op[:1] == "d" and op[1:] in LISTS:
            await show(q, remove(db, op[1:], arg))
            note = "حذف شد"
        elif op == "x" and arg == "clearmem":
            note = "حافظه پاک شد: %d پیام" % db.forget()
            await show(q, section("mem", db.conf(), db))
        elif op == "x" or op == "t" and arg in GROUP_OF and SECTIONS[arg][1]:
            res = []
            s = db.update(lambda s: res.append(change(s, arg)))
            tab, note, went = res[0]
            if not went:
                return await q.answer(note, show_alert=True)
            await show(q, view_of(GROUP_OF[arg] if op == "t" else tab, s, db))
            if arg == "p_pack" and s["p_pack"]:
                db.set_val("emoji_ok", None)              # try again: the rules of Telegram may have changed
                db.set_val("emoji_shop", None)
                db.set_val("emoji_group", None)
            if arg in BRIEF and SECTIONS[arg][1] and s[SECTIONS[arg][1]]:
                need = missing(arg, s, db)
                return await q.answer("✅ %s روشن شد\n\n%s" % (SECTIONS[arg][0], "ولی " + need if need else BRIEF[arg]), show_alert=True)
        await q.answer(note)


async def run():
    from aiogram import Bot, Dispatcher
    tf = STATE / "bot.json"
    of = STATE / "owner.txt"
    if not tf.exists():
        LOG.error("no bot token (state/bot.json)")
        return 1
    for _ in range(60):
        if of.exists():
            break
        await asyncio.sleep(2)            # wait for self.py to log in and write the owner id
    if not of.exists():
        LOG.error("owner not known yet")
        return 1
    owner = int(of.read_text().strip())
    token = json.loads(tf.read_text())["token"]
    bot = Bot(token)
    dp = Dispatcher()
    db = Store(STATE / "self.db")
    install(dp, db, owner)
    name = (await bot.get_me()).username
    db.set_val("bot", name)                               # self.py opens the panel there when he writes «پنل»

    async def pack():
        try:
            await make_pack(bot, db, owner, name)
        except Exception as e:
            LOG.warning("emoji pack: %s", str(e)[:150])

    async def panels():
        while True:
            try:
                await dp["post_panel"](bot)
            except Exception as e:
                LOG.warning("panels: %s", type(e).__name__)
            await asyncio.sleep(0.3)
    job, job2 = asyncio.create_task(pack()), asyncio.create_task(panels())
    LOG.info("AFGHAN SELF control bot rev %d ready", REV)
    await dp.start_polling(bot, handle_signals=False)
    job.cancel()
    job2.cancel()
    return 0


if __name__ == "__main__":
    os.umask(0o077)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger("aiogram").setLevel(logging.WARNING)
    sys.exit(asyncio.run(run()))
