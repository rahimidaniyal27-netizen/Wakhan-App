"""WAKHAN Guard — «پیکربندی» with the names of everybody who runs the group, and «راهنما» with every command and what it does (30.12.2026):
in the group (a private panel), in the private chat with the bot («راهنما» or the button in the start message). The mini app has its own page (wmini)."""
import re, time
import wkx as X

P = None
APP = {}
# section: key of the old detailed page, title, icon, [(command, what it does, who: "" everybody · "a" admins with the right · "o" owner and senior · "m" the main owner)]
CMDS = [
 ("m", "مدیریت اعضا", ("ban", "🚫"), [
  ("سکوت", "ساکت کردن؛ «سکوت 2 ساعت» با زمان", "a"), ("حذف سکوت", "آزاد کردن", "a"), ("اخطار", "یک اخطار؛ «حذف اخطار» برمی‌دارد", "a"), ("بن", "بیرون و مسدود؛ «حذف بن» آزاد می‌کند", "a"),
  ("بن پاک", "بن و پاک شدن پیام‌هایش", "a"), ("اخراج", "بیرون، بدون مسدودی", "a"), ("برگشت", "آخرین بن یا سکوت را برمی‌گرداند", "a"), ("تنظیم ویژه", "آزاد از قفل‌ها، جز پورن", "a"), ("تایید عضو", "عضو تازه زودتر آزاد شود", "a"),
  ("لیست سکوت", "«لیست بن» هم همین‌طور", "a"), ("پاکسازی لیست سکوت", "همه آزاد؛ «پاکسازی لیست بن» هم", "a")]),
 ("c", "پاکسازی", ("trash", "🧹"), [
  ("پاکسازی", "پنل: انتخاب کن چه پاک شود؛ «پاکسازی عکس» هم می‌شود", "a"), ("حذف", "پیام ریپلای‌شده؛ «حذف 100» آخرین‌ها", "a"), ("حذف 10 دقیقه", "پیام‌های همان مدت؛ «حذف 2 ساعت»", "a"), ("حذف همه", "همهٔ پیام‌های یک نفر، با ریپلای", "a"),
  ("پاکسازی خودکار 03:00", "هر روز سر ساعت؛ تا 5 وقت", "o"), ("پاکسازی دیلیت اکانت", "بیرون کردن اکانت‌های حذف‌شده", "a"), ("پاکسازی ربات‌ها", "بیرون کردن ربات‌های غیرادمین", "a"), ("بن پاک روشن", "هر بن، پیام‌ها را هم پاک کند", "o")]),
 ("l", "قفل‌ها", ("lock", "🔒"), [
  ("قفل لینک", "به جای لینک، نام هر قفل؛ «بازکردن لینک»", "a"), ("قفل لینک اخطار", "با مجازات: اخطار، سکوت یا بن", "a"), ("قفل‌ها", "وضعیت همهٔ قفل‌ها", "a"), ("قفل همه", "همه یک‌جا؛ «بازکردن همه»", "a"),
  ("قفل گروپ", "بستن چت؛ «بازکردن گروپ»", "a"), ("قفل گروپ 2 ساعت", "می‌بندد و خودش باز می‌کند", "a"), ("قفل گروپ 23 تا 7", "هر شب خودکار", "a"), ("لیمیت 10 30", "هر عضو 10 پیام در 30 دقیقه؛ «لیمیت خاموش»", "a"), ("فیلتر کلمه", "کلمهٔ ممنوع؛ «لیست فیلتر»", "a")]),
 ("p", "محافظت", ("shield", "🛡"), [
  ("ضد پورن روشن", "عکس، فیلم، گیف، استیکر و لینک پورن", "a"), ("ضد فلود روشن", "همین‌طور: ضد تبچی، ضد حمله، ضد خیانت، کپچا، ضد فحش", "a"), ("پورنه", "یاد دادن به ربات با ریپلای؛ «خشونته»، «مواده»", "a"), ("خرابه", "این رسانه بد است؛ نوعش را می‌پرسد", "a"), ("سالمه", "این رسانه سالم است", "a"),
  ("امنیت", "وضعیت امنیت گروپ", "a"), ("پشتیبان گروپ", "نگه‌داری نام، عکس و ادمین‌ها؛ «بازگردانی»", "m"), ("ورود روشن", "هر ورود از ربات رد شود", "a"), ("کانال اجباری @id", "عضویت در کانال شرط چت", "a"), ("اد اجباری 3", "«اد 3 1 روز» موقت است", "a"), ("لینک جدید", "لینک قبلی ربات باطل می‌شود", "o")]),
 ("r", "مقام‌ها و ادمین‌ها", ("crown", "👑"), [
  ("ترفیع", "ادمین امن می‌سازد؛ «تنزل» برمی‌دارد", "o"), ("تنظیم مالک", "یک مالک دیگر؛ «حذف مالک»", "m"), ("تنظیم مالک+", "مالکی که مالک و ارشد هم تعیین می‌کند", "m"), ("لیست مالکان", "مالک‌های این گروپ", "a"), ("تنظیم ارشد", "همهٔ حق‌ها؛ «حذف ارشد»، «لیست ارشد»", "m"),
  ("پیکربندی", "نام همهٔ مالک‌ها، ارشدها و ادمین‌ها", "o"), ("ادمین‌ها", "امن یا دستی بودن هر ادمین", ""), ("دسترسی", "حق‌های یک ادمین", "o"), ("تنظیم لقب", "لقب نمایشی؛ وزیر، سلطان، ملکه", "m"), ("خیانت", "کدام کار ادمین هشدار یا عزل دارد", "m"), ("امن", "ادمین‌های دستی، ادمین امن شوند", "m"), ("ادمین ناشناس", "ریپلای: آن شخص ادمین ناشناس شود؛ «عزل ناشناس»", "o")]),
 ("w", "خوش‌آمد و متن‌ها", ("welcome", "👋"), [
  ("تنظیم خوش‌آمد متن", "«خوش‌آمد روشن / خاموش»", "a"), ("تنظیم عکس خوش‌آمد", "ریپلای روی عکس", "a"), ("تنظیم قوانین متن", "«قوانین» برای همه", "a"), ("پاسخ کلمه = جواب", "پاسخ خودکار؛ «پاسخ‌ها»", "a"), ("پیام روزانه 09:00 متن", "هر روز سر ساعت", "a"), ("کانال لاگ", "گزارش کارها در کانال تو", "a"), ("تبلیغ", "متن و قیمت تبلیغ گروپ", "")]),
 ("t", "ابزارها", ("time", "⏰"), [
  ("تنظیمات", "پنل همهٔ تنظیم‌ها", "a"), ("تگ", "صدا زدن اعضا؛ «توقف تگ»", "a"), ("سنجاق", "«حذف سنجاق»", "a"), ("آمار", "کارت هفته؛ «آمار ماهانه»، «آمار من»", ""), ("آمار 10 نفر", "فعال‌ترین‌های امروز", ""), ("آمار 23", "هر شب آمار و 5 نفر فعال", "a"),
  ("یادآوری 2", "2 ساعت بعد صدایت می‌زند؛ «یادآوری 30» = 30 دقیقه", ""), ("ترجمه", "ریپلای روی متن", ""), ("ایدی", "آیدی و اطلاعات", ""), ("لینک گروپ", "لینک دعوت", ""), ("هوا کابل", "آب و هوای هر شهر", ""), ("اوقات نماز کابل", "وقت نماز هر شهر", ""), ("تنظیم شهر گروپ کابل", "شهر و ساعت گروپ", "a"),
  ("تاریخ", "امروز، شمسی و میلادی", ""), ("ارز", "«ارز 100 دالر»، «قیمت یورو»", ""), ("گزارش", "پیام بد را به مدیران خبر بده", ""), ("رای بن", "رای‌گیری روی پیام کسی", "")]),
 ("f", "سرگرمی", ("game", "🎮"), [
  ("بیو", "بیوی آماده؛ «بیو غمگین»، عاشقانه، خشن، سنگین، خنده‌دار، انگیزشی، شاد", ""), ("جوک", "یا «فکاهی»؛ «جوک کوتاه»، «جوک ملا»", ""), ("شعر", "«شعر حافظ»، سعدی، مولانا", ""), ("داستان", "داستان کوتاه", ""), ("دیالوگ", "گفت‌وگوی کوتاه", ""), ("فال حافظ", "فال", ""),
  ("فونت احمد", "نام با خط‌های زیبا", ""), ("استیکر", "ریپلای روی عکس؛ «عکس کن» برعکس", ""), ("+", "امتیاز به یک نفر، با ریپلای؛ «-» کم می‌کند", ""), ("لیست امتیاز", "«امتیاز من»", ""), ("بگو: متن", "ربات همان را می‌گوید", "a"),
  ("بازی", "منوی همهٔ بازی‌ها", ""), ("تاس", "دارت، بسکتبال، فوتبال، بولینگ، اسلات", ""), ("حدس کلمه", "مسابقه، معما، این یا آن، حقیقت یا جرأت", ""), ("رتبه", "امتیاز فعالیت؛ «برترین‌ها»", ""), ("جوک خاموش", "هر سرگرمی را خاموش کن: بیو، شعر، ارز…", "a")]),
 ("e", "اعضا", ("id", "🪪"), [
  ("تایید اصل", "ریپلای روی معرفی یک عضو؛ ثبت می‌شود", "a"), ("اصل من", "اصلت را روی پیام ریپلای‌شده می‌فرستد", ""), ("اصل", "با ریپلای؛ اصل همان شخص", ""), ("حذف اصل", "«لیست اصل» برای ادمین‌ها", ""), ("تولد 15 حمل", "روز تولدت؛ ربات همان روز تبریک می‌گوید؛ «تولدها»", ""),
  ("نجوا", "پیام پنهان فقط برای همان شخص", ""), ("پیوی", "درخواست چت خصوصی", ""), ("تگ نکن", "در تگ‌ها صدایت نزند", "")]),
 ("s", "اشتراک", ("premium", "💎"), [("اشتراک", "وضعیت اشتراک گروپ", "")]),
]


# the help the way the owner approved it on 30 Dec 2026: one page per section, the commands grouped by what they do, one short line each.
# (key, title, icon, line under the title, [(what it does, icon, who, [(command, one line)])]);  who: "" everybody, a admins, o owner and senior, m owner.
# No quote boxes: on an iPhone the text in a quote jumps to the left (seen on the owner's phone).
HELP = [
 ("m", "مدیریت اعضا", ("guard", "🛡"), "با ریپلای روی پیام شخص", [
  ("ساکت کردن", ("mute", "🔇"), "a", [("سکوت", "دیگر نمی‌تواند بنویسد"), ("سکوت 2 ساعت", "خودش بعد از 2 ساعت باز می‌شود"), ("حذف سکوت", "دوباره می‌تواند بنویسد"), ("لیست سکوت", "همهٔ ساکت‌شده‌ها"), ("پاکسازی لیست سکوت", "همه آزاد می‌شوند")]),
  ("بیرون کردن", ("ban", "⛔"), "a", [("بن", "بیرون و مسدود"), ("بن پاک", "بن، با پاک شدن پیام‌هایش"), ("اخراج", "بیرون، ولی می‌تواند برگردد"), ("حذف بن", "از مسدودی آزاد می‌شود"), ("لیست بن", "همهٔ مسدودها"), ("پاکسازی لیست بن", "همه آزاد می‌شوند")]),
  ("هشدار و کمک", ("warn", "⚠"), "a", [("اخطار", "یک اخطار ثبت می‌شود"), ("حذف اخطار", "یک اخطار کم می‌شود"), ("برگشت", "آخرین بن یا سکوت را پس می‌گیرد"), ("تنظیم ویژه", "از قفل‌ها آزاد، جز پورن"), ("تایید عضو", "عضو تازه زودتر آزاد شود")])]),
 ("c", "پاکسازی", ("trash", "🗑"), "نجوا و پیام سنجاق‌شده هیچ وقت پاک نمی‌شود", [
  ("پاک کردن پیام", ("chat", "💬"), "a", [("پاکسازی", "پنل باز می‌شود؛ انتخاب کن"), ("پاکسازی عکس", "فقط همان نوع"), ("حذف", "همان پیام، با ریپلای"), ("حذف 100", "100 پیام آخر"), ("حذف 10 دقیقه", "پیام‌های 10 دقیقهٔ آخر"), ("حذف همه", "همهٔ پیام‌های یک نفر، با ریپلای")]),
  ("بیرون کردن اضافی‌ها", ("group", "👥"), "a", [("پاکسازی دیلیت اکانت", "اکانت‌های حذف‌شده"), ("پاکسازی ربات‌ها", "ربات‌هایی که ادمین نیستند")]),
  ("خودکار", ("time", "⏳"), "o", [("پاکسازی خودکار 03:00", "هر روز سر ساعت؛ تا 5 وقت"), ("بن پاک روشن", "هر بن، پیام‌ها را هم پاک کند")])]),
 ("l", "قفل‌ها", ("lock", "🔒"), "به جای «لینک» نام هر قفل را بنویس", [
  ("قفل یک چیز", ("link", "🔗"), "a", [("قفل لینک", "لینک پاک می‌شود"), ("قفل لینک اخطار", "با مجازات: اخطار، سکوت یا بن"), ("بازکردن لینک", "دوباره آزاد"), ("قفل‌ها", "وضعیت همهٔ قفل‌ها"), ("قفل همه", "همه یک‌جا"), ("بازکردن همه", "همه آزاد")]),
  ("بستن گروپ", ("night", "🌙"), "a", [("قفل گروپ", "چت بسته می‌شود"), ("بازکردن گروپ", "چت باز می‌شود"), ("قفل گروپ 2 ساعت", "خودش باز می‌کند"), ("قفل گروپ 23 تا 7", "هر شب خودکار")]),
  ("کلمه و تعداد", ("filter", "🚫"), "a", [("فیلتر کلمه", "این کلمه پاک می‌شود"), ("لیست فیلتر", "کلمه‌های ممنوع"), ("لیمیت 10 30", "هر نفر 10 پیام در 30 دقیقه"), ("لیمیت خاموش", "بدون محدودیت")])]),
 ("p", "محافظت", ("shield", "🛡"), "به جای «روشن» بنویس «خاموش» تا بسته شود", [
  ("نگهبان‌ها", ("antiporn", "🔞"), "a", [("ضد پورن روشن", "عکس، فیلم، گیف، استیکر و لینک"), ("ضد تبچی روشن", "اکانت‌های تبلیغاتی"), ("ضد فلود روشن", "پیام‌های پشت سر هم"), ("ضد حمله روشن", "ورود گروهی و ناگهانی"), ("ضد خیانت روشن", "ادمینی که خرابکاری کند"), ("ضد فحش روشن", "دشنام"), ("کپچا روشن", "عضو تازه باید ثابت کند آدم است"), ("امنیت", "وضعیت امنیت گروپ")]),
  ("یاد دادن به ربات", ("bulb", "💡"), "a", [("پورنه", "با ریپلای؛ پاک و یاد گرفته می‌شود"), ("خشونته", "همین‌طور برای خشونت"), ("مواده", "همین‌طور برای مواد"), ("خرابه", "نوعش را خودش می‌پرسد"), ("سالمه", "اشتباه بود، سالم است")]),
  ("ورود به گروپ", ("key", "🔑"), "a", [("ورود روشن", "هر ورود از ربات رد شود"), ("کانال اجباری @id", "اول عضو کانال، بعد چت"), ("اد اجباری 3", "اول 3 نفر اضافه کند"), ("اد 3 1 روز", "همان، ولی فقط 1 روز")]),
  ("لینک گروپ", ("refresh", "🔄"), "o", [("لینک جدید", "لینک قبلی ربات باطل می‌شود")]),
  ("نسخهٔ پشتیبان", ("copy", "📋"), "m", [("پشتیبان گروپ", "نام، عکس و ادمین‌ها نگه داشته می‌شود"), ("بازگردانی", "همه را برمی‌گرداند")])]),
 ("r", "ادمین‌ها", ("crown", "👑"), "با ریپلای روی پیام شخص", [
  ("ساختن و برداشتن", ("star", "⭐"), "o", [("ترفیع", "ادمین می‌شود"), ("تنزل", "از ادمینی برداشته می‌شود"), ("دسترسی", "حق‌های یک ادمین"), ("ادمین ناشناس", "ادمین بی‌نام می‌شود"), ("عزل ناشناس", "برداشته می‌شود"), ("پیکربندی", "نام همهٔ مالک‌ها، ارشدها و ادمین‌ها")]),
  ("مالک و ارشد", ("crown", "👑"), "m", [("تنظیم ارشد", "همهٔ حق‌ها را دارد"), ("حذف ارشد", "برداشته می‌شود"), ("تنظیم مالک", "یک مالک دیگر"), ("تنظیم مالک+", "مالکی که مالک و ارشد هم می‌سازد"), ("حذف مالک", "برداشته می‌شود"), ("تنظیم لقب", "وزیر، سلطان، ملکه و …")]),
  ("ضد خیانت", ("alert", "🚨"), "m", [("خیانت", "کدام کار هشدار یا عزل دارد"), ("امن", "ادمین‌های دستی، امن شوند")]),
  ("لیست‌ها", ("log", "🗒"), "a", [("لیست مالکان", "مالک‌های این گروپ"), ("لیست ارشد", "ارشدهای این گروپ")]),
  ("دیدن", ("info", "ℹ"), "", [("ادمین‌ها", "ادمین‌های این گروپ")])]),
 ("w", "خوش‌آمد و متن‌ها", ("welcome", "👋"), "به جای «متن» نوشتهٔ خودت را بگذار", [
  ("خوش‌آمد و قانون", ("rules", "📜"), "a", [("تنظیم خوش‌آمد متن", "متن خوش‌آمد"), ("تنظیم عکس خوش‌آمد", "ریپلای روی عکس"), ("خوش‌آمد روشن", "یا «خوش‌آمد خاموش»"), ("تنظیم قوانین متن", "متن قانون‌ها")]),
  ("پیام خودکار", ("megaphone", "📣"), "a", [("پاسخ کلمه = جواب", "ربات خودش جواب می‌دهد"), ("پاسخ‌ها", "همهٔ جواب‌های خودکار"), ("پیام روزانه 09:00 متن", "هر روز سر ساعت"), ("کانال لاگ", "گزارش کارها در کانال تو")]),
  ("خواندن", ("text", "🔤"), "", [("قوانین", "قانون‌های گروپ"), ("تبلیغ", "متن و قیمت تبلیغ گروپ")])]),
 ("t", "ابزارها", ("settings", "⚙"), "کارهای روزانهٔ گروپ", [
  ("مدیریت گروپ", ("pin", "📌"), "a", [("تنظیمات", "پنل همهٔ تنظیم‌ها"), ("تگ", "صدا زدن اعضا"), ("توقف تگ", "همان لحظه می‌ایستد"), ("سنجاق", "با ریپلای"), ("حذف سنجاق", "از بالا برداشته می‌شود"), ("آمار 23", "هر شب ساعت 23 آمار روز"), ("تنظیم شهر گروپ کابل", "شهر و ساعت گروپ")]),
  ("آمار", ("stats", "📊"), "", [("آمار", "کارت هفته"), ("آمار ماهانه", "کارت ماه"), ("آمار من", "فقط خودت"), ("آمار 10 نفر", "فعال‌ترین‌های امروز")]),
  ("هر روز به درد می‌خورد", ("calendar", "📅"), "", [("یادآوری 2", "2 ساعت بعد صدایت می‌زند"), ("یادآوری 30", "30 دقیقه بعد"), ("ترجمه", "ریپلای روی متن"), ("ارز", "نرخ‌ها؛ «ارز 100 دالر»"), ("تاریخ", "امروز، شمسی و میلادی"), ("هوا کابل", "آب و هوای هر شهر"), ("اوقات نماز کابل", "وقت نماز هر شهر")]),
  ("گروپ و اعضا", ("report", "🚩"), "", [("ایدی", "آیدی و اطلاعات"), ("لینک گروپ", "لینک دعوت"), ("گزارش", "پیام بد را به مدیران خبر بده"), ("رای بن", "رای‌گیری روی پیام کسی")])]),
 ("f", "سرگرمی", ("game", "🎲"), "هر بار چیز تازه، بدون تکرار", [
  ("خواندنی", ("note", "📝"), "", [("بیو", "«بیو غمگین»، عاشقانه، خشن، شاد و …"), ("جوک", "«جوک کوتاه»، «جوک ملا»"), ("شعر", "«شعر حافظ»، سعدی، مولانا"), ("داستان", "داستان کوتاه"), ("دیالوگ", "گفت‌وگوی کوتاه"), ("فال حافظ", "فال")]),
  ("بازی", ("mafia", "🎩"), "", [("بازی", "منوی همهٔ بازی‌ها"), ("حدس کلمه", "بازی سریع در گروپ"), ("مسابقه", "سوال و جواب"), ("معما", "کی زودتر می‌داند"), ("این یا آن", "انتخاب کن"), ("حقیقت یا جرأت", "یکی را بردار"), ("تاس", "دارت، بسکتبال، فوتبال، بولینگ، اسلات")]),
  ("ساختنی", ("photo", "🖼"), "", [("فونت احمد", "نام با خط‌های زیبا"), ("استیکر", "ریپلای روی عکس"), ("عکس کن", "ریپلای روی استیکر")]),
  ("امتیاز", ("heart", "❤"), "", [("+", "با ریپلای؛ امتیاز می‌دهد"), ("-", "با ریپلای؛ کم می‌کند"), ("لیست امتیاز", "بهترین‌ها"), ("امتیاز من", "امتیاز خودت"), ("رتبه", "امتیاز فعالیت")]),
  ("برای مدیریت", ("bot", "🤖"), "a", [("بگو: متن", "ربات همان را می‌گوید"), ("جوک خاموش", "هر سرگرمی همین‌طور خاموش می‌شود")])]),
 ("e", "اعضا", ("id", "🆔"), "معرفی، تولد و پیام خصوصی", [
  ("اصل", ("fingerprint", "🔍"), "", [("اصل من", "اصلت را برای همان شخص می‌فرستد"), ("اصل", "با ریپلای؛ اصل همان شخص"), ("حذف اصل", "اصل خودت پاک می‌شود")]),
  ("ثبت اصل", ("check", "✅"), "a", [("تایید اصل", "ریپلای روی معرفی یک عضو"), ("لیست اصل", "همهٔ اصل‌های ثبت‌شده")]),
  ("تولد", ("bell", "🔔"), "", [("تولد 15 حمل", "ربات همان روز تبریک می‌گوید"), ("تولدها", "تولدهای نزدیک")]),
  ("خصوصی", ("lock", "🔒"), "", [("نجوا", "پیام پنهان فقط برای یک نفر"), ("پیوی", "درخواست چت خصوصی"), ("تگ نکن", "در تگ‌ها صدایت نزند")])]),
 ("s", "اشتراک", ("premium", "💎"), "خرید و تمدید در مینی‌اپ است", [
  ("اشتراک گروپ", ("credit", "🪙"), "", [("اشتراک", "چند روز مانده است")])]),
]
WHO = {"": "همه", "a": "ادمین‌ها", "o": "مالک و ارشد", "m": "فقط مالک"}


def sections(full):
    """what this person sees: somebody without a post in a group sees only the commands for everybody"""
    out = []
    for key, title, ic, line, gs in HELP:
        gs = [g for g in gs if full or g[2] == ""]
        if gs:
            out.append((key, title, ic, line, gs))
    return out


def row(c, d):
    return "\u200f<code>%s</code>: %s" % (X.h(c), X.h(d))      # <code>: a tap copies the command (the owner wants that)


def menu(full, cb, last, top=""):
    """the first page: three hints and a button for every section, the four that are used most in red"""
    t = ("\u200f<b>راهنمای دستورها</b> %s\n%s\u200fچه کاری می‌خواهی بکنی؟ یک بخش را بزن.\n\n\u200f<b>چهار نکته</b> %s\n\u200fروی پیام شخص <b>ریپلای</b> کن، بعد دستور را بنویس.\n\u200fروی دستور بزنی، <b>کاپی</b> می‌شود.\n"
         "\u200fزمان هم می‌گیرد: <code>سکوت 2 ساعت</code>\n\u200fجستجو: <code>راهنما سکوت</code>" % (P.E("help", "❓"), top, P.E("bulb", "💡")))
    bs = [button(s[1], cb % s[0], "danger" if s[0] in "mclp" else None) for s in sections(full)]
    return t, P.KB([bs[i:i + 2] for i in range(0, len(bs), 2)] + last)


def button(text, data, style=None):
    b = {"text": text, "callback_data": data}      # without a style it is quiet and grey (P.B would make it blue)
    if style:
        b["style"] = style
    return b


def section(full, key, cb, last):
    ss = sections(full)
    n = next((i for i, s in enumerate(ss) if s[0] == key), None)
    if n is None:
        return None
    _, title, ic, line, gs = ss[n]
    most = max(gs, key=lambda g: len(g[3]))[2]          # who may use most of this page stands once under the title, not at every line
    t = "\u200f<b>%s</b> %s\n\u200f<i>%s</i>" % (title, P.E(*ic), ("برای %s · " % WHO[most] if full else "") + line)
    for name, gi, w, rows in gs:
        t += "\n\n\u200f<b>%s</b> %s%s\n%s" % (name, P.E(*gi), " <i>%s</i>" % (WHO[w] if w == "m" else "برای " + WHO[w]) if full and w != most else "", "\n".join(row(c, d) for c, d in rows))
    nav = [button("بخش قبل", cb % ss[n - 1][0]), button("بخش بعد", cb % ss[(n + 1) % len(ss)][0])] if len(ss) > 1 else []
    return t, P.KB([nav, [button("همهٔ بخش‌ها", cb % "z0", "danger")]] + last)


def find(full, q, cb, last):
    """«راهنما سکوت»: the commands with this word, and the way to their sections"""
    n = lambda x: P._norm(x).replace("\u200c", " ").lower()
    w, hit = n(q), []
    for key, title, _, _, gs in sections(full):
        for _, _, who, rows in gs:
            hit += [(0 if n(c) == w else 1 if n(c).startswith(w) else 2, key, title, c, d, who) for c, d in rows if w in n(c)]
    hit.sort(key=lambda x: x[0])
    if not hit:
        return menu(full, cb, last, "\u200fدستوری به نام <b>%s</b> پیدا نشد.\n" % X.h(q[:40]))
    hit = hit[:8]
    t = "\u200f<b>%s</b> %s\n\n%s" % (X.h(q[:40]), P.E("search", "🔍"), "\n".join(row(c, d) + (" <i>(%s)</i>" % WHO[w_] if full and w_ else "") for _, _, _, c, d, w_ in hit))
    ks = list(dict.fromkeys((h[1], h[2]) for h in hit))[:4]
    return t, P.KB([[button(b, cb % a) for a, b in ks[i:i + 2]] for i in range(0, len(ks), 2)] + [[button("همهٔ بخش‌ها", cb % "z0", "danger")]] + last)


# ---------------- in the group ----------------
def hook_help():
    if getattr(P.page_help, "_wk_x", False):
        return
    old, old_l = P.page_help, P.help_lines

    async def page_help(bot, cid, uid, sec=None, q=None):
        role = await P.role_of(bot, cid, uid)
        last = [[P.B("تنظیمات", "wp:s", "success"), button("بستن", "wp:x")] if role else [button("بستن", "wp:x")]]
        if q:
            return find(bool(role), q, "wp:h:%s", last)
        if not sec or re.fullmatch(r"z\d", sec):
            return menu(bool(role), "wp:h:%s", last)
        if sec == "l" and role:
            last.insert(0, [P.B("باز کردن تنظیمات قفل‌ها", "wp:s:l1", "success")])
        r = section(bool(role), sec, "wp:h:%s", last)
        return r or await old(bot, cid, uid, sec, q)

    def help_lines(sec, zz=""):
        L, foot = old_l(sec, zz)
        for a, b in (("«برگرداندن بن»</b> · <b>«برگرداندن سکوت»", "«برگشت»"), ("«ورود با تأیید روشن»", "«ورود روشن»"), ("«ورود با تأیید دستی»", "«ورود دستی»"), ("«ورود با تأیید خاموش»", "«ورود خاموش»"),
                     ("«یادآوری 2 ساعت متن»", "«یادآوری 2»")):
            L = [x.replace(a, b) for x in L]
        for k, title, ic, rows in CMDS:
            home = {"c": "m", "e": "f"}.get(k, k)
            if home == sec:
                have = " ".join(L)
                L = L + ["%s %s — %s" % (P.E(*ic), P._c(c), X.h(d)) for c, d, w in rows if "«%s»" % X.h(c) not in have]
        return L, foot
    page_help._wk_x = True
    P.page_help, P.help_lines, P.HELP_INDEX = page_help, help_lines, None


# ---------------- everybody who runs the group ----------------
async def _configure(m, g):
    import wowners, wrank, wkowners
    bot, cid, uid = m.bot, m.chat.id, m.from_user.id
    await APP["_del"](bot, cid, m.message_id)
    mp = await P.admin_map(bot, cid, fresh=True)
    me = await P._me(bot, cid, fresh=True)
    getattr(P, "_MEM", {}).clear()
    ids = set(mp)
    sen = [i for i in (g["s"].get("seniors") or []) if i in ids]
    if len(sen) != len(g["s"].get("seniors") or []):
        g["s"]["seniors"] = sen
        APP["save"](g)
    who = lambda u: X.link(u.id, X.name(u))
    done, S = set(), []
    row = None
    try:
        row = wowners.current(cid)
    except Exception:
        pass
    main = [who(a.user) for a in mp.values() if a.status == "creator"]
    done |= {i for i, a in mp.items() if a.status == "creator"}
    if row and row["user_id"] not in done:
        done.add(row["user_id"]); main.append(X.link(row["user_id"], X.h(str(row["name"] or row["user_id"])[:28])))
    S.append(("crown", "👑", "مالک اصلی", main or ["پیدا نشد (سازنده ناشناس است)"]))
    co = wkowners.owners(cid)
    nm = {}
    if co:
        with APP["db"]() as c:
            nm = {r[0]: r[1] for r in c.execute("select user_id, name from wk_owners where chat_id=?", (cid,)).fetchall()}
    S.append(("crown", "👑", "مالک‌ها", ["%s%s" % (X.link(i, nm.get(i) or str(i)), " (مالک+)" if plus else "") for i, plus in sorted(co.items(), key=lambda x: -x[1]) if i not in done]))
    done |= set(co)
    S.append(("star", "🎖", "ارشدها", [who(mp[i].user) for i in sen if i not in done]))
    done |= set(sen)
    rest = [(i, a) for i, a in mp.items() if i not in done and not a.user.is_bot]
    S.append(("shield", "🛡", "ادمین از طریق ربات (امن)", [who(a.user) for i, a in rest if wrank._editable(a)]))
    S.append(("warn", "⚠️", "ادمین دستی از تلگرام", [who(a.user) for i, a in rest if not wrank._editable(a)]))
    S.append(("bot", "🤖", "ربات‌های ادمین", [who(a.user) for i, a in mp.items() if a.user.is_bot]))
    warn = await P._bot_warnings(bot, cid)
    t = "%s <b>پیکربندی انجام شد</b>\n" % P.E("refresh", "🔄")
    for ic, fb, title, xs in S:
        if xs:
            t += "\n%s <b>%s</b> (%d)\n%s\n" % (P.E(ic, fb), title, len(xs), "\n".join("• " + x for x in xs[:50]) + ("\n…" if len(xs) > 50 else ""))
    if any(x[2].startswith("ادمین دستی") and x[3] for x in S):
        t += "\n<i>ادمین دستی را ربات نمی‌تواند عزل کند. برای امن شدن: از تلگرام بردار، بعد روی پیامش «ترفیع» بزن.</i>\n"
    t += "\n%s ربات: %s" % (P.E("bot", "🤖"), "ادمین با حق‌های کامل ✅" if me is not None and me.status == "administrator" and not warn else (warn or "ادمین نیست ⛔"))
    await P.show(bot, cid, uid, t, P.KB([[P.B("باز کردن تنظیمات", "wp:s", "success")], [P.B("بستن", "wp:x", "danger")]]), page="s", home="s")


# ---------------- in the private chat ----------------
CB = "wp:Y:hp:%s"


def app_row():
    """the green button that opens the mini app (only allowed in a private chat)"""
    try:
        import wmini
        return [[{"text": "باز کردن مینی‌اپ", "web_app": {"url": wmini.app_url()}, "style": "success"}]]
    except Exception:
        return []


def runs_a_group(uid):
    """does he have something to say in any group (known lists only, nothing is asked)"""
    try:
        import wstaff
        if uid == APP.get("OWNER") or wstaff.is_staff(uid):
            return True
    except Exception:
        pass
    if any(uid in (v[1] or {}) for v in list(P._ADMS.values())):
        return True
    for a in list((APP.get("ADM") or {}).values()):
        try:
            if a[3] == uid or uid in a[1]:
                return True
        except Exception:
            continue
    with APP["db"]() as c:
        for q in ("select 1 from wk_owners where user_id=? limit 1", "select 1 from wakhan_group_owners where user_id=? limit 1"):
            try:
                if c.execute(q, (uid,)).fetchone():
                    return True
            except Exception:
                continue
    return False


async def private(m):
    tx = P._norm(m.text)
    mt = re.fullmatch(r"/?(?:(?:راهنما|help)(?:@\w+)?(?:\s+(.{1,40}))?|(?:راهنمای دستورها|دستورات|دستورها)(?:@\w+)?)", tx, re.I)
    if m.from_user is None or not mt:
        return False
    full = runs_a_group(m.from_user.id)
    t, k = find(full, mt.group(1), CB, []) if mt.group(1) and mt.group(1) != "دستورها" else menu(full, CB, app_row())
    return bool(await X.send(m.bot, m.chat.id, t, k))


async def on_callback(q, op, parts):
    if q.message is None or q.message.chat.type != "private":
        return await q.answer()
    full, key = runs_a_group(q.from_user.id), parts[3] if len(parts) > 3 else ""
    t, k = section(full, key, CB, []) or menu(full, CB, app_row())
    await q.answer()
    if op == "hp":
        return await X.edit(q, t, k)
    return await X.send(q.bot, q.message.chat.id, t, k)     # «hs»: from the start message, which stays


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    hook_help()
    P._configure = _configure
    import wowner
    if not getattr(wowner.handle_private, "_wk_h", False):
        old = wowner.handle_private

        async def handle_private(m):
            try:
                if await private(m):
                    return True
            except Exception as e:  # noqa: BLE001
                P._log("help pm: %s" % type(e).__name__)
            return await old(m)
        handle_private.__dict__.update(getattr(old, "__dict__", {}))
        handle_private._wk_h = True
        wowner.handle_private = handle_private
    X.CB["h"] = on_callback


# ---------------- the page of the mini app ----------------
def more_topics(topics):
    """puts the commands the mini app's own list does not have yet into its topics; new topics for cleaning and for the members"""
    who = {"": "", "a": "ادمین", "o": "مالک و ارشد", "m": "مالک"}
    have = {c for t in topics for i in t["items"] for c in [i.get("c", "")] + i["x"]}
    for k, title, ic, rows in CMDS:
        its = []
        for c, d, w in rows:
            if c in have:
                continue
            it = {"c": c, "d": d, "x": [], "s": [], "r": who[w], "reply": 1 if "ریپلای" in d or c in ("بن پاک", "پورنه", "خرابه", "سالمه", "تنظیم مالک", "تنظیم مالک+") else 0}
            it["q"] = P._norm("%s %s" % (c, d)).lower()
            its.append(it)
        if not its:
            continue
        t = next((t for t in topics if t["key"] == k), None)
        if t is not None:
            t["items"] += its
        else:
            topics.insert(min(len(topics), 1 if k == "c" else 7), {"key": k, "title": title, "icon": {"c": "trash", "e": "group"}.get(k, "help"), "foot": "پیام‌های 47 ساعت آخر پاک می‌شود؛ نجوا و پیام سنجاق‌شده می‌ماند" if k == "c" else "اصل و تولد را هر گروپ جدا نگه می‌دارد", "items": its})
