/* every word of the page: key | Dari | Pashto | English.  {x} are filled in by t(), {{s}} is a suit */
const RAW = `
title|فیسکوت|فیسکوټ|Fiskot
back|برگشت|شاته|Back
chat|چت|چټ|Chat
send|فرستادن|لېږل|Send
recon|در حال وصل شدن…|بیا نښلېږي…|Reconnecting…
h_sub|4 نفر، 2 تیم · جای خالی را ربات پر می‌کند|4 کسان، 2 ډلې · خالي ځای روبوټ ډکوي|4 people, 2 teams · robots fill empty places
h_new|ساختن میز تازه|نوی مېز جوړول|Open a new table
h_newg|میز تازه برای این گروپ|د دې ګروپ لپاره نوی مېز|New table for this group
h_code|کد میز|د مېز کوډ|Table code
h_join|ورود|ننوتل|Join
h_open|میزهای این گروپ|د دې ګروپ مېزونه|Tables of this group
h_n|{n} نشسته · {w} تماشاچی|{n} ناست · {w} نندارچیان|{n} seated · {w} watching
h_watch|تماشا|ننداره|Watch
l_t|میز فیسکوت|د فیسکوټ مېز|Fiskot table
l_sub|{n} نفر نشسته · تا {g} امتیاز|{n} کسان ناست · تر {g} ټکو|{n} seated · to {g} points
l_hint|یک جایگاه را بزن و بنشین\\nروبه‌رویت هم‌تیمی توست|یو ځای ټک کړه او کېنه\\nمخامخ دې ملګری دی|Tap a place to sit down\\nYour partner sits opposite
l_go|هر وقت خواستی شروع کن\\nجای خالی را ربات پر می‌کند|هر وخت پیل کولی شې\\nخالي ځای روبوټ ډکوي|Start whenever you like\\nRobots fill the empty places
l_wait|منتظر شروع\\n{x}|د {x}\\nپیل ته انتظار|Waiting for {x}\\nto start
l_full|همهٔ جایگاه‌ها پر است\\nمی‌توانی تماشا کنی|ټول ځایونه ډک دي\\nننداره کولی شې|All places are taken\\nYou can watch
l_code|کد|کوډ|Code
copied|کد کاپی شد|کوډ کاپي شو|Code copied
aud|تماشاچی|نندارچیان|watching
sit|بنشین|کېنه|Sit
b_start|شروع بازی|لوبه پیل کړه|Start the game
b_stand|بلند شو|پاڅېږه|Stand up
b_invite|دعوت دوستان|ملګري رابولل|Invite friends
b_inv|دعوت|بلنه|Invite
b_rules|قانون بازی|د لوبې قانون|Rules
share|بیا به میز فیسکوت من. کد: {c}|زما د فیسکوټ مېز ته راشه. کوډ: {c}|Come to my fiskot table. Code: {c}
s_t|تنظیم میز|د مېز تنظیم|Table settings
s_goal|بازی تا چند امتیاز|لوبه تر څو ټکو|Points to win
s_secs|زمان هر نوبت، ثانیه|د هر وار وخت، ثانیې|Seconds per turn
us|ما|موږ|Us
them|آن‌ها|هغوی|Them
gold|طلایی|زرین|Gold
blue|آبی|شین|Blue
rang|رنگ|رنګ|Trump
sub|دور {r} · تا {g} امتیاز|پړاو {r} · تر {g} ټکو|Round {r} · to {g} points
robot|ربات|روبوټ|Robot
pk_me|رنگ را انتخاب کن|رنګ وټاکه|Choose the trump
pk|{x} رنگ را انتخاب می‌کند|{x} رنګ ټاکي|{x} chooses the trump
me_any|نوبت توست · هر کارتی بازی کن|ستا وار دی · هر کارت ولوبوه|Your turn · play any card
me_suit|نوبت توست · {{q}} بازی کن|ستا وار دی · {{q}} ولوبوه|Your turn · play {{q}}
me_free|نوبت توست · {{q}} نداری، هر کارتی|ستا وار دی · {{q}} نه لرې، هر کارت|Your turn · no {{q}}, any card
turn|نوبت {x}|د {x} وار|{x}'s turn
took_me|این دست را تو گرفتی|دا لاس تا واخیست|You take this trick
took|{x} گرفت|{x} واخیست|{x} takes it
must|باید {{q}} بازی کنی|باید {{q}} ولوبوې|You have to play {{q}}
r_us|این دور را بردیم|دا پړاو مو وګاټه|We won this round
r_them|این دور را آن‌ها بردند|دا پړاو هغوی وګاټه|They won this round
r_t|این دور را تیم {x} برد|دا پړاو {x} ډلې وګاټه|Team {x} won this round
r_1|1 امتیاز|1 ټکی|1 point
r_2|کوت! 2 امتیاز|کوټ! 2 ټکي|Kot! 2 points
next|دور بعدی می‌آید…|بل پړاو راځي…|The next round follows…
w_us|بردید!|وموګټله!|You won!
w_them|این بار باختید|دا ځل مو وبایلله|You lost this time
w_t|تیم {x} برد|{x} ډلې وګټله|Team {x} won
w_draw|بازی قطع شد|لوبه پرې شوه|The game was cut off
again|یک بازی دیگر|یوه بله لوبه|Play again
again_w|میزبان بازی تازه را شروع می‌کند|کوربه نوې لوبه پیلوي|The host starts a new game
leave|بیرون شدن|وتل|Leave
watch|تماشاچی هستی؛ کارت‌ها پنهان است|نندارچی یې؛ کارتونه پټ دي|You are watching; the cards are hidden
take|جای ربات بنشین|د روبوټ پر ځای کېنه|Take a robot's place
auto|ربات به جای تو بازی می‌کند|روبوټ ستا پر ځای لوبېږي|A robot plays for you
auto_b|خودم بازی می‌کنم|خپله لوبېږم|I play myself
w_all|پیام برای همه…|ټولو ته پیغام…|Message to everybody…
c_none|هنوز پیامی نیست|لا پیغام نشته|No messages yet
snd_1|صداهای بازی روشن شد|د لوبې غږونه چالان شول|Game sounds are on
snd_0|صداهای بازی خاموش شد|د لوبې غږونه بند شول|Game sounds are off
ishost|میزبان|کوربه|Host
kick|بیرون کردن از میز|له مېزه وېستل|Remove from the table
host|میزبان شود|کوربه دې شي|Make host
mute|پیام‌هایش را نشان نده|پیغامونه یې مه ښیه|Hide the messages
unmute|پیام‌هایش را نشان بده|پیغامونه یې وښیه|Show the messages
off|نیست|نشته|Away
here|سر میز|پر مېز|At the table
no|نه|نه|No
lv_t|از بازی بیرون می‌شوی؟|له لوبې وځې؟|Leave the game?
lv_s|ربات به جای تو ادامه می‌دهد. تا آخر بازی می‌توانی برگردی.|روبوټ ستا پر ځای لوبه کوي. د لوبې تر پایه بېرته راتلای شې.|A robot goes on for you. You can come back until the game ends.
lv_n|می‌مانم|پاتې کېږم|I stay
lv_y|بیرون می‌شوم|وځم|Leave
e_no_room|این میز دیگر نیست|دا مېز نور نشته|This table is gone
e_not_in_room|از میز بیرون شدی|له مېزه ووتلې|You are no longer at the table
e_kicked|میزبان تو را بیرون کرد؛ کمی بعد دوباره بیا|کوربه ته وایستلې؛ لږ وروسته بیا راشه|The host removed you; come back a little later
e_full|جا پر است|ځای ډک دی|This table is full
e_not_member|این میز فقط برای اعضای همان گروپ است|دا مېز یوازې د هماغه ګروپ د غړو لپاره دی|This table is only for members of that group
e_in_room|تو در یک میز دیگر بازی داری|ته پر بل مېز لوبه لرې|You have a game at another table
e_busy|همه میزها پر است؛ کمی بعد دوباره بیا|ټول مېزونه ډک دي؛ لږ وروسته بیا راشه|All tables are busy; come back in a little while
e_few|اول یک نفر باید سر میز باشد|لومړی باید یو کس پر مېز وي|Somebody has to sit at the table first
e_seat|این جایگاه گرفته شد؛ یکی دیگر را بزن|دا ځای ونیول شو؛ بل یې ټک کړه|This place was just taken; tap another one
e_late|دیر شد|ناوخته شو|Too late
e_rate|کمی آهسته‌تر|لږ ورو|A little slower, please
e_net|وصل نشد؛ دوباره بزن|ونه نښلېد؛ بیا یې ټک کړه|No connection; please tap again
e_code|کد 6 حرف دارد|کوډ 6 توري لري|The code has 6 characters
g1|4 نفر در 2 تیم بازی می‌کنند. هم‌تیمی روبه‌رویت می‌نشیند.|4 کسان په 2 ډلو کې لوبېږي. ملګری دې مخامخ ناست وي.|4 people play in 2 teams. Your partner sits opposite.
g2|صاحب تاج 5 کارت اول را می‌بیند و رنگ را انتخاب می‌کند. بعد هر کس 13 کارت دارد.|د تاج خاوند لومړي 5 کارتونه ویني او رنګ ټاکي. بیا هر څوک 13 کارتونه لري.|Whoever wears the crown sees 5 cards and names the trump. Then everybody has 13 cards.
g3|باید از همان خال بازی کنی که اول آمده. اگر نداری، هر کارتی آزاد است.|باید هماغه خال ولوبوې چې لومړی راغلی. که یې نه لرې، هر کارت آزاد دی.|You must follow the suit that was led. If you have none, any card is allowed.
g4|بزرگ‌ترین کارت همان خال می‌برد، ولی رنگ از همه قوی‌تر است.|د هماغه خال تر ټولو لوی کارت ګټي، خو رنګ تر ټولو پیاوړی دی.|The highest card of that suit wins, but the trump beats everything.
g5|تیمی که 7 دست بگیرد، 1 امتیاز می‌گیرد. برد 7 به 0 «کوت» است و 2 امتیاز دارد.|هغه ډله چې 7 لاسونه واخلي، 1 ټکی اخلي. 7 پر 0 «کوټ» دی او 2 ټکي لري.|The team with 7 tricks gets 1 point. 7 to 0 is a "kot" and counts 2.
g6|اگر تیم صاحب تاج ببازد، تاج به نفر بعدی می‌رسد.|که د تاج خاوند ډله وبایلي، تاج بل کس ته رسېږي.|If the team with the crown loses, the crown moves on to the next person.
`;
const I = {fa: 1, ps: 2, en: 3}, M = {}; for (const l of RAW.trim().split("\n")) { const a = l.split("|"); M[a[0]] = a; }
let L = "fa"; export const setLang = l => { L = I[l] ? l : "fa"; return L; }; export const lang = () => L; export const has = k => !!M[k];
export function t(k, v) { const a = M[k]; let s = a ? a[I[L]] || a[1] : k; if (v) for (const x in v) s = s.split("{" + x + "}").join(v[x]); return s.replace(/\\n/g, "\n"); }
