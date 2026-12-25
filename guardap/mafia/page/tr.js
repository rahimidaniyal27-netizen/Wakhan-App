/* every word of the mafia page: key | Dari | Pashto | English.  {x} are filled in by t() */
const RAW = `
table|میز مافیا|د مافیا مېز|Mafia table
title|مافیا|مافیا|Mafia
back|برگشت|شاته|Back
chat|چت|چټ|Chat
close|بستن|بندول|Close
ok|فهمیدم|پوه شوم|Got it
send|فرستادن|لېږل|Send
recon|در حال وصل شدن…|بیا نښلېږي…|Reconnecting…
h_sub|4 تا 16 نفر · با صدا و چت|4 تر 16 کسان · په غږ او چټ|4 to 16 people · voice and chat
h_new|ساختن میز تازه|نوی مېز جوړول|Open a new table
h_newg|میز تازه برای این گروپ|د دې ګروپ لپاره نوی مېز|New table for this group
h_code|کد میز|د مېز کوډ|Table code
h_join|ورود|ننوتل|Join
h_guide|نقش‌ها و روند بازی|رولونه او د لوبې بهیر|Roles and how it works
h_open|میزهای این گروپ|د دې ګروپ مېزونه|Tables of this group
h_n|{n} نشسته · {w} تماشاچی|{n} ناست · {w} نندارچیان|{n} seated · {w} watching
h_live|در جریان|روانه ده|Running
h_watch|تماشا|ننداره|Watch
l_sub|{n} نفر نشسته · {f} جایگاه خالی|{n} کسان ناست · {f} ځایونه خالي|{n} seated · {f} places free
l_hint|یک جایگاه خالی را بزن\\nو همان‌جا بنشین|یو خالي ځای ټک کړه\\nاو هلته کېنه|Tap a free place\\nand sit down there
l_few|برای شروع\\n4 نفر باید بنشینند|د پیل لپاره\\n4 کسان باید کېني|4 people have to sit\\nbefore it can start
l_wait|منتظر شروع\\n{x}|د {x}\\nپیل ته انتظار|Waiting for {x}\\nto start
l_ready|{n} نفر آماده\\n{m} مافیا · {c} شهروند|{n} کسان چمتو\\n{m} مافیا · {c} ښاریان|{n} people ready\\n{m} mafia · {c} citizens
l_z| · 1 زودیاک| · 1 زودیاک| · 1 zodiac
l_full|همهٔ جایگاه‌ها پر است\\nمی‌توانی تماشا کنی|ټول ځایونه ډک دي\\nننداره کولی شې|All places are taken\\nyou can watch
l_code|کد|کوډ|Code
copied|کد کاپی شد|کوډ کاپي شو|Code copied
aud|تماشاچی|نندارچیان|watching
b_start|شروع بازی|لوبه پیل کړه|Start the game
b_stand|بلند شو|پاڅېږه|Stand up
b_invite|دعوت دوستان|ملګري رابولل|Invite friends
b_inv|دعوت|بلنه|Invite
b_roles|نقش‌ها|رولونه|Roles
b_role|نقش من|زما رول|My role
b_mic|میکروفون|مایک|Microphone
b_micx|مایک|مایک|Mic
b_micon|صدایت می‌رود|غږ دې ځي|You are on air
share|بیا به میز مافیای من. کد: {c}|زما د مافیا مېز ته راشه. کوډ: {c}|Come to my mafia table. Code: {c}
s_t|تنظیم میز|د مېز تنظیم|Table settings
s_size|تعداد جایگاه|د ځایونو شمېر|Places
s_talk|زمان هر نوبت، ثانیه|د هر وار وخت، ثانیې|Seconds per turn
s_intro|روز معارفه|د پېژندنې ورځ|Introduction day
s_auto|خودکار|اتومات|Automatic
s_on|روشن|چالان|On
s_off|خاموش|بند|Off
s_rev|نقش مافیا بعد از بیرون شدن معلوم شود|له وتلو وروسته دې مافیا څرګنده شي|Show whether someone who is out was mafia
s_deck|نقش‌ها با {n} نفر|رولونه په {n} کسانو|Roles with {n} people
deal|نقش تو|ستا رول|Your role
deal_s|فقط خودت ببین|یوازې ته یې وګوره|For your eyes only
deal_tip|برای دیدن نقش، کارت را بزن|د رول د لیدو لپاره کارت ټک کړه|Tap the card to see your role
deal_w|نقش‌ها پخش می‌شود|رولونه وېشل کېږي|The roles are being dealt
day|روز {d}|ورځ {d}|Day {d}
intro|معارفه|پېژندنه|Introductions
turn|نوبت {x}|د {x} وار|{x}'s turn
turn_me|نوبت تو|ستا وار|Your turn
chal|چالش {x}|د {x} چلنج|Challenge: {x}
chal_by|{x} چالش داد|{x} چلنج ورکړ|given by {x}
def|دفاع {x}|د {x} دفاع|Defence: {x}
last|آخرین حرف {x}|د {x} وروستۍ خبرې|Last words: {x}
talk_s|شمارهٔ {n} · {a} نفر زنده|{n} شمېره · {a} کسان ژوندي|No. {n} · {a} alive
away|{x} نیست؛ نوبت بعدی می‌آید|{x} نشته؛ بل وار راځي|{x} is away; the next one follows
tip_n|نوبت تو بعد از *{n} نفر* می‌رسد|ستا وار له *{n} کسانو* وروسته دی|Your turn comes after *{n} people*
tip_1|نفر بعدی *تو* هستی؛ آماده باش|بل کس *ته* یې؛ چمتو اوسه|*You* are next, get ready
tip_0|نوبت تو گذشت|ستا وار تېر شو|You have had your turn
tip_on|میکروفونت *روشن* است؛ حرف بزن|مایک دې *چالان* دی؛ خبرې وکړه|Your microphone is *on*, talk
tip_off|میکروفون را روشن کن یا بنویس|مایک چالان کړه یا ولیکه|Turn on your microphone, or write
tip_give|برای دادن چالش، روی یکی از *دست‌ها* بزن|د چلنج ورکولو لپاره یو *لاس* ټک کړه|To give a challenge, tap a raised *hand*
tip_given|چالش به *{x}* رسید|چلنج *{x}* ته ورسېد|The challenge goes to *{x}*
tip_gun|تو تفنگ داری؛ فقط در نوبت خودت شلیک می‌توانی|ټوپک لرې؛ یوازې په خپل وار کې ډز کولی شې|You have a gun; you can only shoot in your own turn
up|لایک|لایک|Like
dn|دیسلایک|ډیسلایک|Dislike
hd|چالش|چلنج|Challenge
done|تمام|پای|Done
write|بنویس|ولیکه|Write
shoot|شلیک|ډز|Shoot
aim|هدف را از دور میز انتخاب کن|د مېز له شاوخوا نښه وټاکه|Choose your target at the table
shoot_x|شلیک به {x}|پر {x} ډز|Shoot {x}
no|نه|نه|No
shot_t|شلیک!|ډز!|A shot!
shot_s|{a} به {b} شلیک کرد|{a} پر {b} ډز وکړ|{a} shot at {b}
shot_y|تیر *جنگی* بود؛ {b} بیرون شد|*ریښتینې* مرمۍ وه؛ {b} ووت|A *real* bullet: {b} is out
shot_n|تیر *مشقی* بود؛ {b} زنده است|*تشه* مرمۍ وه؛ {b} ژوندی دی|A *blank*: {b} is alive
bomb_t|بمب پیش {x}|بم د {x} مخې ته|A bomb in front of {x}
bomb_g|محافظ می‌تواند سپر شود|ساتونکی ډال کېدای شي|The bodyguard may step in
bomb_c|{x} کد 1 تا 4 را حدس می‌زند|{x} له 1 تر 4 کوډ اټکلوي|{x} is guessing the code, 1 to 4
bomb_me|کد بمب را حدس بزن|د بم کوډ اټکل کړه|Guess the code of the bomb
bomb_y|بمب خنثا شد|بم شنډ شو|The bomb is defused
bomb_n|بمب منفجر شد|بم وچاودېد|The bomb went off
bomb_k|کد درست {c} بود|سم کوډ {c} و|The code was {c}
shield|سپر می‌شوم|ډال کېږم|I step in
vote_t|رأی‌گیری · {x}|رایه ورکول · {x}|Vote · {x}
vote_me|رأی‌گیری · تو|رایه ورکول · ته|Vote · you
vote_s|هر که به او شک دارد، رأی بدهد|څوک چې پرې شک لري، رایه دې ورکړي|Raise your hand if you suspect them
of|از {n} رأی|له {n} رایو|of {n} votes
vote_n|با *{n} رأی* به دفاع می‌رود|په *{n} رایو* دفاع ته ځي|*{n} votes* lead to the defence
vote_b|به {x} رأی می‌دهم|{x} ته رایه ورکوم|I vote for {x}
vote_x|رأی را پس می‌گیرم|رایه بېرته اخلم|Take my vote back
vote_y|حالا دربارهٔ *تو* رأی می‌دهند|اوس *ستا* په اړه رایه ورکوي|They are voting about *you*
fin_t|رأی نهایی · {x}|وروستۍ رایه · {x}|Final vote · {x}
fin_n|با *{n} رأی* از بازی بیرون می‌شود|په *{n} رایو* له لوبې وځي|*{n} votes* and they are out
nap_t|خواب نیم‌روزی|د غرمې خوب|Midday nap
nap_s|پنهانی یکی را انتخاب کن|په پټه یو کس وټاکه|Secretly pick one of them
nap_w|دیگران پنهانی انتخاب می‌کنند|نور په پټه ټاکي|The others are picking secretly
nap_y|انتخاب تو: {x}|ستا ټاکنه: {x}|Your pick: {x}
out_t|نتیجهٔ رأی|د رایې پایله|Result of the vote
out_x|{x} بیرون شد|{x} ووت|{x} is out
out_0|کسی بیرون نشد|هېڅوک ونه وت|Nobody is out
was_m|مافیا بود|مافیا و|was mafia
was_c|مافیا نبود|مافیا نه و|was not mafia
was_z|زودیاک بود|زودیاک و|was the zodiac
night|شب {d}|شپه {d}|Night {d}
night_0|شب معارفه|د پېژندنې شپه|The first night
sleep|شهر خوابیده است|ښار ویده دی|The town is asleep
sleep_t|تا صبح صبر کن|تر سهاره صبر وکړه|Wait for the morning
team_a|مافیا بیدار است|مافیا ویښه ده|The mafia is awake
team_0|تیم خودت را بشناس و چت کنید|خپله ډله وپېژنه او چټ وکړئ|Get to know your team and talk
only|فقط *تو* این را می‌بینی|یوازې *ته* یې وینې|Only *you* can see this
only_t|فقط تو و *{x}* این را می‌بینید|یوازې ته او *{x}* یې وینئ|Only you and *{x}* can see this
and| و | او | and
pick|یک نفر را از دور میز انتخاب کن|د مېز له شاوخوا یو کس وټاکه|Choose somebody at the table
pick2|تا 2 نفر را انتخاب کن|تر 2 کسانو وټاکه|Choose up to 2 people
change|تا صبح قابل تغییر|تر سهاره بدلېدای شي|Can be changed until morning
k_shot|امشب کی را بزنیم؟|نن شپه څوک ووهو؟|Who do we shoot tonight?
k_block|کی امشب کاری نتواند؟|نن شپه دې څوک کار ونه شي کړای؟|Who can do nothing tonight?
k_bomb|بمب پیش کی باشد؟|بم دې د چا مخې ته وي؟|Who gets the bomb?
k_zod|امشب کی را می‌زنی؟|نن شپه څوک وهې؟|Who do you shoot tonight?
k_save|کی را نجات می‌دهی؟|څوک ژغورې؟|Who do you save?
k_check|از کی استعلام می‌گیری؟|څوک مافیا دی؟ یو کس وګوره|Who is mafia? Check somebody
k_pro|به کی شلیک می‌کنی؟|پر چا ډز کوې؟|Who do you shoot?
r1_pro|اگر شهروند باشد، *خودت* می‌میری|که ښاري وي، *ته* مرې|If it is a citizen, *you* die
k_guns|به کی تفنگ می‌دهی؟|ټوپک چا ته ورکوې؟|Who gets a gun?
k_ocean|کی را بیدار می‌کنی؟|څوک راویښوې؟|Who do you wake?
r1_ocean|اگر شهروند نباشد، *خودت* می‌میری|که ښاري نه وي، *ته* مرې|If it is not a citizen, *you* die
r1_zod|اگر محافظ باشد، *خودت* می‌میری|که ساتونکی وي، *ته* مرې|If it is the bodyguard, *you* die
y_shot|شلیک به {x}|پر {x} ډز|Shoot {x}
y_block|{x} بسته می‌شود|{x} تړل کېږي|{x} is blocked
y_bomb|بمب پیش {x} · کد {c}|بم د {x} مخې ته · کوډ {c}|Bomb for {x} · code {c}
y_bomb0|حالا کد بمب را انتخاب کن|اوس د بم کوډ وټاکه|Now choose the code of the bomb
y_zod|شلیک به {x}|پر {x} ډز|Shoot {x}
y_save|نجات {x}|د {x} ژغورل|Save {x}
y_check|استعلام {x}|د {x} کتنه|Check {x}
y_pro|شلیک به {x}|پر {x} ډز|Shoot {x}
y_guns|تفنگ برای {x}|ټوپک د {x} لپاره|Gun for {x}
y_ocean|بیدار کردن {x}|د {x} راویښول|Wake {x}
n_shot|شلیک|ډز|Shot
n_block|بستن|تړل|Block
n_bomb|بمب|بم|Bomb
gun_tip|یک بار بزن: *مشقی* · دو بار: *جنگی* ({n} مانده)|یو ځل: *تشه* · دوه ځله: *ریښتینې* ({n} پاتې)|Tap once: *blank* · twice: *real* ({n} left)
g_b|مشقی|تشه|Blank
g_r|جنگی|ریښتینې|Real
c_y|مافیا|مافیا|Mafia
c_n|پاک|پاک|Clean
c_0|بی‌جواب|بې ځوابه|No answer
morn|صبح روز {d}|د {d} ورځې سهار|Morning of day {d}
morn_a|بازی شروع شد|لوبه پیل شوه|The game begins
morn_0|دیشب کسی کشته نشد|تېره شپه هېڅوک ونه وژل شو|Nobody died last night
morn_1|دیشب {x} کشته شد|تېره شپه {x} ووژل شو|{x} died last night
morn_n|دیشب {n} نفر کشته شدند|تېره شپه {n} کسان ووژل شول|{n} people died last night
ch_t|سه نفر آخر|وروستي درې کسان|The last three
ch_s|با کسی که باور داری، دست بده|له هغه سره لاس ورکړه چې باور پرې لرې|Shake hands with the one you trust
ch_y|دستت به طرف *{x}* است|لاس دې د *{x}* پر لور دی|Your hand is out to *{x}*
ch_w|سه نفر آخر آزاد حرف می‌زنند|وروستي درې کسان ازاد خبرې کوي|The last three talk freely
win_m|مافیا برد|مافیا وګټله|The mafia wins
win_c|شهروندها بردند|ښاریانو وګټله|The citizens win
win_z|زودیاک برد|زودیاک وګټله|The zodiac wins
win_draw|مساوی شد|مساوي شوه|A draw
you_w|تو بردی|تا وګټله|You won
you_l|این بار باختی|دا ځل دې وبایلله|You lost this time
over_s|نقش همه حالا معلوم است|د ټولو رولونه اوس څرګند دي|All roles are open now
story|داستان بازی|د لوبې کیسه|What happened
story_b|داستان|کیسه|Story
again|یک دست دیگر|یو ځل بیا|Play again
again_w|میزبان می‌تواند دست تازه را شروع کند|کوربه نوې لوبه پیلولی شي|The host can start a new game
leave|بیرون شدن|وتل|Leave
dead|بیرون شدی؛ حالا بازی را *تماشا* کن|ووتلې؛ اوس لوبه *وګوره*|You are out; now *watch* the game
watch|*تماشاچی* هستی؛ نقش‌ها پنهان است|*نندارچی* یې؛ رولونه پټ دي|You are *watching*; the roles are secret
deaf|جای شنیدن پر است؛ بدون صدا تماشا کن|د اورېدو ځای ډک دی؛ بې غږه وګوره|Too many listeners; you watch without sound
b_wchat|چت تماشاچی‌ها|د نندارچیانو چټ|Audience chat
b_tchat|چت مافیا|د مافیا چټ|Mafia chat
ch_all|همه|ټول|Everybody
ch_mafia|مافیا|مافیا|Mafia
ch_ocean|هم‌پیمان‌ها|ملګري|Allies
ch_dead|تماشاچی‌ها|نندارچیان|Audience
w_all|پیام برای همه…|ټولو ته پیغام…|Message to everybody…
w_mafia|فقط مافیا می‌بیند…|یوازې مافیا یې ویني…|Only the mafia sees it…
w_ocean|فقط هم‌پیمان‌ها می‌بینند…|یوازې ملګري یې ویني…|Only your allies see it…
w_dead|بازیکن‌های زنده نمی‌بینند…|ژوندي لوبغاړي یې نه ویني…|Living players do not see it…
c_wait|حالا فقط کسی که نوبتش است می‌نویسد|اوس یوازې هغه لیکي چې وار یې دی|Only the one whose turn it is can write now
c_none|هنوز پیامی نیست|لا پیغام نشته|No messages yet
snd|صداهای بازی|د لوبې غږونه|Game sounds
snd_1|صداهای بازی روشن شد|د لوبې غږونه چالان شول|Game sounds are on
snd_0|صداهای بازی خاموش شد|د لوبې غږونه بند شول|Game sounds are off
ev|رویدادها|پېښې|Events
mute|بی‌صدا کردن|بې غږه کول|Mute
unmute|باز کردن صدا|غږ خلاصول|Unmute
kick|بیرون کردن از میز|له مېزه وېستل|Remove from the table
host|میزبان شود|کوربه دې شي|Make host
ishost|میزبان|کوربه|Host
note|یادداشت من · فقط خودم می‌بینم|زما یادښت · یوازې زه یې وینم|My note · only I see it
nt_r|مشکوک|شکمن|Suspicious
nt_g|پاک|پاک|Clean
alive|زنده|ژوندی|Alive
isout|بیرون شده|وتلی|Out
off|نیست|نشته|Away
lv_t|از بازی بیرون می‌شوی؟|له لوبې وځې؟|Leave the game?
lv_s|تو هنوز زنده هستی. اگر بیرون شوی، از این دست حذف می‌شوی.|ته لا ژوندی یې. که ووځې، له دې لوبې لرې کېږې.|You are still alive. If you leave, you are out of this game.
lv_n|می‌مانم|پاتې کېږم|I stay
lv_y|بیرون می‌شوم|وځم|Leave
e_no_room|این میز دیگر نیست|دا مېز نور نشته|This table is gone
e_not_in_room|از میز بیرون شدی|له مېزه ووتلې|You are no longer at the table
e_kicked|میزبان تو را بیرون کرد؛ کمی بعد دوباره بیا|کوربه ته وایستلې؛ لږ وروسته بیا راشه|The host removed you; try again a little later
e_full|جا پر است|ځای ډک دی|This table is full
e_not_member|این میز فقط برای اعضای همان گروپ است|دا مېز یوازې د هماغه ګروپ د غړو لپاره دی|This table is only for members of that group
e_in_room|تو در یک بازی دیگر زنده هستی|ته په بله لوبه کې ژوندی یې|You are alive in another game
e_busy|همه میزها پر است؛ کمی بعد دوباره بیا|ټول مېزونه ډک دي؛ لږ وروسته بیا راشه|All tables are busy; come back in a little while
e_seat|این جایگاه گرفته شد؛ یکی دیگر را بزن|دا ځای ونیول شو؛ بل یې ټک کړه|This place was just taken; tap another one
e_late|دیر شد|ناوخته شو|Too late
e_rate|کمی آهسته‌تر|لږ ورو|A little slower, please
e_net|وصل نشد؛ دوباره بزن|ونه نښلېد؛ بیا یې ټک کړه|No connection; please tap again
e_code|کد 6 حرف دارد|کوډ 6 توري لري|The code has 6 characters
e_mic|اجازهٔ میکروفون نیست؛ می‌توانی بنویسی|د مایک اجازه نشته؛ لیکلی شې|No access to the microphone; you can write
e_mics|8 میکروفون روشن است؛ کمی صبر کن|8 مایکونه چالان دي؛ لږ صبر وکړه|8 microphones are on; wait a moment
e_micl|میکروفون قطع شد؛ دوباره بزن|مایک پرې شو؛ بیا یې ټک کړه|The microphone stopped; tap it again
hear|برای شنیدن صدا، صفحه را بزن|د غږ اورېدو لپاره پر سکرین ټک وکړه|Tap the screen to hear the voices
side_m|تیم مافیا|د مافیا ډله|Mafia team
side_c|شهروند|ښاري|Citizen
side_z|تنها و مستقل|یوازې او خپلواک|Alone against all
r_team|هم‌تیمی‌ها|ملګري|Your team
r_ally|هم‌پیمان‌ها|ملګري|Allies
r_checks|استعلام‌ها|کتنې|Your checks
r_gun|تو یک تفنگ داری؛ جنگی یا مشقی، کسی نمی‌داند|یو ټوپک لرې؛ ریښتینی که تش، څوک نه پوهېږي|You hold a gun; real or blank, nobody knows
r_stock|تیر جنگی مانده: {n}|پاتې ریښتینې مرمۍ: {n}|Real bullets left: {n}
r_wakes|بیدار کردن مانده: {n}|پاتې راویښول: {n}|Wake-ups left: {n}
r_self|نجات خودت: {n} بار مانده|د ځان ژغورل: {n} ځل پاتې|Saving yourself: {n} left
r_bomb|بمب مانده: {n}|پاتې بم: {n}|Bombs left: {n}
r_code|کد بمب تو: {c}|ستا د بم کوډ: {c}|Code of your bomb: {c}
r_close|برای بستن، بزن|د بندولو لپاره ټک کړه|Tap to close
how|روند بازی|د لوبې بهیر|How it works
how1|هر کس مخفیانه یک نقش می‌گیرد: مافیا، شهروند یا زودیاک.|هر کس په پټه یو رول اخلي: مافیا، ښاري یا زودیاک.|Everybody secretly gets a role: mafia, citizen or zodiac.
how2|روز نوبتی حرف می‌زنید. دیگران لایک، دیسلایک یا چالش می‌دهند.|د ورځې په وار خبرې کوئ. نور لایک، ډیسلایک یا چلنج ورکوي.|By day you talk in turns. The others like, dislike or ask for a challenge.
how3|هر که نصف رأی‌ها را بگیرد، دفاع می‌کند و شاید بیرون شود.|څوک چې نیمې رایې واخلي، دفاع کوي او ښايي ووځي.|Whoever gets half of the votes defends themselves and may be sent out.
how4|شب مافیا شلیک می‌کند و نقش‌ها پنهانی کارشان را انجام می‌دهند.|د شپې مافیا ډز کوي او رولونه په پټه خپل کار کوي.|By night the mafia shoots and the roles secretly do their work.
how5|شهروندها می‌برند وقتی مافیا و زودیاک بیرون شوند؛ مافیا وقتی با دیگران برابر شود؛ زودیاک وقتی با یک نفر تنها بماند.|ښاریان هغه وخت ګټي چې مافیا او زودیاک ووځي؛ مافیا چې له نورو سره برابره شي؛ زودیاک چې له یوه کس سره یوازې پاتې شي.|The citizens win when mafia and zodiac are out; the mafia when it is as many as the others; the zodiac when only one other person is left.
R_capone|آل کاپن|ال کاپون|Al Capone
D_capone|رئیس مافیا. هر شب هدف شلیک را انتخاب می‌کند. کارآگاه او را مافیا نمی‌بیند.|د مافیا مشر. هره شپه د ډز نښه ټاکي. پلټونکی یې مافیا نه ویني.|Head of the mafia. Chooses the target every night. The detective does not see him as mafia.
R_magician|شعبده‌باز|جادوګر|Magician
D_magician|هر شب یک نفر را می‌بندد تا کارش نتیجه ندهد. یک نفر را دو شب پشت‌سرهم نمی‌تواند.|هره شپه یو کس تړي چې کار یې پایله ونه لري. یو کس دوه شپې پرله‌پسې نه شي تړلی.|Blocks one person every night, so their work fails. Not the same person two nights in a row.
R_bomber|بمب‌گذار|بم اېښودونکی|Bomber
D_bomber|یک بار در بازی، به جای شلیک، پیش یک نفر بمب می‌گذارد و کد 1 تا 4 را تعیین می‌کند.|په لوبه کې یو ځل د ډز پر ځای د یوه کس مخې ته بم ږدي او له 1 تر 4 کوډ ټاکي.|Once per game, instead of the shot, puts a bomb in front of somebody and sets a code from 1 to 4.
R_mafia|مافیای ساده|ساده مافیا|Mafioso
D_mafia|با تیمش نقشه می‌کشد. اگر بالاتری‌ها بیرون شوند، شلیک شب با اوست.|له خپلې ډلې سره پلان جوړوي. که پورتني ووځي، د شپې ډز د ده دی.|Plans with the team. When the others above are out, the shot of the night is theirs.
R_zodiac|زودیاک|زودیاک|Zodiac
D_zodiac|تنها بازی می‌کند. شب‌های جفت یک نفر را می‌زند و شب کشته نمی‌شود. اگر محافظ را بزند، خودش می‌میرد.|یوازې لوبه کوي. په جفتو شپو کې یو کس وهي او د شپې نه وژل کېږي. که ساتونکی ووهي، خپله مري.|Plays alone. Shoots somebody on even nights and cannot be killed at night. Shooting the bodyguard kills the zodiac.
R_doctor|داکتر|ډاکټر|Doctor
D_doctor|هر شب یک نفر را از شلیک نجات می‌دهد؛ با 10 نفر یا بیشتر، در سه شب اول دو نفر. خودش را فقط یک بار.|هره شپه یو کس له ډز ژغوري؛ په 10 یا ډېرو کسانو کې لومړۍ درې شپې دوه کسان. خپل ځان یوازې یو ځل.|Saves one person from the shots every night; with 10 or more people two in the first three nights. Themselves only once.
R_detective|کارآگاه|پلټونکی|Detective
D_detective|هر شب از یک نفر استعلام می‌گیرد: مافیا هست یا نه. آل کاپن و زودیاک را «پاک» می‌بیند.|هره شپه یو کس ګوري: مافیا دی که نه. ال کاپون او زودیاک «پاک» ویني.|Checks one person every night: mafia or not. Al Capone and the zodiac look clean.
R_pro|حرفه‌ای|مسلکي|Sharpshooter
D_pro|هر شب می‌تواند شلیک کند. مافیا را بزند، مافیا می‌میرد؛ شهروند را بزند، خودش می‌میرد.|هره شپه ډز کولی شي. که مافیا ووهي، مافیا مري؛ که ښاري ووهي، خپله مري.|May shoot every night. Hits mafia: the mafia dies. Hits a citizen: the sharpshooter dies.
R_gunner|تفنگدار|ټوپکوال|Gunsmith
D_gunner|هر شب به یک یا دو نفر تفنگ می‌دهد، جنگی یا مشقی. در کل بازی فقط 2 تیر جنگی دارد.|هره شپه یوه یا دوو کسانو ته ټوپک ورکوي، ریښتینی یا تش. په ټوله لوبه کې یوازې 2 ریښتینې مرمۍ لري.|Hands a gun to one or two people every night, real or blank. Only 2 real bullets in the whole game.
R_guard|محافظ|ساتونکی|Bodyguard
D_guard|اگر زودیاک او را بزند، زودیاک می‌میرد. روز می‌تواند جلو بمب سپر شود.|که زودیاک یې ووهي، زودیاک مري. د ورځې د بم پر وړاندې ډال کېدای شي.|If the zodiac shoots the bodyguard, the zodiac dies. By day the bodyguard can step in front of a bomb.
R_ocean|اوشن|اوشن|Ocean
D_ocean|دو بار در بازی یک نفر را بیدار می‌کند. شهروند باشد، هم‌پیمان می‌شوند؛ نباشد، خودش می‌میرد.|په لوبه کې دوه ځله یو کس راویښوي. که ښاري وي، ملګري کېږي؛ که نه وي، خپله مري.|Twice per game wakes somebody. A citizen becomes an ally; if it is not a citizen, Ocean dies.
R_citizen|شهروند|ښاري|Citizen
D_citizen|کار شب ندارد. با حرف و رأی، مافیا را پیدا می‌کند.|د شپې کار نه لري. په خبرو او رایو مافیا مومي.|Has nothing to do at night. Finds the mafia by talking and voting.
v_start|بازی با {n} نفر شروع شد|لوبه په {n} کسانو پیل شوه|The game started with {n} people
v_died0|شب کسی کشته نشد|د شپې هېڅوک ونه وژل شو|Nobody died in the night
v_died|شب کشته شد: {x}|د شپې ووژل شو: {x}|Died in the night: {x}
v_bomb|بمب پیش {x} بود|بم د {x} مخې ته و|There was a bomb in front of {x}
v_fire1|{a} به {b} شلیک کرد: جنگی|{a} پر {b} ډز وکړ: ریښتینې|{a} shot {b}: real
v_fire0|{a} به {b} شلیک کرد: مشقی|{a} پر {b} ډز وکړ: تشه|{a} shot {b}: blank
v_shield|{x} سپر شد|{x} ډال شو|{x} stepped in
v_boom1|{x} بمب را خنثا کرد|{x} بم شنډ کړ|{x} defused the bomb
v_boom0|بمب {x} را از بازی بیرون کرد|بم {x} له لوبې وایست|The bomb took {x} out
v_vote|رأی‌ها: {x}|رایې: {x}|Votes: {x}
v_vote0|کسی رأی نگرفت|هېچا رایه وانه خیسته|Nobody got votes
v_out|{x} با رأی بیرون شد|{x} په رایو ووت|{x} was voted out
v_out0|با رأی کسی بیرون نشد|په رایو هېڅوک ونه وت|Nobody was voted out
v_left|{x} میز را ترک کرد|{x} مېز پرېښود|{x} left the table
v_chaos|سه نفر آخر ماندند|وروستي درې کسان پاتې شول|The last three were left
v_shake|{a} و {b} دست دادند|{a} او {b} لاسونه ورکړل|{a} and {b} shook hands
y1_block|{a}، {b} را بست|{a}، {b} وتاړه|{a} blocked {b}
y1_bomb|{a} پیش {b} بمب گذاشت، کد {c}|{a} د {b} مخې ته بم کېښود، کوډ {c}|{a} put a bomb in front of {b}, code {c}
y1_shot|{a} به {b} شلیک کرد|{a} پر {b} ډز وکړ|{a} shot at {b}
y1_zod|زودیاک {a} به {b} شلیک کرد|زودیاک {a} پر {b} ډز وکړ|The zodiac {a} shot at {b}
y1_pro|حرفه‌ای {a} به {b} شلیک کرد|مسلکي {a} پر {b} ډز وکړ|The sharpshooter {a} shot at {b}
y1_save|{a} مواظب {b} بود|{a} د {b} پام کاوه|{a} looked after {b}
y1_check|{a} از {b} استعلام گرفت|{a}، {b} وکوت|{a} checked {b}
y1_guns|{a} تفنگ داد به {b}|{a} ټوپک ورکړ {b} ته|{a} gave a gun to {b}
y1_ocean|{a}، {b} را بیدار کرد|{a}، {b} راویښ کړ|{a} woke {b}
x_hit|کشته شد|ووژل شو|killed
x_saved|نجات پیدا کرد|وژغورل شو|saved
x_immune|زودیاک شب نمی‌میرد|زودیاک د شپې نه مري|the zodiac cannot die at night
x_dropped|بمب جای شلیک را گرفت|بم د ډز ځای ونیو|the bomb took its place
x_guard|محافظ بود؛ زودیاک مرد|ساتونکی و؛ زودیاک مړ شو|it was the bodyguard; the zodiac died
x_self|شهروند بود؛ خودش مرد|ښاري و؛ خپله مړ شو|it was a citizen; the shooter died
x_blocked|بسته بود|تړلی و|blocked
x_mafia|مافیا|مافیا|mafia
x_clean|پاک|پاک|clean
x_ally|هم‌پیمان شدند|ملګري شول|now allies
x_dead|شهروند نبود؛ خودش مرد|ښاري نه و؛ خپله مړ شو|not a citizen; died
`;
const I = {fa: 1, ps: 2, en: 3}, M = {};
for (const l of RAW.trim().split("\n")) { const a = l.split("|"); M[a[0]] = a; }
let L = "fa";
export const setLang = l => { L = I[l] ? l : "fa"; return L; };
export const lang = () => L;
export const has = k => !!M[k];
export function t(k, v) { const a = M[k]; let s = a ? a[I[L]] || a[1] : k; if (v) for (const x in v) s = s.split("{" + x + "}").join(v[x]); return s.replace(/\\n/g, "\n"); }
