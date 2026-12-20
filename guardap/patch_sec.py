"""Security fixes for the guard bot (web.py + bot.py). Usage: patch_sec.py APP_DIR -> SEC_OK / SEC_OK already / SEC_FAIL
1. mini-app sign-in data is accepted for 24 hours (was 7 days)
2. Stars: pre-checkout and payment must match the order's currency (XTR) and exact amount; a charge id counts once;
   orders older than a day are not payable; refunds take the days back and tell the owner
3. promo codes: reserved by unpaid orders of the last hour, and one use per person"""
import os
import sys

APP = sys.argv[1]
EDITS = {
    "web.py": [
        ('        if time.time() - int(d.get("auth_date", "0") or 0) > 86400 * 7:',
         '        if time.time() - int(d.get("auth_date", "0") or 0) > 86400:          # WK_SEC_V1: 24 h, not 7 days'),
        ('async def order(req):\n    u = await user_of(req)',
         'def _promo_for(code, uid):\n'
         '    """promo code for this person: unpaid orders of the last hour hold a place; one use per person (WK_SEC_V1)"""\n'
         '    pr = B.promo_get(code)\n'
         '    if not pr:\n'
         '        return None\n'
         '    with B.db() as c0:\n'
         '        pend = c0.execute("select count(*) from orders where promo=? and status=\'new\' and ts>?", (pr["code"], int(time.time()) - 3600)).fetchone()[0]\n'
         '        mine = c0.execute("select count(*) from orders where promo=? and uid=? and status=\'done\'", (pr["code"], uid)).fetchone()[0]\n'
         '        row = c0.execute("select used, max from promos where code=?", (pr["code"],)).fetchone()\n'
         '    if mine or not row or row["used"] + pend >= row["max"]:\n'
         '        return None\n'
         '    return pr\n'
         '\n\n'
         'async def order(req):\n    u = await user_of(req)'),
        ('    pr = B.promo_get(d.get("promo"))\n    if pr:\n        k',
         '    pr = _promo_for(d.get("promo"), u["id"])\n    if pr:\n        k'),
        ('    await user_of(req)\n    pr = B.promo_get(req.query.get("code", ""))',
         '    u = await user_of(req)\n    pr = _promo_for(req.query.get("code", ""), u["id"])'),
    ],
    "bot.py": [
        ('    with db() as c:\n        o = c.execute("select status from orders where oid=?", (oid,)).fetchone()\n'
         '    await pq.answer(ok=bool(o and o["status"] == "new" and (pq.invoice_payload or "").startswith("wk:")),',
         '    with db() as c:\n        o = c.execute("select status, amount, cur, ts from orders where oid=?", (oid,)).fetchone()\n'
         '    good = bool(o and o["status"] == "new" and (pq.invoice_payload or "").startswith("wk:") and pq.currency == "XTR"\n'
         '                and o["cur"] == "XTR" and int(pq.total_amount) == int(round(float(o["amount"]))) and time.time() - int(o["ts"]) < 86400)\n'
         '    await pq.answer(ok=good,'),
        ('    oid = p.invoice_payload[3:]\n    with db() as c:\n        c.execute("update orders set method=? where oid=?", ("stars:" + p.telegram_payment_charge_id, oid))',
         '    oid = p.invoice_payload[3:]\n'
         '    with db() as c:\n'
         '        o0 = c.execute("select amount, cur from orders where oid=?", (oid,)).fetchone()\n'
         '        dup = c.execute("select 1 from orders where method=?", ("stars:" + p.telegram_payment_charge_id,)).fetchone()\n'
         '    if not o0 or dup or p.currency != "XTR" or o0["cur"] != "XTR" or int(p.total_amount) != int(round(float(o0["amount"]))):\n'
         '        log.warning("stars payment does not match order %s", oid)\n'
         '        try:\n'
         '            await m.bot.send_message(OWNER, "⚠️ Stars payment needs a manual check: order #%s, paid %s %s" % (oid, p.total_amount, p.currency))\n'
         '        except Exception:\n'
         '            pass\n'
         '        return\n'
         '    with db() as c:\n        c.execute("update orders set method=? where oid=?", ("stars:" + p.telegram_payment_charge_id, oid))'),
        ('# ---------------- expiry reminders (short, Dari + Pashto) ----------------',
         '@router.message(F.func(lambda m: getattr(m, "refunded_payment", None) is not None))\n'
         'async def refunded_stars(m: Message):\n'
         '    """A Stars refund takes the bought days back (WK_SEC_V1)."""\n'
         '    p = m.refunded_payment\n'
         '    with db() as c:\n'
         '        o = c.execute("select * from orders where method=?", ("stars:" + p.telegram_payment_charge_id,)).fetchone()\n'
         '        if not o or o["status"] != "done":\n'
         '            return\n'
         '        c.execute("update orders set status=\'refunded\' where oid=?", (o["oid"],))\n'
         '    g = group(o["cid"])\n'
         '    cut = int(o["days"]) * 86400\n'
         '    g["paid_until"] = max(int(time.time()), int(g["paid_until"]) - cut)\n'
         '    if "porn" in o.keys() and o["porn"]:\n'
         '        g["porn_until"] = max(int(time.time()), int(g.get("porn_until", 0)) - cut)\n'
         '    save(g)\n'
         '    logit(o["cid"], o["uid"], "refund", "%s XTR %s days" % (p.total_amount, o["days"]))\n'
         '    try:\n'
         '        await m.bot.send_message(OWNER, "↩️ Stars refund: order #%s, %s XTR, %s days removed from group %s" % (o["oid"], p.total_amount, o["days"], o["cid"]))\n'
         '    except Exception:\n'
         '        pass\n'
         '\n\n'
         '# ---------------- expiry reminders (short, Dari + Pashto) ----------------'),
    ],
}
src = {f: open(os.path.join(APP, f), encoding="utf-8").read() for f in EDITS}
if "WK_SEC_V1" in src["web.py"]:
    print("SEC_OK already"); raise SystemExit
for f, pairs in EDITS.items():
    s = src[f]
    for a, b in pairs:
        n = s.count(a)
        if n != 1:
            print(f"SEC_FAIL {f}: before-text found {n} times: {a[:60]!r}"); raise SystemExit(1)
        s = s.replace(a, b)
    compile(s, f, "exec")
    src[f] = s
for f, s in src.items():
    p = os.path.join(APP, f)
    open(p + ".new", "w", encoding="utf-8").write(s)
    os.replace(p + ".new", p)
print("SEC_OK")
