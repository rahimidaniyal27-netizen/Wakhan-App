"""Build data/porndomains.npy from three public adult-domain blocklists (sorted 64-bit hashes).
Run weekly by a systemd timer; the bot picks the new file up by itself within 10 minutes.
Keeps the old file whenever a download looks wrong (too small, broken, or far smaller than last time)."""
import hashlib, os, re, sys, tempfile, time, urllib.request
import numpy as np
APP = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(APP, "data", "porndomains.npy")
LISTS = ["https://raw.githubusercontent.com/blocklistproject/Lists/master/porn.txt",
         "https://raw.githubusercontent.com/StevenBlack/hosts/master/alternates/porn-only/hosts",
         "https://raw.githubusercontent.com/Sinfonietta/hostfiles/master/pornography-hosts"]
DOM = re.compile(r"^(?:[a-z0-9-]{1,63}\.)+[a-z]{2,24}$")
SKIP = {"localhost", "localhost.localdomain", "local", "broadcasthost", "0.0.0.0"}
domains, got = set(), 0
for url in LISTS:
    try:
        raw = urllib.request.urlopen(url, timeout=120).read(80 * 1024 * 1024).decode("utf-8", "ignore")
    except Exception as exc:
        print(f"list failed: {url.split('/')[3]} {type(exc).__name__}"); continue
    n = 0
    for line in raw.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        d = (parts[1] if len(parts) >= 2 and parts[0] in ("0.0.0.0", "127.0.0.1") else parts[0]).lower().strip(".")
        if d.startswith("www."):
            d = d[4:]
        if d in SKIP or not DOM.match(d):
            continue
        domains.add(d); n += 1
    got += 1
    print(f"list ok: {url.split('/')[3]} {n}")
if got == 0 or len(domains) < 50000:
    print(f"DOMAINS_FAIL too few ({len(domains)}); old file kept"); sys.exit(1)
arr = np.array(sorted(int.from_bytes(hashlib.blake2b(d.encode(), digest_size=8).digest(), "big") for d in domains), np.uint64)
arr = np.unique(arr)
try:
    old = np.load(OUT, allow_pickle=False)
    if len(arr) < 0.6 * len(old):
        print(f"DOMAINS_FAIL new list much smaller ({len(arr)} vs {len(old)}); old file kept"); sys.exit(1)
except FileNotFoundError:
    pass
os.makedirs(os.path.dirname(OUT), exist_ok=True)
fd, tmp = tempfile.mkstemp(dir=os.path.dirname(OUT), suffix=".npy"); os.close(fd)
np.save(tmp, arr); os.chmod(tmp, 0o644); os.replace(tmp, OUT)
print(f"DOMAINS_OK {len(arr)} domains from {got} lists")
