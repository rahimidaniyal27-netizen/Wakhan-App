"""Incremental so400m prompt embeddings: embed only the prompts missing from hv_text_so400m.npz and rewrite it in the exact
prompt order of hv_text.npz (names/kind arrays identical to the base bank). Run alone: the fp16 text tower needs ~3 GB RAM."""
import os, sys, time, numpy as np, onnxruntime as ort
from tokenizers import Tokenizer
import hv_prompts as HP

base = np.load("hv_text.npz")
names, kind = [str(x) for x in base["names"]], [str(x) for x in base["kind"]]
have = {}
if os.path.isfile("hv_text_so400m.npz"):
    z = np.load("hv_text_so400m.npz")
    for n, k, v in zip([str(x) for x in z["names"]], [str(x) for x in z["kind"]], z["vecs"]):
        have[(n, k)] = v.astype(np.float32)
missing = [(n, k) for n, k in zip(names, kind) if (n, k) not in have]
print("base prompts", len(names), "cached so400m", len(have), "missing", len(missing))
if missing:
    tok = Tokenizer.from_file("models/so400m_tokenizer.json").compile()
    so = ort.SessionOptions(); so.intra_op_num_threads = 2
    sess = ort.InferenceSession("models/so400m_text_model_fp16.onnx", so, providers=["CPUExecutionProvider"])
    inp = sess.get_inputs()[0]

    def embed(texts):
        ids = np.array([list(tok.encode(t).ids) for t in texts], np.int64)
        out = sess.run(["pooler_output"], {inp.name: ids})[0].astype(np.float32)
        return out / np.linalg.norm(out, axis=1, keepdims=True)

    t0 = time.time()
    for i, (n, k) in enumerate(missing):
        e = embed([t.format(n) for t in HP.T]).mean(0); e /= np.linalg.norm(e)
        have[(n, k)] = e.astype(np.float32)
        print("  %d/%d %s (%.0fs)" % (i + 1, len(missing), n[:50], time.time() - t0), flush=True)
vecs = np.stack([have[(n, k)] for n, k in zip(names, kind)]).astype(np.float32)
np.savez("hv_text_so400m.npz", names=np.array(names), vecs=vecs, kind=np.array(kind))
chk = np.load("hv_text_so400m.npz")
assert list(chk["names"]) == names and list(chk["kind"]) == kind and chk["vecs"].shape == (len(names), vecs.shape[1])
print("so400m bank prompts", len(names), "dim", vecs.shape[1])
