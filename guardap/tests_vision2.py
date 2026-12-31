"""anti-porn rev 2 on harmless pictures with the real models (nothing may be removed), and the new looks with made-up answers. python3 tests_vision2.py MODELS PICTURES"""
import glob, os, sys, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); n = types.ModuleType("nsfw"); n.classify_images = lambda *a: {}; sys.modules["nsfw"] = n
import wkvision as V; V.DIR = sys.argv[1]; V.FP_DB = "/tmp/fp_t.sqlite"; bad = []
ok = lambda t, c: bad.append(t) if not c else None
ok("models", V.ready()); P = [p for d in ("data/n_food", "data/n_sport", "data2/n_any", "data/n_sticker", "data/n_meme") for p in sorted(glob.glob(sys.argv[2] + "/" + d + "/*.jpg"))[5:13]]
for p in P:
    V.begin(); e = V.enrich(p, {}); ok("harmless removed " + p, not V.frame_hits(e, 3))
ok("no errors %s" % V.STATS, V.STATS["errors"] == 0 and V.STATS["images"] == len(P))
q = P[0]; real = V._severity; V._quick = lambda im: (.9, .8, .7); V._severity = lambda im: (.9, .9, .9); V._S["big"] = types.SimpleNamespace(detect=lambda p: []); V.begin(); e = V.enrich(q, {}); ok("missed by the first look, seen by the severity model", V.frame_hits(e, 2) == ["WHOLE_EXPLICIT"] and V.STATS["gate_missed"] >= 1)
V._quick = lambda im: (0, 0, 0); full = V._rgb(q).size; run = V._S["marqo"].run; import numpy as np; N = [0]
def fake(a, b): N[0] += 1; return [np.array([[9., 0.]]) if N[0] > 1 else np.array([[0., 9.]])]
V._S["marqo"] = types.SimpleNamespace(run=fake); V.begin(); e = V.enrich(q, {}); ok("a bad part inside a harmless picture %s" % e, V.frame_hits(e, 2) == ["PART_EXPLICIT"] and V.frame_hits(e, 1) == []); V._severity = lambda im: (.9, .9, .5); N[0] = 0; V.begin(); ok("an unsure part does not count", V.frame_hits(V.enrich(q, {}), 3) == [])
print("\n".join(bad)); print("RESULT vision2: %s (%d pictures)" % ("OK" if not bad else "FAIL", len(P)))
