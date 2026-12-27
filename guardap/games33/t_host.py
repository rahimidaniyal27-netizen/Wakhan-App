"""a host who only watches loses the role after two minutes, a seated one keeps seat and role for ten"""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1])
import random, wludot as M; K = M.K; rng = random.Random(1)
for sit, gone in ((False, 125), (True, 605)):
    r = K.new_room("ABCDEF", 1, "a", 1000.); K.join(r, 2, "b", 1000.); assert M.act(r, 2, {"do": "seat", "t": 1}, 1000., rng) is None
    if sit: assert M.act(r, 1, {"do": "seat", "t": 0}, 1000., rng) is None
    t = 1000.
    while r["host"] == 1 and t < 3000: t += 5; K.touch(r, (2,), t); M.tick(r, t, rng)
    print("OK" if abs(t - 1000 - gone) <= 6 and r["host"] == 2 and K.person(r, 1) is None else "FAIL", sit, t - 1000)
