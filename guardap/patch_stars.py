"""Dollar and euro are not sold any more, Telegram Stars instead: the bot's own price card, and the old page's shop leads to the new one.
Usage: patch_stars.py WMENU_PY INDEX_HTML -> STARS_OK / STARS_FAIL"""
import os, sys
res, note = [], ""


def load(p):
    return open(p, encoding="utf-8").read()


p = sys.argv[1]
s = load(p)
if "WK_STARS_V1" not in s:
    ED = [('💳 <b>${usd}</b>  •  <b>€{eur}</b>  ویزا / مستر کارت', '⭐ <b>{stars}</b> استارز تلگرام'),
          ('💳 <b>${usd}</b>  •  <b>€{eur}</b>  ویزا / ماستر کارت', '⭐ <b>{stars}</b> د ټیلیګرام سټارز'),
          ('💳 <b>${usd}</b>  •  <b>€{eur}</b>  Visa / Mastercard', '⭐ <b>{stars}</b> Telegram Stars'),
          ('"ماهانه {afn} افغانی", "{irt} تومان • ${usd} • €{eur}"', '"ماهانه {afn} افغانی", "{irt} تومان • {stars} استارز"'),
          ('"میاشتنی {afn} افغانۍ", "{irt} تومان • ${usd} • €{eur}"', '"میاشتنی {afn} افغانۍ", "{irt} تومان • {stars} سټارز"'),
          ('"{irt} Toman • ${usd} • €{eur}"', '"{irt} Toman • {stars} Stars"'),
          ('           "usd": fmt(q("USD")),', '           "stars": fmt(web.conv(p["month_irt"], "XTR", p)),      # WK_STARS_V1\n           "usd": fmt(q("USD")),')]
    if all(s.count(a) == 1 for a, _b in ED):
        for a, b in ED:
            s = s.replace(a, b)
        compile(s, p, "exec")
        res.append((p, s))
    else:                                    # another wording on the server: leave the price card alone, the shop itself does not need it
        note = " price_card=unchanged"
p = sys.argv[2]
s = load(p)
if "WK_STARS_V1" not in s:
    if "function go(p){PAGE=p;" not in s or "async function buy()" not in s or "function planPick(m)" not in s:
        print("STARS_FAIL %s: shop functions not found" % os.path.basename(p)); raise SystemExit(1)
    s = s.rstrip("\n") + ('\n<script>/* WK_STARS_V1: buying happens in the new red page only */(function(){var g=window.go,to=function(){location.href="/wk/?p=plan"+location.hash};'
                          'window.go=function(p){if(p==="plan"){to();return}return g.apply(this,arguments)};window.planPick=to;window.buy=to;})();</script>\n')
    res.append((p, s))
for p, s in res:
    open(p + ".new", "w", encoding="utf-8").write(s); os.replace(p + ".new", p)
print("STARS_OK" + ("" if res else " already") + note)
