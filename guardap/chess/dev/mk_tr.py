R=open(F+'tr.js',encoding='utf-8').read(); i=R.index('`\n')+2; j=R.index('`;'); D={}
for l in R[i:j].strip().split('\n'): D[l.split('|')[0]]=l
for k in 's_goal s_secs us them gold blue rang sub pk_me pk me_any me_suit me_free turn took_me took must r_us r_them r_t r_1 r_2 next w_us w_them w_t w_draw take auto auto_b g1 g2 g3 g4 g5 g6'.split(): D.pop(k)
for l in '''title|شطرنج|شطرنج|Chess
h_sub|2 نفر، یا تنها با ربات|2 کسان، یا یوازې له روبوټ سره|2 players, or alone against the robot
l_t|میز شطرنج|د شطرنج مېز|Chess table
l_sub|{n} نشسته · هر نفر {m} دقیقه|{n} ناست · هر کس {m} دقیقې|{n} seated · {m} min each
l_hint|بالا یا پایین را بزن و بنشین|پورته یا ښکته ټک کړه او کېنه|Tap the upper or lower place to sit
l_go|هر دو نشسته‌اید؛ شروع کن|دواړه ناست یاست؛ پیل یې کړه|Both of you are here: start
l_bot|منتظر نفر دوم، یا با ربات شروع کن|د دویم کس په تمه، یا له روبوټ سره پیل کړه|Wait for a friend, or start with the robot
l_wait|منتظر شروع {x}|د {x} پیل ته انتظار|Waiting for {x} to start
l_full|هر دو جای پر است؛ تماشا کن|دواړه ځایونه ډک دي؛ ننداره کوه|Both places are taken; you can watch
b_bot|شروع با ربات|له روبوټ سره پیل|Start with the robot
share|بیا با من شطرنج بازی کن. کد: {c}|راشه له ما سره شطرنج وکړه. کوډ: {c}|Come and play chess with me. Code: {c}
s_mins|زمان هر نفر، دقیقه|د هر کس وخت، دقیقې|Minutes for each player
s_lvl|قدرت ربات|د روبوټ زور|Strength of the robot
lv1|آسان|اسانه|Easy
lv2|متوسط|منځنی|Medium
lv3|سخت|سخت|Hard
white|سفید|سپین|White
black|سیاه|تور|Black
mine|نوبت توست|ستا وار دی|Your turn
turn|نوبت {x}|د {x} وار|{x}'s turn
mv|حرکت {n}|حرکت {n}|Move {n}
check|کیش!|کېش!|Check!
lost|وصل نیست · {s}|نښتی نه دی · {s}|Not connected · {s}
resign|تسلیم|تسلیمېدل|Resign
draw|پیشنهاد مساوی|د مساوي وړاندیز|Offer a draw
d_wait|منتظر جواب…|ځواب ته انتظار…|Waiting…
d_ask|{x} پیشنهاد مساوی داد|{x} د مساوي وړاندیز وکړ|{x} offers a draw
d_yes|قبول، مساوی|منم، مساوي|Accept the draw
d_no|نه، ادامه|نه، دوام|No, play on
d_sent|پیشنهادت فرستاده شد|وړاندیز دې ولېږل شو|Your offer is on its way
d_not|چند حرکت بعد می‌توانی دوباره پیشنهاد بدهی|څو حرکتونه وروسته بیا وړاندیز کولی شې|You can offer again in a few moves
d_bot|ربات مساوی را قبول نکرد|روبوټ مساوي ونه منله|The robot does not accept the draw
rs_t|تسلیم می‌شوی؟|تسلیمېږې؟|Resign?
rs_s|بازی تمام می‌شود و حریف می‌برد.|لوبه پای ته رسېږي او سیال ګټي.|The game ends and the other side wins.
rs_n|ادامه می‌دهم|دوام ورکوم|I play on
lv_s|بازی تمام می‌شود و حریف می‌برد.|لوبه پای ته رسېږي او سیال ګټي.|The game ends and the other side wins.
lv_r|بازی با ربات تمام می‌شود.|له روبوټ سره لوبه پای ته رسېږي.|The game against the robot ends.
w_me|بردی!|ودې ګټله!|You won!
w_lo|این بار باختی|دا ځل دې وبایلله|You lost this time
w_x|{x} برد|{x} وګټله|{x} won
w_d|مساوی|مساوي|Draw
y_mate|کیش و مات|کېش او مات|Checkmate
y_time_w|وقت حریف تمام شد|د سیال وخت پای ته ورسېد|The other side ran out of time
y_time_l|وقتت تمام شد|وخت دې پای ته ورسېد|You ran out of time
y_time_x|وقت {x} تمام شد|د {x} وخت پای ته ورسېد|{x} ran out of time
y_resign_w|حریف تسلیم شد|سیال تسلیم شو|The other side resigned
y_resign_l|تسلیم شدی|تسلیم شوې|You resigned
y_resign_x|{x} تسلیم شد|{x} تسلیم شو|{x} resigned
y_left_w|حریف از بازی بیرون شد|سیال له لوبې ووت|The other side left
y_left_l|از بازی بیرون شدی|له لوبې ووتلې|You left the game
y_left_x|{x} از بازی بیرون شد|{x} له لوبې ووت|{x} left the game
y_away_w|حریف 90 ثانیه وصل نبود|سیال 90 ثانیې نښتی نه و|The other side was away for 90 seconds
y_away_l|90 ثانیه وصل نبودی|90 ثانیې نښتی نه وې|You were away for 90 seconds
y_away_x|{x} 90 ثانیه وصل نبود|{x} 90 ثانیې نښتی نه و|{x} was away for 90 seconds
y_stale|کیش نیست، ولی حرکتی هم نمانده|کېش نه دی، خو حرکت هم نشته|Stalemate: no legal move
y_bare|مهرهٔ کافی برای مات نمانده|د مات لپاره بسې دانې نشته|Too few pieces for a mate
y_three|یک وضعیت 3 بار تکرار شد|یو حالت 3 ځله تکرار شو|The same position 3 times
y_fifty|50 حرکت بدون گرفتن مهره|50 حرکتونه بې له نیولو|50 moves without a capture
y_agreed|هر دو قبول کردید|دواړو ومنله|Agreed by both
y_cut|بازی قطع شد|لوبه پرې شوه|The game was cut off
y_time0|وقت تمام شد، ولی حریف مهره‌ای برای مات ندارد|وخت پای ته ورسېد، خو سیال د مات دانې نه لري|Out of time, but there is nothing left to mate with
close|دیدن تخته|تخته وګوره|See the board
watch|تماشا|ننداره|Watching
g1|مهره‌ات را بزن؛ نقطه‌های سبز نشان می‌دهد کجا می‌تواند برود. می‌توانی مهره را با انگشت هم بکشی.|خپله دانه ټک کړه؛ شنې نښې ښيي چې چېرته تلای شي. دانه په ګوته هم کشولی شې.|Tap a piece: the green marks show where it can go. You can also drag it.
g2|هدف: شاه حریف را طوری در کیش بگذاری که راه فرار نداشته باشد. این «مات» است.|موخه: د سیال شاه داسې په کېش کې راولې چې د تېښتې لار ونه لري. دا «مات» دی.|Goal: attack the king so that it cannot escape. That is checkmate.
g3|قلعه: شاه را 2 خانه به طرف رخ ببر؛ رخ خودش می‌آید. شاه و رخ نباید پیش از آن حرکت کرده باشند.|قلعه: شاه 2 خانې د رخ لوري ته بوځه؛ رخ پخپله راځي. شاه او رخ باید مخکې حرکت نه وي کړی.|Castling: move the king 2 squares towards the rook. Neither may have moved before.
g4|پیاده‌ای که به آخر تخته برسد وزیر، رخ، فیل یا اسپ می‌شود. گرفتن «در راه» هم هست.|پیاده چې د تختې پای ته ورسېږي وزیر، رخ، فیل یا اس کېږي. «په لاره کې» نیول هم شته.|A pawn on the last row becomes a queen, rook, bishop or knight. En passant is allowed too.
g5|هر کس وقت خودش را دارد. وقتی تمام شود، باخته است.|هر څوک خپل وخت لري. چې پای ته ورسېږي، بایللې یې ده.|Each player has a clock. Whoever runs out of time loses.
g6|مساوی: وقتی هر دو قبول کنید، حرکتی نمانده باشد، یک وضعیت 3 بار تکرار شود یا 50 حرکت بدون گرفتن مهره بگذرد.|مساوي: چې دواړه ومنئ، حرکت پاتې نه وي، یو حالت 3 ځله تکرار شي یا 50 حرکتونه بې له نیولو تېر شي.|Draw: by agreement, stalemate, the same position 3 times, or 50 moves without a capture.
g7|اگر 90 ثانیه وصل نباشی، بازی را می‌بازی. در بازی بعدی رنگ‌ها عوض می‌شود.|که 90 ثانیې نښتی نه وې، لوبه بایلې. په بله لوبه کې رنګونه بدلېږي.|Away for 90 seconds means the game is lost. In the next game the colours change.'''.split('\n'):
    a=l.split('|'); assert len(a)==4,l; D[a[0]]=l
s=R[:i]+'\n'.join(D.values())+'\n'+R[j:]; s=s.replace(', {{s}} is a suit',''); open(W+'tr.js','w',encoding='utf-8').write(s)
