"""the players: everyone different, everyone seated"""
def suitw(t, **k): return [dict(n="male_elegantsuit01", tex="../../../../../../../tex/suit_%s.png" % t, **k)]
SHOES = [dict(n="shoes03", rough=.25, sub=1, sheen=0)]
TBL = .775
def rest(side, x=.13, y=-.44, out=.0): k = 1 if side == "l" else -1; return dict(wrist=(k * x, y, TBL + .028), pole=(k * .9, .15, .25), palm=(0, 0, -1), fingers=(-k * (.75 - out), -.65, -.05), curl=16)
def open_(side): k = 1 if side == "l" else -1; return dict(wrist=(k * .27, -.45, TBL + .03), pole=(k * .9, .2, .3), palm=(0, 0, -1), fingers=(k * -.15, -1, -.04), curl=10)
def chin(side): k = 1 if side == "l" else -1; return dict(wrist=(k * .075, -.275, 1.055), pole=(k * .42, -.62, .72), palm=(-k * .35, .75, .5), fingers=(-k * .35, .25, .9), curl=[34, 40, 44, 48])
def point(side, to=(0, -1, .02)): k = 1 if side == "l" else -1; return dict(wrist=(k * .16, -.60, 1.02), pole=(k * .8, -.1, .5), palm=(-k * .8, 0, -.6), fingers=to, curl=[2, 62, 66, 68])
def lift(side): k = 1 if side == "l" else -1; return dict(wrist=(k * .30, -.38, 1.02), pole=(k * .75, -.05, .55), palm=(-k * .35, -.75, .45), fingers=(k * .12, -.25, .95), curl=[8, 12, 16, 22])
def fold(side): k = 1 if side == "l" else -1; return dict(wrist=(-k * .06, -.40 - (.045 if k > 0 else 0), TBL + (.075 if k > 0 else .03)), pole=(k * .9, .0, .5), palm=(0, 0, -1), fingers=(-k * 1, -.12, 0), curl=14)
C = {
 "don": dict(sex="male", old=.9, race="caucasian", muscle=.5, weight=.78, height=.55, seed=11, skin="old_caucasian_male", skinbright=.62, hair="short04", hairtint=(1.0, 1.0, 1.0), hairbright=2.6, hairsat=0, wear=suitw("don") + [dict(n="fedora", tex="fedora_texture_black.png", rough=.9, bright=.9)],
     brow="eyebrow006", sit=dict(lean=3, head=(0, -9, 0)), arms=dict(l=rest("l"), r=rest("r", .12, -.41))),
 "lady": dict(sex="female", old=.1, race="caucasian", muscle=.45, weight=.4, height=.5, seed=5, skin="young_caucasian_female", hair="bob02", hairtint=(.42, .20, .11), hairbright=.8, hairsat=1.3, wear=suitw("wine"), brow="eyebrow010", eye="green_eye.png",
     sit=dict(lean=6, head=(-6, -8, 5)), arms=dict(l=chin("l"), r=fold("r"))),
 "kofi": dict(sex="male", old=.15, race="african", muscle=.7, weight=.5, height=.7, seed=8, skin="young_african_male", hair="short04", wear=suitw("char"), brow="eyebrow001", sit=dict(lean=7, head=(-14, -8, 0)), arms=dict(l=fold("l"), r=fold("r"))),
 "mei": dict(sex="female", old=.15, race="asian", muscle=.45, weight=.38, height=.45, seed=21, skin="young_asian_female", hair="ponytail01", hairbright=.45, wear=suitw("cream"), brow="eyebrow009", sit=dict(lean=5, head=(14, -9, 0)), arms=dict(l=rest("l"), r=rest("r"))),
 "karim": dict(sex="male", old=.5, race="caucasian", muscle=.62, weight=.62, height=.6, seed=33, skin="middleage_caucasian_male", skinbright=.8, hair="short01", wear=suitw("navy"), brow="eyebrow006", sit=dict(lean=9, head=(0, -8, 0)), arms=dict(l=open_("l"), r=point("r"))),
 "sam": dict(sex="male", old=.2, race="caucasian", muscle=.5, weight=.42, height=.55, seed=41, skin="young_caucasian_male", hair="short02", wear=suitw("brown"), brow="eyebrow003", eye="blue_eye.png", sit=dict(lean=5, head=(-12, -7, -4)), arms=dict(l=rest("l"), r=chin("r"))),
 "amara": dict(sex="female", old=.2, race="african", muscle=.5, weight=.5, height=.5, seed=52, skin="young_african_female", hair="afro01", wear=suitw("teal"), brow="eyebrow011", sit=dict(lean=6, head=(14, -9, 0)), arms=dict(l=fold("l"), r=fold("r"))),
 "li": dict(sex="male", old=.55, race="asian", muscle=.5, weight=.55, height=.5, seed=63, skin="middleage_asian_male", hair="short01", wear=suitw("grey"), brow="eyebrow004", sit=dict(lean=4, head=(-16, -9, 0)), arms=dict(l=rest("l"), r=rest("r"))),
 "nora": dict(sex="female", old=.45, race="caucasian", muscle=.45, weight=.5, height=.5, seed=74, skin="middleage_caucasian_female", hair="long01", wear=suitw("plum"), brow="eyebrow012", eye="brownlight_eye.png", sit=dict(lean=6, head=(12, -8, -4)), arms=dict(l=open_("l"), r=lift("r"))),
 "omar": dict(sex="male", old=.75, race="african", muscle=.5, weight=.6, height=.55, seed=85, skin="old_african_male", hair="short04", hairbright=2.2, hairsat=0, wear=suitw("olive"), brow="eyebrow006", sit=dict(lean=5, head=(6, -8, 0)), arms=dict(l=rest("l"), r=fold("r"))),
}

def asleep(s, k):
    """night: everybody sleeps with the head on the arms"""
    t = dict(s); t["sit"] = dict(lean=30, head=(10 if k % 2 else -12, 44, 9 if k % 2 else -8)); t["arms"] = dict(l=fold("l"), r=fold("r")); return t
