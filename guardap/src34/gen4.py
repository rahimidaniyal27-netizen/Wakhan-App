# Sample: the admins of ONE group — live list, rights one by one, what makes an admin lose his post at once, and how a hand-made admin becomes one the bot can remove
import json, re
s3 = open('gen3.py').read(); exec(s3[:s3.index('\nOUT = {}')])
exec(s3[s3.index('def ghead('):s3.index('hero = ')])
OUT = {}
I.update(crown='<path d="M3 7l4.500 4L12 5l4.500 6L21 7l-2 11H5Z"/>', check='<path d="M20 6 9 17l-5-5"/>')
TB = (('خلاصه', 'Group'), ('محافظت', 'GProtect'), ('ادمین‌ها', 'Admins'), ('اعضا', 'Members'), ('بیشتر', 'More'))
def ghead4(on):
    h = ghead(0); seg = ''.join('<a href="%s.dc.html"%s style="flex: 1; text-align: center; font-weight: 700; font-size: 12.5px; line-height: 36px; height: 36px; border-radius: 12px; %s">%s</a>' % (f, ' aria-current="page"' if i == on else '', 'background: #fff; color: #C02350' if i == on else 'color: #fff', t) for i, (t, f) in enumerate(TB))
    a = h.index('<nav aria-label'); b = h.index('>', a) + 1
    return h[:b] + seg + '</nav>'
live = '<span style="display: flex; align-items: center; gap: 6px; height: 26px; padding: 0 10px; border-radius: 13px; background: #E4F8F4; color: #0B7F73; font-weight: 700; font-size: 11.5px"><i style="width: 7px; height: 7px; border-radius: 50%; background: #12A08F"></i>زنده</span>'
def head2(t, right): return '<div style="margin: 14px 20px 8px; display: flex; justify-content: space-between; align-items: center"><h2 style="margin: 0; font-weight: 800; font-size: 14.5px">%s</h2>%s</div>' % (t, right)
def note(k, t, sub, b, href):
    return '<a href="%s.dc.html" style="position: relative; z-index: 2; display: flex; align-items: center; gap: 10px; margin: 12px 16px 0; background: #fff; border-radius: 20px; %s; padding: 10px 12px">%s<span style="flex: 1; min-width: 0"><b style="display: block; font-weight: 800; font-size: 13.5px; line-height: 1.4">%s</b><span style="color: %s; font-weight: 500; font-size: 11.5px">%s</span></span><span style="font-weight: 700; font-size: 12.5px; color: #fff; background: %s; border-radius: 12px; height: 34px; line-height: 34px; padding: 0 14px">%s</span></a>' % (href, SH, pic(k, 42), t, MUT, sub, RED, b)
adm = lambda n, i, name, sub, s, c, first=False: row(gav(n, *i), '<bdi>%s</bdi>' % name, sub, st(s, c) + CH, first, 'a', 'Admin')
C = (('#D42B5C',), ('#5A3FC0',), ('#0B7F73',), ('#2A56B8',), ('#8A5600',))
OUT['Admins'] = ('ادمین‌های همان گروپ', ghead4(2) + note('shield', '2 ادمین دستی داری', 'ربات نمی‌تواند عزلشان کند', 'امن کن', 'Safe') + head2('6 ادمین', live) +
    lst([adm('A', C[0], 'Ahmad', 'همهٔ دسترسی‌ها', 'مالک', 'ban', True), adm('Z', C[1], 'Zohal', 'امروز: 2 سکوت، 9 پاک', 'ارشد', 'mute'), adm('M', C[2], 'Mansor', 'امروز: 1 بن، 14 پاک', 'امن', 'free'), adm('S', C[3], 'Sahar', 'امروز کاری نکرده', 'امن', 'free'), adm('H', C[4], 'Hamid', 'امروز: 4 بن', 'دستی', 'warn'), adm('N', C[1], 'Navid', 'امروز: 1 پاک', 'دستی', 'warn')]) +
    '<div style="height: 10px"></div>' + lst([row(pic('report'), 'چه کاری ادمین را عزل کند', '6 قانون روشن', CH, True, 'a', 'Betray')]) + tabs(0))
sww = lambda t, sub, on, first=False: row('', t, sub, sw(on), first).replace('padding: 7px 12px; min-height: 52px', 'padding: 5px 14px; min-height: 45px')
OUT['Admin'] = ('دسترسی‌های یک ادمین', chrome('دسترسی‌ها', 'PULSAR', 'Admins', 150) + '<section style="position: relative; z-index: 2; margin: 12px 16px 0; background: #fff; border-radius: 22px; %s; padding: 11px 13px; display: flex; align-items: center; gap: 12px">%s<span style="flex: 1; min-width: 0"><b style="display: block; font-weight: 800; font-size: 16px; line-height: 1.4">Mansor</b><span style="color: %s; font-weight: 500; font-size: 11.5px">ادمین از 12 روز پیش · توسط Ahmad</span></span>%s</section>' % (SH, gav('M', '#0B7F73', 46), MUT, st('امن', 'free')) +
    head2('در تلگرام', '<span style="color: %s; font-weight: 500; font-size: 11.5px">همان لحظه ثبت می‌شود</span>' % MUT) + lst([sww('پاک کردن پیام', '', True, True), sww('بن و سکوت', '', True), sww('سنجاق پیام', '', True), sww('دعوت با لینک', '', True), sww('مدیریت ویس‌چت', '', False), sww('تغییر نام و عکس گروپ', '', False), sww('ادمین کردن دیگران', '', False)]) +
    h2('در ربات') + lst([sww('عوض کردن تنظیمات', '', False, True), sww('ارشد گروپ', 'همهٔ دسترسی‌ها، جز مالک', False)]) +
    '<div style="display: flex; gap: 10px; margin: 12px 16px 0">%s%s</div>' % (btn('کارهای او', 'plum', 'flex: 1'), btn('عزل از ادمینی', 'solid', 'flex: 1')))
rl = lambda k, t, s, v, c, first=False: row(pic(k), t, s, st(v, c) + CH, first)
OUT['Betray'] = ('چه کاری ادمین را عزل کند', chrome('ضد خیانت', 'چه کاری ادمین را همان لحظه عزل کند', 'Admins', 150) + '<div style="position: relative; z-index: 2; margin-top: 12px">' + lst([rl('report', 'بن یا بیرون کردن', '6 نفر در 3 دقیقه', 'عزل', 'ban', True), rl('flood', 'سکوت دادن', '12 نفر در 3 دقیقه', 'عزل', 'ban'), rl('crown', 'ادمین کردن کسی', 'بدون اجازهٔ مالک', 'عزل', 'ban'), rl('group', 'برداشتن ادمین دیگر', 'هر بار', 'عزل', 'ban'), rl('photo', 'عوض کردن نام یا عکس گروپ', 'خودش هم برمی‌گردد', 'هشدار', 'warn'), rl('captcha', 'اضافه کردن ربات ناشناس', 'ربات هم بیرون می‌شود', 'عزل', 'ban')]) + '</div>' +
    h2('بعد از عزل') + lst([row(pic('welcome'), 'آزاد کردن قربانی‌ها', 'بن و سکوتِ همان چند دقیقه', sw(True), True), row(pic('bell'), 'خبر به مالک', 'در پیوی، با دکمهٔ «برگردان»', sw(True))]) +
    '<p style="margin: 12px 22px 0; color: %s; font-weight: 500; font-size: 12px; line-height: 1.7">پاک کردن دسته‌جمعیِ پیام‌ها را تلگرام به ربات‌ها خبر نمی‌دهد؛ این حق را فقط به آدم مطمئن بده.</p>' % MUT)
stp = lambda n, t, s: '<div style="display: flex; gap: 12px; padding: 10px 0"><span style="width: 28px; height: 28px; flex: none; border-radius: 50%%; background: #FFE6E3; color: #C02350; font-weight: 800; font-size: 14px; display: flex; align-items: center; justify-content: center">%s</span><span><b style="display: block; font-weight: 700; font-size: 13.5px; line-height: 1.5">%s</b><span style="color: %s; font-weight: 500; font-size: 12px; line-height: 1.6">%s</span></span></div>' % (n, t, MUT, s)
done = '<span style="display: flex; align-items: center; gap: 5px; color: #0B7F73; font-weight: 700; font-size: 12px">%sامن شد</span>' % svg(I['check'], 16)
OUT['Safe'] = ('ادمین دستی ← ادمین امن', chrome('ادمین امن', 'یک بار برای هر ادمین، بدون دادن اکانت', 'Admins', 150) + '<section style="position: relative; z-index: 2; margin: 12px 16px 0; background: #fff; border-radius: 22px; %s; padding: 6px 15px">%s%s%s</section>' % (SH, stp(1, 'در تلگرام از ادمینی بردارش', 'مدیران گروپ ← نام او ← عزل'), stp(2, 'ربات همان لحظه دوباره ادمینش می‌کند', 'با همان دسترسی‌ها و همان لقب'), stp(3, 'تمام', 'از حالا اگر خیانت کند، ربات خودش عزلش می‌کند')) +
    head2('ادمین‌های دستی', live) + lst([row(gav('H', '#8A5600'), 'Hamid', 'منتظر برداشتن تو', st('دستی', 'warn'), True), row(gav('N', '#5A3FC0'), 'Navid', 'با همهٔ دسترسی‌های قبلی', done)]) +
    '<div style="margin: 14px 16px 0">%s</div>' % btn('باز کردن گروپ در تلگرام', 'solid', 'width: 100%; height: 46px; line-height: 46px; font-size: 14px'))
for k, (t, b) in OUT.items(): open(P + k + '.dc.html', 'w').write(page(k, t, b))
c = json.load(open(P + 'canvas.json'))
for i, k in enumerate(OUT):
    c['boards'][k + '.dc.html'] = dict(x=470 * i, y=3856, w=390, h=844, title=OUT[k][0], is_interactive=True, radius=28)
    if k + '.dc.html' not in c['order']: c['order'].append(k + '.dc.html')
json.dump(c, open(P + 'canvas.json', 'w'), ensure_ascii=False, separators=(',', ':'))
exec(s2[s2.index('L = {v: k'):])
