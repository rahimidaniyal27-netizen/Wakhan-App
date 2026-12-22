#!/usr/bin/env python3
"""Read-only monitor of the music bot's OWN voice-chat UDP packets (headers only, nothing is changed or stored).
soundmon.py run <pid> <file>   -> one JSON line per second
soundmon.py show <file> <since_epoch>"""
import ctypes, json, os, re, socket, struct, sys, time

def ports(pid):
    ino = set()
    try:
        for f in os.listdir(f"/proc/{pid}/fd"):
            try:
                m = re.match(r"socket:\[(\d+)\]", os.readlink(f"/proc/{pid}/fd/{f}"))
            except OSError:
                continue
            if m:
                ino.add(m.group(1))
        out = set()
        for n in ("udp", "udp6"):
            if not os.path.exists(f"/proc/{pid}/net/{n}"):
                continue
            for l in open(f"/proc/{pid}/net/{n}").readlines()[1:]:
                c = l.split()
                if c[9] in ino:
                    out.add(int(c[1].rsplit(":", 1)[1], 16))
        return out
    except OSError:
        return set()

def udp_only(s):
    ins = [(0x30, 0, 0, 0), (0x54, 0, 0, 0xf0), (0x15, 0, 2, 0x40), (0x30, 0, 0, 9), (0x15, 3, 4, 17),
           (0x15, 0, 3, 0x60), (0x30, 0, 0, 6), (0x15, 0, 1, 17), (0x06, 0, 0, 128), (0x06, 0, 0, 0)]
    b = ctypes.create_string_buffer(b"".join(struct.pack("HBBI", *i) for i in ins))
    s.setsockopt(socket.SOL_SOCKET, 26, struct.pack("HL", len(ins), ctypes.addressof(b)))

def new():
    return dict(n=0, by=0, miss=0, gap=0, late=0, req=0, lost=0, rtt=0, nack=0)

def run(pid, path):
    s = socket.socket(socket.AF_PACKET, socket.SOCK_DGRAM, socket.htons(3))
    udp_only(s)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 21)
    s.setsockopt(socket.SOL_SOCKET, 35, 1)                       # kernel timestamps
    s.settimeout(0.5)
    P, tp, cur, st = ports(pid), time.time(), new(), {}
    pend, sec = {}, int(time.time())
    out = open(path, "a", buffering=1)
    while True:
        now = time.time()
        if now - tp > 1:
            P, tp = ports(pid), now
            if not os.path.exists(f"/proc/{pid}"):
                return
        if int(now) != sec:
            for k in [k for k, v in pend.items() if now - v > 2]:
                pend.pop(k); cur["lost"] += 1
            if cur["n"] or cur["req"] or cur["lost"]:
                cur["t"] = sec
                out.write(json.dumps(cur) + "\n")
            cur, sec = new(), int(now)
        try:
            d, anc, _, a = s.recvmsg(128, 64)
        except socket.timeout:
            continue
        t = now
        for lv, ty, v in anc:
            if ty == 35 and len(v) >= 16:
                x = struct.unpack("ll", v[:16]); t = x[0] + x[1] / 1e9
        h = (d[0] & 15) * 4 if d[0] >> 4 == 4 else 40
        if len(d) < h + 20:
            continue
        sp, dp, ln = struct.unpack("!HHH", d[h:h + 6])
        outg = a[2] == 4
        if (sp if outg else dp) not in P:
            continue
        p = d[h + 8:]
        if p[4:8] == b"\x21\x12\xa4\x42" and p[0] < 2:            # STUN keep-alive = round trip to Telegram
            ty, tx = struct.unpack("!H", p[:2])[0], bytes(p[8:20])
            if outg and ty == 1:
                pend.setdefault(tx, t); cur["req"] += 1
            elif not outg and ty == 0x101 and tx in pend:
                cur["rtt"] = max(cur["rtt"], round((t - pend.pop(tx)) * 1000))
            continue
        if p[0] >> 6 != 2:
            continue
        if 192 <= p[1] <= 223:                                    # RTCP: 205/1 = "packets of yours are missing"
            if not outg and p[1] == 205 and p[0] & 31 == 1:
                cur["nack"] += 1
            continue
        if not outg:
            continue
        seq, ssrc = struct.unpack("!H", p[2:4])[0], p[8:12] + bytes([p[1] & 127])
        cur["n"] += 1; cur["by"] += ln
        q = st.get(ssrc)
        if q:
            m = (seq - q[0]) & 0xffff
            if 1 < m < 1000:
                cur["miss"] += m - 1
            g = (t - q[1]) * 1000
            q[2] = q[2] * 0.98 + g * 0.02 if g < 3000 else 200.0
            if g < 3000 and q[2] < 45:                            # only a steady stream (audio), not probes
                cur["gap"] = max(cur["gap"], round(g))
                if g > 60:
                    cur["late"] += 1
            q[0], q[1] = seq, t
        else:
            st[ssrc] = [seq, t, 40.0]

def show(path, since):
    R = []
    try:
        for l in open(path):
            try:
                R.append(json.loads(l))
            except ValueError:
                pass
    except OSError:
        pass
    def line(name, r):
        a = [x for x in r if x["n"]]
        k = lambda f: sum(x[f] for x in r)
        print(f"{name} sec={len(a)} pkts={k('n')} kbps={round(k('by') * 8 / 1000 / max(1, len(a)))} missing={k('miss')} "
              f"late60={k('late')} maxgap={max([x['gap'] for x in r] or [0])}ms ping_lost={k('lost')}/{k('req')} "
              f"rtt_max={max([x['rtt'] for x in r] or [0])}ms nack={k('nack')}")
    line("NOW", [x for x in R if x["t"] >= since])
    line("ALL", R)
    M = {}
    for x in R:
        M.setdefault(x["t"] // 60, []).append(x)
    bad = [m for m, r in M.items() if sum(x["miss"] + x["late"] + x["lost"] + x["nack"] for x in r) or max(x["rtt"] for x in r) > 150]
    print(f"minutes={len(M)} bad={len(bad)}")
    for m in bad[-15:]:
        line(time.strftime("%H:%MZ", time.gmtime(m * 60)), M[m])

if sys.argv[1] == "run":
    run(int(sys.argv[2]), sys.argv[3])
else:
    show(sys.argv[2], float(sys.argv[3]))
