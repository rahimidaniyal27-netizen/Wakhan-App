#!/usr/bin/env python3
"""Mechanical check of a server script for the three Telegram bots (guard, music, self).
Usage: check_installer.py <script.sh> [--offline]
Prints one line per check: OK / FAIL / WARN, and a last line «VERDICT ...». Exit code 1 when anything FAILs.
It finds rule breaks a machine can see. It does not replace reading the script."""
import hashlib, re, subprocess, sys, urllib.request

path = next((a for a in sys.argv[1:] if not a.startswith("--")), None)
offline = "--offline" in sys.argv
if not path:
    sys.exit(__doc__)
src = open(path, encoding="utf-8").read()
code = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith("#"))
bad = warn = 0


def ok(t): print("OK   " + t)


def fail(t):
    global bad
    bad += 1
    print("FAIL " + t)


def note(t):
    global warn
    warn += 1
    print("WARN " + t)


def lines(rx, text=None):
    return [i for i, l in enumerate((text or src).splitlines(), 1) if not l.lstrip().startswith("#") and re.search(rx, l)]


p = subprocess.run(["bash", "-n", path], capture_output=True, text=True)
ok("bash syntax") if p.returncode == 0 else fail("bash syntax: " + p.stderr.strip()[:200])

# --- read-only scripts (diagnosis) need no backup and no rollback
writes = lines(r"\bsystemctl (restart|start|stop|enable|disable|daemon-reload)\b|\binstall -|\bcp -a\b|\bmv \b|\brm -|\bsed -i\b|\bln -s|\bpip\b.*\binstall\b")
readonly = not [i for i in writes if not re.search(r"rm -rf? \"?\$\{?(TMP|T|D)\b", src.splitlines()[i - 1])]
print("INFO kind=" + ("read-only" if readonly else "changes the server"))

# --- download rules
raw = "raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App"
hosts = set(re.findall(r"https?://([A-Za-z0-9.-]+)", code))
extra = hosts - {"raw.githubusercontent.com", "api.telegram.org", "127.0.0.1", "localhost", "sub.kabulcafe.uk", "music.kabulcafe.uk"}
if extra:
    note("other addresses in the script, look at each: " + ", ".join(sorted(extra)))
if "raw.githubusercontent.com" in code:
    ok("code comes from our own repository") if raw in code else fail("raw.githubusercontent.com used, but not our repository")
    vals = dict(re.findall(r"^\s*(\w*COMMIT\w*)=([0-9a-fA-F]+)\s*$", code, re.M))
    pins = re.findall(r"Wakhan-App/([0-9a-f]{40})/", code)
    if pins or (vals and all(len(v) == 40 for v in vals.values())):
        ok("pinned to a full commit")
    else:
        fail("download is not pinned to a full 40-character commit")
    if re.search(r"Wakhan-App/(main|master|musicbot-core)/", code):
        fail("download from a moving branch")
    ok("sha256 is checked") if re.search(r"sha256sum", code) and re.search(r"[0-9a-f]{64}", code) else fail("no sha256 check of the download")
    # do the files really have the sums written in the script?
    if not offline:
        base = "https://" + raw + "/"
        sums = set(re.findall(r"\b[0-9a-f]{64}\b", code))
        seen = 0
        for commit in set(vals.values()) | set(pins):
            for name in sorted(set(re.findall(r"\b((?:guardap|selfap)/[\w./-]+|musicbot-core\.tgz)", code)) |
                               {"guardap/" + n for n in re.findall(r"\[([\w.-]+\.(?:py|html|woff2|json))\]=[0-9a-f]{64}", code)}):
                try:
                    b = urllib.request.urlopen(base + commit + "/" + name, timeout=40).read()
                except Exception as e:
                    if getattr(e, "code", 0) != 404:
                        note("could not download %s: %s" % (name, type(e).__name__))
                    continue
                seen += 1
                h = hashlib.sha256(b).hexdigest()
                ok("sum matches: " + name) if h in sums else fail("sum of %s at %s is not in the script" % (name, commit[:8]))
        if not seen:
            note("no file could be compared with its sum — compare by hand")
if lines(r"Authorization"):
    fail("Authorization header, line %s" % lines(r"Authorization"))
if lines(r"curl\b.*(-k\b|--insecure)|verify=False"):
    fail("certificate check switched off")
if lines(r"(curl|wget)\b[^\n|]*\|\s*(sudo )?(ba)?sh\b"):
    fail("a download is run without being checked first")

# --- never touch
for rx, what in ((r"systemctl\s+(?!is-active|show|status|cat)\S+\s+.*\bafghan-guard\b", "the afghan-guard service"),
                 (r"systemctl\s+(?!is-active|show|status|cat)\S+\s+.*\b(xray|x-ui|wg-quick|openvpn|marzban)\b", "VPN / Xray"),
                 (r"/usr/local/etc/xray|/etc/wireguard|/etc/openvpn|/usr/local/x-ui", "VPN / Xray files"),
                 (r"prepare-web\.py", "prepare-web.py"),
                 (r"\b(ufw|iptables|nft)\b\s+(-A|-I|-D|-F|allow|deny|delete|flush|add)", "the firewall"),
                 (r"systemctl\s+(restart|stop|disable)\s+.*\bwakhan-app\b", "the Wakhan app service"),
                 (r"\breboot\b|\bshutdown\b", "a reboot")):
    l = lines(rx)
    fail("touches %s, line %s" % (what, l)) if l else None

# --- secrets
l = [i for i in lines(r"\b(cat|echo|printf|say|print|head|tail|grep)\b.*(\.env\b|secrets\.env|\.session\b|bot\.json|api\.json)")
     if not re.search(r">\s*\S*(bot|api)\.json|grep -q|cut -d= -f1|\[ -f|2>/dev/null \|\| echo none|json\.load|<redacted>", src.splitlines()[i - 1])]
note("may print a secret file, read line %s" % l) if l else ok("no secret file is printed")
if re.search(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b|AIza[0-9A-Za-z_-]{30,}", src):
    fail("a real-looking token or key is written in the script")
if re.search(r"journalctl|\$LOG|logs/", code) and "redacted" not in src:
    note("prints log lines without hiding tokens (no «<redacted>» filter)")
if lines(r">>\s*\S*\.env\b"):
    note("adds a line to an .env file, line %s" % lines(r">>\s*\S*\.env\b"))

# --- owner format
ok("yellow copy markers") if "▼▼▼ از اینجا کپی کن ▼▼▼" in src and "▲▲▲ تا اینجا ▲▲▲" in src else fail("copy markers ▼▼▼ … ▲▲▲ are missing")
if not readonly:
    ok("right-server check") if re.search(r"\$\(hostname\)\"?\s*(=|!=)|\[ -L \"?\$APP/current|FAIL app layout|wrong server", code) else fail("no right-server check (hostname or app folder)")
    ok("output is printed on every exit (trap)") if re.search(r"trap \w+ EXIT", code) else fail("no trap … EXIT: a crash would print nothing to copy")
    ok("survives a lost connection (trap HUP)") if re.search(r"trap '' HUP", code) else note("no trap '' HUP: stops half-way when the phone locks")
    ok("backup before the change") if re.search(r"backup|\bBK\b|cp -a \"\$OLD\" \"\$NEW\"", code, re.I) else fail("no backup")
    ok("automatic rollback") if re.search(r"rollback", code, re.I) else fail("no rollback")
    ok("second run is recognised") if re.search(r"already", code) else note("no «already installed» exit")
    ok("waits for the service") if re.search(r"is-active", code) else fail("never checks that the service runs")
    if re.search(r"journalctl", code) and not re.search(r"--since", code):
        fail("counts log lines without --since: lines of the OLD version would be blamed on the new one")
    if re.search(r"journalctl[^\n]*--since", code):
        note("log errors are counted: make sure SINCE is taken after the old version has stopped (mini20 rolled back because of this)")
print("VERDICT %s fail=%d warn=%d" % ("BLOCK" if bad else "MACHINE-OK (now read it)", bad, warn))
sys.exit(1 if bad else 0)
