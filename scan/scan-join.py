import re, sys
src = open(sys.argv[1], encoding="utf-8").read(); L = src.splitlines()
def show(pat, ctx=2, limit=12):
    n = 0
    for i, l in enumerate(L):
        if re.search(pat, l):
            for j in range(max(0, i - ctx), min(len(L), i + ctx + 1)):
                print("%5d %s" % (j + 1, re.sub(r"[0-9]{6,12}:[A-Za-z0-9_-]{30,}", "<redacted>", L[j])[:140]))
            print("     ...")
            n += 1
            if n >= limit: break
    if not n: print("  (none)")
print("=== polling / allowed_updates"); show(r"start_polling|allowed_updates|resolve_used_update_types", 3, 6)
print("=== edited messages"); show(r"edited_message|edited_channel_post", 2, 8)
print("=== join requests"); show(r"chat_join_request|approve_chat_join|decline_chat_join|creates_join_request", 2, 8)
print("=== pfp_check"); show(r"^async def pfp_check|^def pfp_check", 25, 1)
print("=== captcha"); show(r"^async def captcha\(", 30, 1)
print("=== gbanned"); show(r"^def gbanned|^async def gbanned", 6, 1)
