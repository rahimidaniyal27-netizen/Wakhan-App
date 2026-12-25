# build.py DEST REV  -- DEST is real24, real25 or sim/app; REV is 23, 24 or 25
import os, sys, shutil, subprocess
R = "/home/claude/rig"; SRC = "/home/ubuntu/wakhan"
dest, rev = sys.argv[1], int(sys.argv[2])
assert dest in ("real24", "real25", "sim/app") and rev in (23, 24, 25), "bad arguments"
D = os.path.join(R, dest)
if os.path.isdir(D) and not os.path.islink(D): shutil.rmtree(D)
shutil.copytree(SRC, D, symlinks=True, ignore=lambda d, n: [x for x in n if x.startswith("backup-") or x in ("venv", "__pycache__", "wakhan.db", "wakhan.db-wal", "wakhan.db-shm")])
for f in ("chess.js", "games.js"): shutil.copy("/home/claude/old_guard/wakhan-guard-old/" + f, D)
os.symlink(R + "/venv", D + "/venv")
open(D + "/.env", "w").write("BOT_TOKEN=123456:TESTtokenTESTtokenTESTtokenTESTtoken\nOWNER_ID=1\n")
def layer(folder, patch, ok):
    for f in ("mini.html", "wmini.py", "wmini_tr.py"): shutil.copy(folder + "/" + f, D)
    out = subprocess.run([sys.executable, "-B", folder + "/" + patch, D + "/index.html"], capture_output=True, text=True)
    last = (out.stdout.strip().splitlines() or [out.stderr[-300:]])[-1]; print(patch, last)
    assert last.startswith(ok), "patch failed"
# rev 24 files come from the commit the mini24 installer downloads (the working tree of the repo has moved on)
src24 = R + "/src24"; os.makedirs(src24, exist_ok=True)
for f in ("mini.html", "wmini.py", "wmini_tr.py", "patch_pc.py"):
    open(src24 + "/" + f, "wb").write(subprocess.check_output(["git", "-C", "/home/claude/mb/repo", "show", "48198eb96472775700e82523908c33ccacf60967:guardap/" + f]))
if rev >= 24: layer(src24, "patch_pc.py", "PC_OK")
if rev >= 25: layer("/home/claude/mb/safe", "patch_pc2.py", "PC2_OK")
r = subprocess.run([sys.executable, "-c", 'exec(open("%s/head.py",encoding="utf-8").read()); tables()' % R], env=dict(os.environ, RIG_APP=D), capture_output=True, text=True)
print((r.stdout + "\n".join(l for l in r.stderr.splitlines() if "Error" in l or "Traceback" in l)).strip())
assert r.returncode == 0 and os.path.isfile(D + "/data/wakhan.db"), r.stderr[-1500:]
print("built", D, "rev", rev)
