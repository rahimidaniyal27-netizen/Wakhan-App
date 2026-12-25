# Games in 3D (design sample, not installed)

Order: `tex.py` (cloth colours) → `mafia.py day|night W H SAMPLES OUT`, `boards.py chess|ludo|court W H SAMPLES OUT`, `logo.py PX SAMPLES NAME...` → `patch_games.py` → `patch_games2.py` → `shoot.py`.
Runs with Blender as a Python module (`pip install bpy`, 5.3.1) on the CPU; a 780x1688 picture takes 1-3 minutes on 2 cores. `bilder/` holds the finished pictures and the positions of heads, cards and squares.

Sources that are not in this repository:
- People: base body, shapes and skeleton from github.com/makehumancommunity/mpfb2 (assets CC0); suits, hair, eyes, skins from npm `makehuman-data` 0.0.2, only pieces made by the MakeHuman team. Only rendered pictures are used.
- Chess set: github.com/KhronosGroup/glTF-Sample-Assets, Models/ABeautifulGame, CC-BY 4.0. The makers must be named in the app: Moeen Sayed, Mujtaba Sayed (SideFX / ASWF).
- Everything else (tables, chairs, room, ludo, dice, cards, hat, buzzer, letters) is modelled in these files.
