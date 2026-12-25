"""web3/ -> wkgames/mafia/ (what the bot serves under /wk/gs/mafia/<VERSION>/); the version is a sum of the content, so a phone reloads only what changed"""
import hashlib, os, re, shutil, sys
S = '/home/claude/mafia/web3/'; O = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/mafia/wkgames/mafia/'; O = O.rstrip('/') + '/'
shutil.rmtree(O, ignore_errors=True) if '/mafia' in O and O.startswith('/home/claude/') else sys.exit('where?'); os.makedirs(O)
files = ['index.html', 'mf.css', 'mf.js', 'app.js', 'tr.js', 'mfvoice.js', 'a/r.woff2', 'a/b.woff2', 'a/base_day.webp', 'a/base_night.webp', 'a/logo.webp'] + ['a/s/' + f for f in sorted(os.listdir(S + 'a/s'))]
R = '/home/claude/mafia/roles/w/'; roles = sorted(os.listdir(R)) if os.path.isdir(R) else []; H = hashlib.sha256()
for f in files: os.makedirs(os.path.dirname(O + f), exist_ok=True); shutil.copyfile(S + f, O + f)
for f in roles: os.makedirs(O + 'a/roles', exist_ok=True); shutil.copyfile(R + f, O + 'a/roles/' + f)
for d, _, l in sorted(os.walk(O)):
    for f in sorted(l): p = os.path.join(d, f); H.update((os.path.relpath(p, O) + '\0').encode()); H.update(open(p, 'rb').read())
open(O + 'VERSION', 'w').write('m' + H.hexdigest()[:9]); n = sum(len(l) for _, _, l in os.walk(O)); print(open(O + 'VERSION').read(), n, 'files', sum(os.path.getsize(os.path.join(d, f)) for d, _, l in os.walk(O) for f in l) // 1024, 'kB', 'roles', len(roles))
used = set(re.findall(r'"(?:s/)?([a-z]+)\.mp3|A \+ "([^"]+)"', open(O + 'app.js').read() + open(O + 'mf.js').read())); print(used)
