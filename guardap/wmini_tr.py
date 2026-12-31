"""Fixed Pashto / English wording of the mini app, so changing the language is instant (no online translation of our own buttons).
UI: key|ps|en for wmini.UI. LAB: Dari text|ps|en for every other label ("#" stands for a number)."""
import re

_UI = """
vc_t|غږیزه خونه|Voice room
vc_gcall|ګروپي زنګ|Group call
vc_in|{n} کسان په|{n} people in
vc_n|{n} کسان|{n} people
vc_wait|نښلېږي…|Connecting…
vc_now|اوس خبرې کوي|Speaking now
vc_calm|څوک خبرې نه کوي|Nobody is speaking
vc_calm_s|د خبرو لپاره خپل مایکروفون پرانیزه|Open your microphone to speak
vc_on|مایکروفون دې خلاص دی، ټول یې اوري|Your microphone is on, everybody hears you
vc_on1|مایکروفون دې خلاص دی، {n} یې اوري|Your microphone is on, {n} hears you
vc_off|مایکروفون دې بند دی، څوک یې نه اوري|Your microphone is off, nobody hears you
vc_asking|مایکروفون ته اجازه ورکړه…|Allow the microphone…
vc_deny|مایکروفون ته اجازه ورنه کړل شوه|The microphone was not allowed
vc_lost|مایکروفون پرې شو؛ یو ځل پاڼه ولمسوه|The microphone stopped; touch the page once
vc_touch|د غږ اورېدو لپاره یو ځل پاڼه ولمسوه|Touch the page once to hear the sound
vc_deaf|د ټولو غږ دې بند کړی|You turned the sound of everybody off
vc_hushed|اډمین ستا مایکروفون بند کړی|An admin closed your microphone
vc_net|انټرنېټ نشته؛ بیا هڅه کېږي|No connection; trying again
vc_k_ear|غږ|Sound
vc_k_add|بلنه|Invite
vc_k_open|خلاصول|Turn on
vc_k_close|بندول|Turn off
vc_k_small|کوچنی|Minimise
vc_k_chat|چټ|Chat
vc_k_out|وتل|Leave
vc_k_end|پرېکول|End
vc_ring|زنګ ووهل شو، ځواب ته په تمه…|Ringing, waiting for an answer…
vc_link|نښلېږي…|Connecting…
vc_noans|ځواب یې ور نه کړ|No answer
vc_over|له {n} سره زنګ پای ته ورسېد|The call with {n} ended
vc_with|له {n} سره زنګ|Call with {n}
vc_talks|{n} خبرې کوي|{n} is speaking
vc_mute|زما لپاره یې بې غږه کړه|Mute for me
vc_unmute|غږ یې خلاص کړه|Unmute
vc_hush|مایکروفون یې بند کړه|Close their microphone
vc_free|د خبرو اجازه ورکړه|Let them speak
vc_kick|له خونې یې وباسه (10 دقیقې)|Remove from the room (10 minutes)
vc_post|په ګروپ کې بلنه|Invite in the group
vc_share|ملګري ته لینک لېږل|Send the link to a friend
vc_posted|بلنه په ګروپ کې ولېږل شوه|The invitation is in the group
vc_rang|بیا زنګ ووهل شو|Called again
vc_none|لا په داسې ګروپ کې نه یې چې دا بوټ ولري|You are not in a group with this bot yet
vc_empty|تش|Empty
vc_return|زنګ ته ستنېدل|Back to the call
vc_left|له غږیزې خونې ووتلې؛ مافیا خپل غږ لري|You left the voice room; Mafia has its own voice
vc_game|لومړی لوبه وتړه|Close the game first
vc_e_full|خونه ډکه ده|The room is full
vc_e_member|ته د دې ګروپ یا چټ غړی نه یې|You are not a member here
vc_e_out|اډمین وایستلې؛ 10 دقیقې وروسته بیا راشه|An admin removed you; come back in 10 minutes
vc_e_moved|دا خونه دې په بل ټیلیفون یا کړکۍ کې خلاصه کړه|You opened this room on another phone or window
vc_e_taken|دا ځای ونیول شو|This seat was taken
vc_e_right|دا کس ستا هم‌رتبه یا لوړ دی|This person has the same or a higher rank
vc_e_told|بلنه همدا اوس ولېږل شوه؛ 10 دقیقې وروسته بیا|Already invited; try again in 10 minutes
vc_e_rang|همدا اوس زنګ ووهل شو؛ لږ صبر وکړه|Just called; wait a little
vc_e_note|بوټ په ګروپ کې ونه شو لیکلای|The bot could not write in the group
vc_e_gone|خونه وتړل شوه|The room closed
vc_e_auth|مینی اپ وتړه او بیا یې خلاص کړه|Close the app and open it again
gm_mafia|مافیا|Mafia
gm_court|فیسکوټ|Fiskot
gm_ludo|لوډو|Ludo
gm_chess|شطرنج|Chess
gm_quiz|سیالي|Quiz
gm_word|کلمې|Word hunt
gm_voice|د ګروپ غږیزه خونه|Group voice room
gp_voice|تر 8 کسانو پورې په غږ، په همدې پروګرام کې|Up to 8 people, inside this app
gp_mafia|4 تر 16 کسان|4–16 players
gm_qrun|سیالي روانه ده|A quiz is running
gm_qwait|د سیالۍ مېز په تمه دی|The quiz table is waiting
gm_wrun|د کلمې لوبه روانه ده|A word game is running
gm_wwait|د کلمې مېز په تمه دی|The word table is waiting
gm_crun|د شطرنج لوبه روانه ده|A chess game is running
gm_cwait|د شطرنج مېز په تمه دی|The chess table is waiting
gm_frun|د فیسکوټ لوبه روانه ده|Fiskot is running
gm_fwait|د فیسکوټ مېز په تمه دی|The fiskot table is waiting
gm_mrun|د مافیا لوبه روانه ده|Mafia is running
gm_mwait|د مافیا لوبه په تمه ده|Mafia is waiting
gp_court|4 کسان|4 players
gp_ludo|2 تر 4 کسان|2–4 players
gp_chess|2 کسان|2 players
gp_quiz|1 تر 8 کسان|1–8 players
gp_word|1 تر 6 کسان|1–6 players
gm_run|ستاسو لوبه روانه ده|Your game is running
gm_wait|ستاسو لوبه په تمه ده|Your game is waiting
gm_go|لوبې ته ستنېدل|Back to the game
gm_n|{n} کسان|{n} players
gm_nogroup|تاسو په هغه ګروپ کې غړی نه یاست|You are not a member of that group
d_today|نن|Today
d_yday|پرون|Yesterday
pc_you|ته|You
pc_you2|ځان|yourself
pc_photo|انځور|Photo
pc_draft|مسوده:|Draft:
pc_call_on|زنګ روان دی · {n} کسان|Call in progress · {n}
pc_new|نوې خبرې پیل کړه|Start a new chat
pc_new_h|په ګروپ کې د چا پیغام ته ځواب ورکړه او دا ولیکه. چې ومني، خبرې دلته راځي|In the group, reply to the person's message and write this. When they accept, the chat appears here
pc_priv|یوازې د همدې خبرو غړي یې ویني · پیغامونه له 7 ورځو وروسته پاکېږي|Only members of this chat can see it · messages are deleted after 7 days
pc_sub|{n} کسان|{n} people
pc_join|ګډون|Join
pc_re|{n} ته ځواب|Reply to {n}
pc_ph|پیغام ولیکه…|Write a message…
pc_newl|نوي پیغامونه|New messages
pc_s_new|شخصي خبرې جوړې شوې|Private chat created
pc_s_join|{n} راغی|{n} joined
pc_s_leave|{n} ولاړ|{n} left
pc_s_kick|{n} وویستل شو|{n} was removed
pc_s_callinv|{n} زنګ ته بلنه ورکړه|{n} invited to the call
pc_reply|ځواب ورکول|Reply
pc_del|د ټولو لپاره پاکول|Delete for everyone
pc_del0|پاکول|Delete
pc_mem|د خبرو غړي · {n} له {m} څخه|Chat members · {n} of {m}
pc_owner|د خبرو جوړوونکی|Chat creator
pc_add|غړی زیاتول|Add a member
pc_add_h|بلنه ګروپ ته ځي او باید ویې مني|The invitation goes to the group and has to be accepted
pc_leave|وتل|Leave
pc_end|د ټولو لپاره پای|End chat for everyone
pc_gone|پیغام پاک شوی|Message deleted
pc_over|دا خبرې نورې پرانیستې نه دي|This chat is no longer open
pc_fail|ونه رسېد؛ بیا یې ولېږه|Not delivered; send again
pc_fail2|ونه لېږل شو؛ بیا|Not sent; try again
pc_off|نښلېږي…|Connecting…
pc_kick_q|{n} له خبرو وویستل شي؟|Remove {n} from the chat?
pc_leave_q|له دې خبرو وځې؟|Leave this chat?
pc_end_q|خبرې د ټولو لپاره وتړل شي او ټول پیغامونه پاک شي؟|Close the chat for everyone and delete all messages?
pc_leave_ok|له خبرو ووتلې|You left the chat
pc_end_ok|خبرې وتړل شوې|Chat closed
pc_inv|بلنه|Invite
pc_inv_ok|بلل شوی|Invited
pc_inv_sent|بلنه ګروپ ته ولېږل شوه|Invitation sent in the group
pc_find|نوم یا شمېرنیز آیډي…|Name or numeric ID…
pc_full|خبرې ډکې دي|The chat is full
pc_notm|دا کس نور په ګروپ کې نشته|This person is no longer in the group
pc_nobody|څوک ونه موندل شول|Nobody found
pc_quota|د نن لپاره انځورونه بس دي؛ سبا بیا|Enough pictures for today; try again tomorrow
pc_badpic|دا انځور پرانیستل نه شو|This picture could not be opened
pf_t|زما پروفایل|My profile
pf_id|شمېرنیز آیډي|Numeric ID
pf_r_developer|د بوټ جوړوونکی|Bot creator
pf_r_assistant|د بوټ مرستیال|Bot assistant
pf_r_owner|د ګروپ څښتن|Group owner
pf_r_admin|اډمین|Admin
pf_r_member|غړی|Member
pf_chats|خصوصي چټونه|Private chats
pf_chats_n|{n} فعال چټونه|{n} open
pf_chats_0|لا خصوصي چټ نه لرې|No private chats yet
pf_act|زما فعالیت|My activity
pf_other|بل ګروپ وګوره|See another group
pf_since|غړیتوب له|member since
pf_week|د دې اوونۍ پیغامونه|This week
pf_rank|په ګروپ کې درجه|Rank in group
pf_total|ټول پیغامونه|All messages
pf_next|{n} امتیازه تر «{t}»|{n} points to “{t}”
pf_top|تر ټولو لوړ مقام|Highest level
pf_buy|زما پېرودنې|My purchases
pf_all|ټولې {n} پېرودنې|Show all {n}
pf_o_done|فعال شو|Activated
pf_o_new|د تایید په تمه|Waiting for approval
pf_o_unpaid|رسید دې نه دی لېږلی|No receipt sent
pf_o_no|رد شو|Declined
pf_o_back|بېرته ورکړل شو|Refunded
pf_help|د امرونو لارښود|Command guide
pf_help_h|د بوټ ټول امرونه له بېلګو سره|Every bot command with examples
wd_0|ش|Sa
wd_1|ی|Su
wd_2|د|Mo
wd_3|س|Tu
wd_4|چ|We
wd_5|پ|Th
wd_6|ج|Fr
o_unpaid|بې رسیده|No receipt
o_no|رد شو|Declined
o_back|بېرته ورکړل شو|Refunded
cu_USD|ډالر|USD
cu_EUR|یورو|EUR
home|کور|Home
protect|ساتنه|Protection
sub|ګډون|Plan
games|لوبې|Games
my_groups|زما ګروپونه|My groups
shortcuts|لنډې لارې|Shortcuts
ok|روغ|Healthy
rights|لاسرسی غواړي|Needs access
renew|نوی کړه|Renew
saved|خوندي شو|Saved
fail|خوندي نه شو|Not saved
no_edit|یوازې مالک او مشر بدلون راوړي؛ ته یې یوازې لیدلی شې.|Only the owner and seniors can change this; you can view it.
removed|نن پاک شوي|Removed today
tabchi|تبچي|Spam bots
abm|د خیانت خبرتیا|Betrayal alerts
safe|خوندي اډمین|Safe admins
calm|هر څه آرام دي|All calm
today|نن {r} پیغامونه پاک، {t} تبچي ونیول شول، {a} د خیانت خبرتیاوې|Today: {r} messages removed, {t} spam bots caught, {a} betrayal alerts
stats|د 7 ورځو شمېرې|7-day stats
msgs|پیغامونه|Messages
joins|ننوتل|Joins
del|پاک شوي|Removed
safe_l|خوندي|Safe
manual_l|لاسي|manual
owner_l|مالک|Owner
senior_l|مشر|Senior
manual_hint|لاسي اډمین بوټ د خیانت پر مهال نه شي لرې کولی؛ په ټیلیګرام کې یې اډمیني واخله چې «ادمین امن کن» راشي.|The bot cannot demote a manually added admin during a betrayal; remove their admin role in Telegram so “ادمین امن کن” appears.
promote_hint|نوی اډمین: په ګروپ کې یې پیغام ته ځواب ورکړه او ولیکه «ترفیع»|New admin: reply to their message in the group and write «ترفیع»
link|د غوښتنې لینک|Join request link
copy|کاپي|Copy
copied|کاپي شو|Copied
sub_until|فعال تر|Until
sub_off|ګډون پای ته رسېدلی|Plan expired
sub_wait|د واخان د تایید په تمه|Waiting for Wakhan approval
days|ورځې|days
buy|اخیستل او نوي کول|Buy or renew
sub_hint|اخیستل د واخان د تادیې په پاڼه کې کېږي|Purchases are made on the Wakhan payment page
open_games|لوبې پرانیزه|Open games
old_more|چټونه او پروفایل|Chats and profile
old_more_h|شخصي چټونه، پروفایل او مډالونه|Private chats, profile and medals
back|شاته|Back
loading|بارېږي…|Loading…
retry|بیا هڅه|Try again
auth|دا پاڼه یوازې له ټیلیګرام څخه پرانیستل کېږي|This page opens only inside Telegram
none|لا تر اوسه هېڅ ګروپ نه لرې. بوټ خپل ګروپ ته ورزیات او اډمین یې کړه.|No groups yet. Add the bot to your group and make it an admin.
save_text|خوندي کړه|Save
porn_on|د پورن ضد فعال|Anti-porn on
porn_off|د پورن ضد بند|Anti-porn off
all_calm|آرام|Calm
week|تېرې 7 ورځې|Last 7 days
locks|قلفونه|Locks
locks_hint|22 قلفونه · 5 حالتونه|22 locks · 5 modes
admins|اډمینان|Admins
attention|نن مو کار درلود|Busy today
custom|خپل تنظیم|Custom setup
rights_hint|پر هر حق ټک ووهه چې پرانیستل یا بند شي|Tap a right to turn it on or off
r_ban|بن|Ban
r_mute|چوپتیا|Mute
rq_mute|1 ساعت چوپتیا|Mute 1 hour
r_warn|خبرداری|Warn
r_purge|پاکول|Purge
r_settings|تنظیمات|Settings
r_special|ځانګړی|Special
r_pin|ټومبل|Pin
r_locks|قلفونه|Locks
r_tag|ټګ|Tag
demote|له اډمینۍ لرې کول|Demote
demote_q|دا اډمین لرې شي؟|Demote this admin?
e_protected|پر جوړوونکي او مرستیالانو نه کېږي|Not possible for the developer and assistants
e_owner_only|یوازې د ګروپ مالک یې کولی شي|Only the group owner can do this
e_not_admin|دا کس نور اډمین نه دی|This person is no longer an admin
e_not_bot_promoted|یوازې هغه اډمین لرې کېږي چې بوټ ټاکلی وي|Only admins promoted by the bot can be demoted
empty_list|خالي|Empty
left_h|{h} ساعته پاتې|{h} hours left
mute_l|چوپ شوی|Muted
ban_l|بن|Banned
free|خلاص یې کړه|Release
freed|خلاص شو|Released
mode_any|د پیغام هر ځای|Anywhere in the message
media_reply|رسنیز ځواب|Media reply
rp_key|کلمه (لکه: قوانین)|Word (e.g. rules)
rp_ans|ځواب — څو ځوابونه په | بېل کړه|Answer — separate several with |
rp_add|ځواب زیات کړه|Add reply
rp_need|کلمه او ځواب ولیکه|Write the word and the answer
deleted|پاک شو|Deleted
e_short_key|کلمه باید لږ تر لږه 2 توري وي|The word needs at least 2 letters
e_is_command|دا کلمه د بوټ امر دی|This word is a bot command
e_full|حد پوره دی|Limit reached
log_cats|څه دې ثبت شي|What to record
log_change|چینل بدل کړه|Change channel
log_off|چینل پرې کړه|Disconnect channel
log_off_q|د لاګ چینل پرې شي؟|Disconnect the log channel?
log_pick|چینل وټاکه|Choose channel
log_hint|د بوټ او مدیرانو هر کار ستا په شخصي چینل کې ثبتېږي؛ تڼۍ ووهه او د بوټ په شخصي چټ کې خپل چینل وټاکه|Everything the bot and admins do is recorded in your private channel; tap the button and pick your channel in the bot's chat
help|لارښود|Help
help_title|لارښود|Help
help_sub|{n} امرونه|{n} commands
help_search|امر ولیکه… لکه سکوت|Type a command… e.g. سکوت
help_top|ډېر کارېدونکي|Most used
help_none|امر ونه موندل شو|No command found
help_copied|کاپي شو — په ګروپ کې یې ولېږه|Copied — send it in the group
help_open_locks|د قلفونو تنظیمات|Lock settings
help_of|د دې برخې لارښود|Help for this section
help_hint|پر هر امر ټک ووهه چې بېلګې او اړین حق یې ووینې؛ د کاپي نښه امر کاپي کوي|Tap a command to see examples and the right it needs; the copy icon copies it
help_ex|بېلګې|Examples
help_syn|هم‌مانا|Same meaning
help_reply|ځواب|Reply
help_all|ټول|All
help_more|ټول {t}|All {t}
help_results|{n} پایلې|{n} results
help_sub_tab|د ګډون برخه|Plan tab
help_cmds|{n} امرونه|{n} commands
timeline|مهال لیک|Timeline
timeline_hint|د بوټ او مدیرانو هر کار|Everything the bot and admins did
queue|د کتنې کتار|Review queue
queue_hint|ستا پرېکړې ته په تمه|Waiting for you
member|غړی|Member
member_hint|لټون او د غړي کارت|Search and member card
tl_all|ټول|All
tl_more|زاړه|Older
tl_empty|په دې موده کې هېڅ ثبت شوي نه دي|Nothing recorded in this period
undo|بېرته|Undo
undone|بېرته شو|Undone
q_joins|د ننوتلو غوښتنې|Join requests
q_reports|د غړو راپورونه|Member reports
q_cases|د خیانت ضد|Anti-betrayal
q_vision|هایپر ویژن — شکمن|Hyper Vision — suspicious
v_del|پاک یې کړه|Delete
v_ok|روغ دی|It is fine
v_conf|ډاډ|Confidence
vs_cards|د کتنې کارت|Review cards
vs_removed|پخپله پاک|Auto-removed
vs_right|سم و|Correct
vs_wrong|غلط و|Wrong
vs_pending|پرېکړې ته په تمه|awaiting decision
vs_empty|په تېرو 7 ورځو کې څه نه وو|Nothing in the last 7 days
q_empty|کتار خالي دی — هېڅ درته په تمه نه دي|The queue is empty — nothing is waiting for you
approve|تایید|Approve
decline|رد|Decline
decline_ban|رد او بن|Decline and ban
r_del|پاک|Delete
r_ignore|پرېږده|Ignore
r_false|بې‌ځایه راپور|False report
reporters|{n} کسانو راپور ورکړ|Reported by {n}
open_msg|پیغام وګوره|View message
c_soft|خبرتیا|Alert
c_hard|پخپله لرې کول|Auto-demoted
c_kind_mute|ډله‌ییزه چوپتیا|Mass mute
c_kind_ban|ډله‌ییز بن|Mass ban
c_kind_kick|ډله‌ییز ایستل|Mass kick
c_ok|کار یې سم دی|Their action is fine
c_dm|لرې یې کړه|Demote them
c_un|بنونه بېرته کړه|Undo the bans
c_un_mute|چوپتیاوې بېرته کړه|Undo the mutes
no_user|بې یوزرنېم|No username
mem_search|عددي آی‌ډي، @یوزرنېم یا نوم|Numeric ID, @username or name
mem_none|څوک ونه موندل شو|Nobody found
mem_pick|کوم یو؟|Which one?
mem_msgs|پیغامونه 7 / 30 ورځې|Messages 7 / 30 days
mem_warns|خبرداري|Warnings
mem_xp|نمرې|Points
mem_joined|غړی له|Member since
mem_viol|تېرې 30 ورځې|Last 30 days
v_porn|پورن|Porn
v_lock|قلف|Lock
v_word|کلمه|Word
v_flood|فلوډ|Flood
v_warn|خبرداری|Warning
v_mute|چوپتیا|Mute
v_ban|بن|Ban
st_member|غړی|Member
st_restricted|چوپ شوی|Muted
st_kicked|بن|Banned
st_left|وتلی|Left
st_administrator|اډمین|Admin
st_creator|مالک|Owner
st_unknown|نامعلوم|Unknown
shield_hits|په {n} نورو ګروپونو کې نیول شوی|Caught in {n} other groups
gban_on|په تور لېست کې|Blacklisted
act_mute|چوپ کړه|Mute
act_unmute|چوپتیا لرې کړه|Unmute
act_ban|بن|Ban
act_unban|بن لرې کړه|Unban
act_kick|وباسه|Kick
act_warn|خبرداری|Warn
act_unwarn|خبرداری لرې کړه|Remove warning
mute_for|موده|Duration
search|لټون|Search
stats30|شمېرې|Stats
stats_hint|30 ورځې · بهیر او فعالان|30 days · trend and top members
vs_prev|د تېرو {d} ورځو په پرتله|vs previous {d} days
best_hour|تر ټولو ګڼه ساعت|Busiest hour
best_day|تر ټولو ګڼه ورځ|Busiest day
rate|په هرو 1000 پیغامونو کې پاک شوي|Removed per 1000 messages
hours|د فعالیت ساعتونه|Active hours
top|تر ټولو فعال|Most active
viol|سرغړونې په ډول|Violations by type
v_tabchi|تبچي|Spam bots
d7|7 ورځې|7 days
d30|30 ورځې|30 days
d90|90 ورځې|90 days
no_data|لا معلومات نشته|No data yet
backup|د ګروپ بک‌اپ|Group backup
backup_hint|نوم، انځور، اجازې، اډمینان، ټومبل شوي|Name, photo, permissions, admins, pin
bk_none|بک‌اپ نشته|No backup
bk_take|نوی بک‌اپ واخله|Take a new backup
bk_taken|بک‌اپ واخیستل شو|Backup taken
bk_same|هر څه له بک‌اپ سره یو شان دي|Everything matches the backup
bk_diff|له اوس سره توپیر|Different from now
bk_restore|بېرته راوړل|Restore
bk_all|ټول بېرته راوړه|Restore all
bk_auto|هره ورځ پخپله نوی کېږي؛ وروستي 3 ساتل کېږي|Refreshed automatically every day; the last 3 are kept
bk_with_photo|له انځور سره|With photo
bk_no_photo|بې انځوره|No photo
bk_admins|{n} اډمینان|{n} admins
wl_test|ښه‌راغلاست وازمویه|Test welcome
wl_default|اصلي متن|Default text
wl_photo_on|د ښه‌راغلاست انځور ټاکل شوی|Welcome photo is set
wl_photo_off|بې انځوره|No photo
wl_photo_del|انځور پاک کړه|Remove photo
wl_sent|ګروپ ته ولېږل شو|Sent to the group
health|د ګروپ روغتیا|Group health
bk_age|وروستی بک‌اپ {h} ساعته مخکې|Last backup {h} hours ago
open|پرانیزه|Open
staff|ستاد|Staff
st_title|د واخان ستاد|Wakhan staff
st_groups|ګروپونه|Groups
st_active|فعال|Active
st_exp7|پای ته نږدې|Ending soon
st_expired|پای ته رسېدلي|Expired
st_new7|نوي (7 ورځې)|New (7 days)
st_today|نن په ټولو ګروپونو کې|Today in all groups
st_msgs|د نن پیغامونه|Messages today
st_queue|د کتنې په کتار کې|In review queue
st_rev|عاید|Revenue
st_rev_today|نن|Today
st_rev_7|7 ورځې|7 days
st_rev_30|30 ورځې|30 days
st_rev_n|{n} تادیې|{n} payments
st_tool_groups|ګروپونه|Groups
st_tool_bcast|ټولیز پیغام|Broadcast
st_tool_feed|ژوندی فیډ|Live feed
st_tool_user|کاروونکی|User
st_tool_health|د بوټ روغتیا|Bot health
f_all|ټول|All
f_live|فعال|Active
f_exp7|پای ته نږدې|Ending soon
f_expired|پای ته رسېدلي|Expired
g_days|{n} ورځې|{n} days
g_expired|پای ته رسېدلی|Expired
g_msgs|نن {n} پیغامونه|{n} messages today
g_last|وروستی کار|Last activity
g_open|تنظیمات|Settings
g_credit|کرېډیټ|Credit
g_leave|بوټ وباسه|Remove bot
g_leave_q|بوټ له دې ګروپه ووځي؟|Make the bot leave this group?
credited|نوی شو|Extended
dev_only|یوازې د بوټ جوړوونکی|Bot developer only
bc_seg|چا ته|To whom
bc_owners|مالکان (شخصي چټ)|Owners (private chat)
bc_groups|په ګروپونو کې|Inside groups
bc_active|فعال|Active
bc_all|ټول|All
bc_expired|پای ته رسېدلي|Expired
bc_exp7|پای ته نږدې|Ending soon
bc_text|د پیغام متن (b, i, a اجازه لري)|Message text (b, i, a allowed)
bc_count|{n} منزلونه|{n} recipients
bc_send|ولېږه|Send
bc_sure|پیغام {n} منزلونو ته ولېږل شي؟|Send the message to {n} recipients?
bc_cancel|لغوه|Cancel
bc_running|لېږل کېږي|Sending
bc_done|پای ته ورسېد|Finished
bc_sent|لېږل شوي|Sent
bc_failed|ناکام|Failed
bc_skipped|پرېښودل شوي|Skipped
bc_busy|بل لېږل روان دی|Another broadcast is running
u_found_in|په دې ګروپونو کې لیدل شوی|Seen in these groups
u_shield|نیول شوی (ډال)|Caught (shield)
u_acts|د 30 ورځو سرغړونې|Violations in 30 days
u_none|کاروونکی ونه موندل شو|No user found
st_tool_orders|تادیې|Payments
st_tool_assist|مرستیالان|Assistants
o_new|په تمه|Pending
o_done|بشپړ شوي|Completed
o_all|ټول|All
o_none|تادیه نشته|No payments
o_approve|تایید او چارج|Approve and credit
o_reject|رد|Reject
o_buyer|پېرودونکی|Buyer
o_age|{h} ساعته مخکې|{h} hours ago
o_manual|لاسي لېږد|Manual transfer
o_auto|پخپله|Automatic
o_porn|له پورن ضد سره|With anti-porn
o_promo|کوډ|Code
o_hint|لاسي تادیې (افغانۍ / کارت) د رسید له لیدو وروسته تایید کړه؛ سټارز پخپله دی|Approve manual payments (Afghani / card) after seeing the receipt; Stars are automatic
a_add|مرستیال زیات کړه|Add assistant
a_ref|عددي آی‌ډي یا @یوزرنېم|Numeric ID or @username
a_remove|لرې کول|Remove
a_none|مرستیال نشته|No assistants
a_hint|مرستیال ټول ګروپونه ویني او پکې کار کوي؛ کرېډیټ، تادیه او ټولیز پیغام یوازې ستا دي|Assistants see and manage all groups; credit, payments and broadcasts stay with you
e_not_found|ونه موندل شو؛ باید مخکې یې له بوټ سره چټ کړی وي|Not found; they must have chatted with the bot before
sc_time|د لېږلو وخت|Send time
sc_text|د پیغام متن|Message text
sc_add|زیات کړه|Add
sc_full|د 5 پیغامونو حد پوره دی|The limit of 5 messages is reached
sc_none|پیغام نه دی ټاکل شوی|No messages scheduled
e_bad_time|وخت لکه 09:00 ولیکه|Write the time like 09:00
e_no_text|متن ولیکه|Write the text
st_tool_black|تور لېست|Blacklist
bl_gban|تور لېست|Blacklist
bl_tabchi|تبچي|Spam bots
bl_add|زیات کړه|Add
bl_reason|دلیل (اختیاري)|Reason (optional)
bl_ban_now|همدا اوس په فعالو ګروپونو کې هم بن شي|Also ban in active groups right now
bl_remove|لرې کول|Remove
bl_none|خالي|Empty
bl_hint_gban|څوک چې دلته وي، د واخان په ټولو ګروپونو کې د ننوتلو یا پیغام پر مهال بنېږي|Anyone listed here is banned in all Wakhan groups when they join or write
bl_hint_tabchi|د تبچي ضد نیول شوي؛ لرې کول = په هر ځای کې خلاص|Caught by anti-spam-bot; removing = free everywhere
bl_until|{d} ورځې|{d} days
bl_by|له خوا|by
bl_not_effective|ثبت شو؛ تر 2 دقیقو پورې په ټولو ګروپونو کې پلي کېږي|Recorded; takes effect in all groups within 2 minutes
bl_banned_n|په {n} ګروپونو کې بن شو|Banned in {n} groups
h_uptime|روښانه له|Up since
h_hours|{h} ساعته|{h} hours
h_db|ډیټابېس|Database
h_ai|د AI کیلي|AI key
h_yes|چمتو|Ready
h_no|نشته|Missing
h_acts|د 24 ساعتو کارونه|Actions in 24 hours
h_pending|په تمه ننوتل|Pending joins
h_reports|خلاص راپورونه|Open reports
h_stale|زوړ بک‌اپ|Stale backups
h_rss|حافظه|Memory
h_i18n|خوندي ژباړې|Saved translations
health_ok|هر څه پر خپل ځای دي|Everything is in place
health_bad|{n} موارد پاملرنه غواړي|{n} items need attention
fix|سم یې کړه|Fix
m_1h|1 ساعت|1 hour
m_24h|24 ساعته|24 hours
m_7d|7 ورځې|7 days
m_0|تل|Forever
protected_u|پر دې کس څه نه شي کېدای|Nothing can be done to this person
done|وشو|Done
sure|ډاډه یې؟|Are you sure?
role_developer|د بوټ جوړوونکی|Bot developer
role_assistant|د جوړوونکي مرستیال|Developer's assistant
role_owner|د ګروپ مالک|Group owner
role_senior|مشر|Senior
role_admin|اډمین|Admin
role_member|غړی|Member
app_name|واخان محافظ|Wakhan Guard
hello|سلام {n} · {g} ګروپونه|Hi {n} · {g} groups
err|تېروتنه|Error
app_lang|د اپ ژبه|App language
pr_this|د دې ګروپ تنظیمات|Settings of this group
pr_other|د بل ګروپ تنظیمات|Settings of another group
sh_this|ګډون د دې ګروپ لپاره|Plan for this group
sh_other_g|ګډون د بل ګروپ لپاره|Plan for another group
sh_more|ټک ووهه او له {n} نورو ګروپونو یې وټاکه|Tap to choose from your {n} other groups
sh_for|د {g} لپاره|For {g}
sh_till_s|تر {d}|until {d}
sh_star_s|{n} ستوري|{n} Stars
sh_folder|ګروپ وټاکه|Choose group
sh_count|{n} ګروپونه|{n} groups
sh_pick|کوم ګروپ؟|Which group?
sh_hint|لومړی خپل ګروپ وټاکه؛ بیا به بیې دلته راشي|Choose your group first; the prices then appear here
sl_h|خپل ګروپ واخان ته وسپاره|Let Wakhan guard your group
sl_s|شپه او ورځ ويښ دی او ستا د ګروپ ساتنه کوي.|Awake day and night, it looks after your group by itself.
sl_back|د دې ګروپ ګډون پای ته رسېدلی|This group's plan has ended
sl_back_s|ستا تنظیمات پر ځای دي. تمدید یې کړه چې بیا ويښ شي.|Your settings are still here. Renew it and the guard wakes up again.
sl_1|د پورن ضد|Anti-porn
sl_1s|عکس، فلم او سټیکر|Photos, films, stickers
sl_2|د تبچي او برید ضد|Anti-spam and raids
sl_2s|اعلانونه او ډله‌ییز ننوتل|Adverts and mass joins
sl_3|قفلونه او خوندي اډمین|Locks and safe admins
sl_3s|د ګروپ بشپړ کنټرول|Full control of the group
sl_4|لوبې او تفریح|Games and fun
sl_4s|مافیا، فیسکوټ، لوډو|Mafia, Fiskot, Ludo
sl_price|بیې|Prices
sl_how|څنګه پیلېږي|How it starts
sl_h1|بوټ ګروپ ته ورزیات کړه|Add the bot to your group
sl_h1s|او اډمین یې کړه|and make it an admin
sl_h2|موده وټاکه او پیسې ورکړه|Choose how long and pay
sl_h2s|په سټارز سمدستي فعالېږي؛ نورې لارې د رسید له کتلو وروسته|Stars work at once; other ways after the receipt is checked
sl_h3|بس؛ ساتونکی ويښ دی|Done, the guard is awake
sl_h3s|هر څه له همدې مینی‌اپ تنظیمېږي|Everything is set from this app
sl_ask|پوښتنه لرې؟|Any questions?
cl_t|قفل او پاکول|Lock and clean
cl_s|د ګروپ تړل، د پیغامونو پاکول|Close the group, delete messages
cl_open|ګروپ خلاص دی|The group is open
cl_open_s|ټول لیکلی شي|Everybody can write
cl_closed|ګروپ تړلی دی|The group is locked
cl_until|په {t} بجو پخپله خلاصېږي|It opens by itself at {t}
cl_hand|تر هغو چې ته یې خلاص کړې|Until you open it
cl_30|30 دقیقې|30 minutes
cl_1h|1 ساعت|1 hour
cl_2h|2 ساعته|2 hours
cl_6h|6 ساعته|6 hours
cl_8h|8 ساعته|8 hours
cl_24|1 ورځ|1 day
cl_47|ټول|All
cl_me|تر هغو چې زه یې خلاص کړم|Until I open it
cl_do_lock|قفل یې کړه|Lock it
cl_do_open|خلاص یې کړه|Open it
cl_no|ته د دې کار حق نه لرې|You do not have this right
cl_msgs|د پیغامونو پاکول|Delete messages
cl_all|ټول وټاکه|Choose all
cl_none|هیڅ یو|None
cl_pick|وټاکه چې څه پاک شي|Choose what to delete
cl_do_purge|پاک کړه: {n} پیغامونه|Delete {n} messages
cl_safe|نجوا او سنجاق شوی پیغام نه پاکېږي. ټلګرام یوازې د وروستیو 47 ساعتونو پیغامونه پرېږدي.|Whispers and the pinned message stay. Telegram allows only the last 47 hours.
cl_ppl|اضافي غړي|Extra members
cl_dead|حذف شوي اکاونټونه|Deleted accounts
cl_dead_s|نور څوک نه پکې شته|Nobody uses them any more
cl_bots|بوټونه|Bots
cl_bots_s|اډمین بوټونه پاتې کېږي|Admin bots stay
cl_find|پیدا کړه|Find
cl_look|لټوم… ښايي یوه دقیقه ونیسي|Looking… it may take a minute
cl_run|{n} پیغامونه پاکېږي…|Deleting {n} messages…
cl_run2|{n} حسابونه ایستل کېږي…|Removing {n} accounts…
cl_f_dead|{n} حذف شوي اکاونټونه پیدا شول|{n} deleted accounts found
cl_f_bots|{n} بوټونه پیدا شول|{n} bots found
cl_f_none|هیڅ پیدا نه شول|Nothing found
cl_part|یوازې هغه چې بوټ پخپله لیدلي|Only those the bot has seen itself
cl_kick|وباسه|Remove
cl_done|{n} پیغامونه پاک شول|{n} messages deleted
cl_done2|{n} حسابونه وایستل شول|{n} accounts removed
cl_auto|اتومات پاکول|Automatic cleaning
cl_a_all|هره ورځ، ټول پیغامونه|Every day, all messages
cl_a_media|یوازې عکس، فلم، غږ او فایل|Only photos, films, voice and files
cl_del|لرې کړه|Remove
cl_add|نوی ساعت|New time
cl_add_s|هره ورځ په هماغه ساعت|Every day at this time
cl_add_h|هره ورځ په دې ساعت پیغامونه پخپله پاکېږي.|Every day at this time the messages are deleted by themselves.
cl_time|ساعت|Time
cl_q_lock|ګروپ قفل شي؟|Lock the group?
cl_q_purge|{n} پیغامونه پاک شي؟|Delete {n} messages?
cl_q_purge_s|دا کار بېرته نه راګرځي.|This cannot be undone.
cl_q_kick|{n} حسابونه وایستل شي؟|Remove {n} accounts?
cl_q_kick_s|اډمینان او د واخان بوټونه پاتې کېږي.|Admins and the Wakhan bots stay.
cl_yes|پاک یې کړه|Delete
cl_nope|نه|No
cl_e_no_right|ته د دې کار حق نه لرې|You do not have this right
cl_e_no_bot_right|بوټ د غړو د محدودولو حق نه لري|The bot may not restrict members
cl_e_busy|یو کار همدا اوس روان دی|Something is already running
cl_e_nothing|د پاکولو لپاره هیڅ نشته|There is nothing to delete
cl_e_full|د 5 ساعتونو حد ډک دی|There are already 5 times
cl_e_old|زوړ شوی؛ بیا «پیدا کړه» ووهه|Too old, press Find again
cl_e_no_plan|د دې ګروپ ګډون فعال نه دی|This group has no active plan
ck_photo|عکس|Photos
ck_video|فلم|Films
ck_gif|ګیف|GIFs
ck_sticker|سټیکر|Stickers
ck_voice|غږ|Voice
ck_music|سندره|Music
ck_file|فایل|Files
ck_text|متن|Text
ck_svc|ننوتل او وتل|Joins and leaves
dl_t|پاک شوي پیغامونه|Removed messages
dl_s|ولې پاک شول، او بېرته راوړل|Why, and putting them back
dl_h|هغه څه چې بوټ پاک کړي او دلیل یې. متن او غږ تر 24 ساعتونو بېرته راځي.|What the bot removed and why. Text and voice can come back for 24 hours.
dl_can|راګرځي|Can return
dl_done|راوګرځېد|Back
dl_none|لا هیڅ نه دي پاک شوي|Nothing was removed yet
dl_one|پاک شوی پیغام|Removed message
dl_why|دلیل|Reason
dl_voice|غږیز پیغام|Voice message
dl_not|دا پیغام نه راګرځي. بوټ یوازې هغه متن او غږ تر 24 ساعتونو ساتي چې د قفل، منع کلمې یا فلوډ له امله پاک شوي وي.|This one cannot come back. Only text and voice removed by a lock, a forbidden word or the flood guard are kept, for 24 hours.
dl_who|غړی وګوره|See the member
dl_back|بېرته یې راوړه|Put it back
dl_ok|پیغام ګروپ ته راوګرځېد|The message is back in the group
dl_gone|د راګرځولو وخت یې تېر شوی|It is too late to put it back
cl_save|خوندي کړه|Save
sh_own|مالک|Owner
sh_adm|اډمین|Admin
sh_new|نوی ګروپ زیات کړه|Add a new group
sh_new_h|بوټ خپل ګروپ ته ورزیات او اډمین یې کړه|Add the bot to your group and make it an admin
sh_change|بدلول|Change
sh_none|لا داسې ګروپ نشته چې مالک یا اډمین یې وې|There is no group yet where you are owner or admin
sh_cur|د تادیې اسعار|Currency
sh_dur|د ګډون موده|Duration
sh_m|{n} میاشتې|{n} months
sh_other|بله موده|Other duration
sh_off|{n}% تخفیف|{n}% off
sh_porn|د پورن ضد|Anti-porn
sh_porn_h|+ {p} د {m} لپاره|+ {p} for {m}
sh_porn_on|تر {d} فعال دی|active until {d}
sh_code|د تخفیف کوډ لرې؟|Have a discount code?
sh_apply|پلي کړه|Apply
sh_code_ok|کوډ {c}: {n}% تخفیف|Code {c}: {n}% off
sh_code_bad|کوډ سم نه دی یا پای ته رسېدلی|The code is wrong or used up
sh_total|ټول|Total
sh_until|فعال تر {d}|Active until {d}
sh_pay|تادیه|Pay
sh_stars|د ټیلیګرام له لارې · {n} ستوري|Through Telegram · {n} Stars
sh_paid|تادیه وشوه؛ ګډون فعالېږي|Paid; the plan is being activated
sh_order|امر {n}|Order {n}
sh_amount|اندازه|Amount
sh_tap|پر شمېرې ټک ووهه چې کاپي شي|Tap a number to copy it
sh_s1|پیسې ولېږه|Send the amount
sh_s2|د رسید انځور کېږده|Add the receipt photo
sh_photo|د رسید انځور وټاکه|Choose the receipt photo
sh_photo_ok|انځور چمتو دی · بدلول|Photo ready · change
sh_note|د لېږد شمېره یا یادښت (اختیاري)|Transaction number or note (optional)
sh_send|رسید ولېږه|Send receipt
sh_need|د رسید انځور یا یادښت پکار دی|A receipt photo or a note is needed
sh_sent|رسید ورسېد|Receipt received
sh_sent_h|له تایید وروسته ستا د ګروپ ګډون پخپله فعالېږي|After approval your group's plan is activated automatically
sh_support|ملاتړ|Support
sh_off_pay|تادیه اوس فعاله نه ده؛ ملاتړ ته پیغام ولېږه|Payment is not available right now; write to support
cu_AFN|افغانۍ|AFN
cu_XTR|سټارز|Stars
cu_IRT|تومان|Toman
cu_USDT|USDT|USDT
cu_TON|TON|TON
t_mem|غړي|Members
t_more|نور|More
h_members|{n} غړي|{n} members
h_sub_d|ګډون: {n} ورځې|Plan: {n} days
h_awake|ساتونکی ویښ دی|Guard is awake
h_care|پاملرنې ته اړتیا|Needs attention
h_safe|ګروپ خوندي دی|The group is safe
h_check|څو شیان وګوره|A few things to check
h_off|ساتنه بنده ده|Protection is off
h_today|نن {n} ځوروونکي پیغامونه ونیول شول|{n} unwanted messages caught today
h_level|د ساتنې کچه|Protection level
hr_t|د امرونو لارښود|Command guide
hr_s|ټول امرونه او کار یې|Every command and what it does
h_wait|ستا پرېکړې ته په تمه|Waiting for you
h_wait_n|{n} مورده په تمه دي|{n} waiting
h_none_wait|هېڅ شی ستا په تمه نه دی|Nothing is waiting for you
h_parts|برخې|Sections
h_locks_n|{n} قلفونه تړلي|{n} locks on
h_games_n|{n} لوبې|{n} games
h_stats_s|7 او 30 ورځې|7 and 30 days
h_sched|مهالوېش|Schedule
h_sched_n|{n} پیغامونه|{n} messages
h_days_n|{n} ورځې|{n} days
h_week|په 7 ورځو کې ځوروونکي|caught in 7 days
p_sub|یوه کچه وټاکه، یا هر قلف جلا تنظیم کړه|Pick a level, or set each lock yourself
p_shields|ډالونه|Shields
p_locks_on|له {m} څخه {n} تړلي|{n} of {m} on
p_all|نور تنظیمات|More settings
p_help|د دې برخې لارښود|Help for this part
q_sub|{n} مورده|{n} items
q_all|د ټولو {n} کسانو منل|Approve all {n}
m_find|نوم یا آیډي ولټوه|Search name or ID
m_sub|{n} کسان · {a} مدیران|{n} people · {a} admins
m_all|ټول|All
m_adm|مدیران|Admins
m_warned|خبرداری لرونکي|Warned
m_top|د اونۍ تر ټولو فعال|Most active this week
m_msgs|{n} پیغامونه|{n} messages
m_recent|وروستی فعالیت|Recently active
m_line|په 7 ورځو کې {n} پیغامونه · خبرداری {w}/{m}|{n} msgs in 7 days · warnings {w}/{m}
m_more|نور وښایه|Show more
m_vip|ځانګړی|VIP
m_card|د غړي کارت|Member card
m_m7|د 7 ورځو پیغامونه|Messages, 7 days
m_about|د دې غړي په اړه|About this member
m_last|وروستی پیغام|Last message
m_m30|په 30 ورځو کې پیغامونه|Messages in 30 days
m_viol30|په 30 ورځو کې سرغړونې|Violations in 30 days
m_acts|له دې غړي سره کار|Actions
m_next|تر «{t}» پورې|Until “{t}”
m_left|{n} نمرې پاتې|{n} points to go
m_state|حالت|Status
s_caught|څه ونیول شول|What was caught
g_sub|د ګروپ له غړو سره لوبې وکړه|Play with your group
g_now|همدا اوس|Right now
mo_sub|نور وسایل او تنظیمات|Other tools and settings
mo_sched|مهالوېش شوی پیغام|Scheduled messages
mo_active|{n} فعال|{n} active
mo_replies|اتومات ځواب|Auto replies
mo_replies_n|{n} ځوابونه|{n} replies
mo_welcome|ښه راغلاست|Welcome message
mo_on|روښانه|On
mo_off|بند|Off
mo_manage|مدیریت|Management
mo_admins|د مدیرانو ډله|Admin team
mo_admins_n|{n} مدیران|{n} admins
mo_app|اپلیکېشن|App
q_k_joins|غړیتوب|Joins
q_k_reports|راپور|Reports
q_k_vision|هایپر ویژن|Hyper Vision
q_k_cases|د خیانت ضد|Betrayal
lv_open|ډېر خلاص|Freer
lv_normal|زموږ وړاندیز|Our pick
lv_calm|ډېر سخت|Stricter
p_warns|{n} خبرداری|{n} warnings
p_people|{n} کسان|{n} people
p_empty|تش|Empty
j_tabchi|د تبچي ضد|Anti-spam-account
j_new|نوی غړی|New members
j_ad|د ګروپ اعلان|Group ad
t_groups|ګروپونه|Groups
t_chats|چټونه|Chats
t_staff|ستاد|Staff
t_me|زه|Me
g_sum|لنډیز|Summary
g_adm|اډمینان|Admins
g_quick|بیړنی کار|Quick actions
g_find|د ګروپ لټون|Find a group
hello_n|سلام {n}|Hello {n}
w_all|په ټولو ګروپونو کې|In all groups
w_susp|شکمن|Suspicious
w_safe|خوندي|Safe
w_n|{n} په تمه|{n} waiting
q_all_set|ټول تنظیمات|All settings
q_renew|د ګډون نوي کول|Renew plan
mo_tools|د ګروپ وسایل|Group tools
a_manual_n|{n} لاسي اډمینان لرې|{n} hand-made admins
a_manual_1|دا اډمین لاسي دی|This admin is hand-made
a_manual_s|بوټ یې نه شي لرې کولی|The bot cannot remove them
a_make_safe|خوندي یې کړه|Make safe
a_count|{n} اډمینان|{n} admins
a_live|ژوندی|Live
a_all_r|ټول واکونه|All rights
a_idle|نن یې څه نه دي کړي|Nothing today
a_today|نن: {t}|Today: {t}
a_ban_n|{n} بن|{n} bans
a_mute_n|{n} چوپتیا|{n} mutes
a_rules|کوم کار اډمین لرې کوي|What removes an admin
a_rules_s|د هر کار لپاره: هېڅ، خبرداری یا لرې کول|For each act: ignore, warn or remove
a_rights|واکونه|Rights
a_in_tg|په ټلیګرام کې|In Telegram
a_in_bot|په بوټ کې|In the bot
a_tg_now|سمدستي ثبتېږي|Saved at once
a_bot_lacks|بوټ پخپله دا واک نه لري|The bot itself lacks this right
a_his|د هغه کارونه|His actions
a_senior_s|ټول واکونه، پرته له مالک|Every right except the owner's
a_owner_all|د ګروپ مالک ټول واکونه لري او نه بدلېږي.|The owner has every right; it cannot be changed.
a_safe_t|خوندي اډمین|Safe admin
a_auto|پیل|Start
a_auto_on|روښانه دی: نور {n} دقیقې|On for {n} more minutes
a_auto_s|اوس یې په ټلیګرام کې لرې کړه؛ بوټ یې سملاسي له هماغو حقونو سره بیا اډمین کوي|Now remove them in Telegram; the bot appoints them again at once with the same rights
a_auto_off|بند کړه|Switch off
a_s0|د پیل تڼۍ کېکاږه|Tap Start
a_s0s|یو ساعت روښانه پاتې کېږي|Stays on for one hour
a_s1|په ټلیګرام کې یې له اډمینۍ لرې کړه|Remove him as admin in Telegram
a_s1s|د ګروپ مدیران ← نوم ← لرې کول|Administrators → his name → dismiss
a_s2|بوټ یې سملاسي بیا اډمین کوي|The bot makes him admin again at once
a_s2s|له هماغو حقونو او لقب سره، پرته له «اډمین زیاتول»|Same rights and title, except “add admins”
a_s3|بشپړ|Done
a_s3s|له دې وروسته که خیانت وکړي، بوټ یې پخپله لرې کوي|From now on the bot removes him if he betrays
a_manual_list|لاسي اډمینان|Hand-made admins
a_all_safe|ټول اډمینان خوندي دي|Every admin is safe
pp_t|د بوټ کاروونکي|People of the bot
pp_s|هر چا چې بوټ پیل یا اپ خلاص کړی|Everyone who started the bot or opened the app
pp_total|ټول|All
pp_day|نن فعال|Active today
pp_new|نن نوي|New today
pp_new1|نوی|New
pp_start|پیل|Started
pp_app|مینی اپ|App
e_bot_lacks|بوټ پخپله دا واک نه لري|The bot itself lacks this right
e_bot_no_promote|بوټ د «اډمین زیاتولو» واک نه لري|The bot may not add admins
e_tg_refused|ټلیګرام ونه منله|Telegram refused
"""

_LAB = """
بن و اخراج دسته‌جمعی|ډله‌ییز بن او ایستل|Mass ban and kick
سکوت دسته‌جمعی|ډله‌ییز چوپول|Mass mute
پاک کردن دسته‌جمعی با ربات|د بوټ په مرسته ډله‌ییز پاکول|Mass deleting through the bot
ادمین کردن کسی|بل څوک اډمین کول|Naming an admin
برداشتن ادمین دیگر|بل اډمین لرې کول|Removing another admin
تغییر نام یا عکس گروپ|د ګروپ نوم یا انځور بدلول|Changing the group's name or picture
گرفتن حق‌های ربات|د بوټ حقونه اخیستل|Taking rights from the bot
بی‌خیال|هېڅ|Ignore
هشدار|خبرداری|Warn
عزل|لرې کول|Remove
300 پیام در 10 دقیقه با دستور ربات|په 10 دقیقو کې 300 پیغامونه د بوټ په امر|300 messages in 10 minutes by bot command
ادمینی که خودش کسی را ادمین کند|هغه اډمین چې پخپله څوک اډمین کړي|An admin who appoints someone himself
ربات را از ادمینی بردارد یا حقش را بگیرد|بوټ له اډمینۍ لرې کړي یا یې حق واخلي|Demotes the bot or takes a right from it
دستور|امر|Commands
متن|متن|Plain text
پیام طولانی|اوږد پیغام|Long messages
ویدیو مسیج|ویډیو پیغام|Video messages
استیکر متحرک|خوځنده سټیکر|Animated stickers
پاکسازی|پاکول|Cleaning
سرگرمی|ساعتیري|Fun
حالت سریع|چټک حالت|Quick setup
پیش‌تنظیم|چمتو تنظیم|Preset
همهٔ قفل‌ها و محافظت‌ها را یک‌جا تنظیم می‌کند|ټول قلفونه او ساتنې په یو ځل تنظیموي|Sets all locks and protections at once
آرام|آرام|Calm
معمولی|عادي|Normal
باز|خلاص|Open
ضد پورن|د پورن ضد|Anti-porn
عکس، ویدیو، گیف، استیکر، متن و لینک|انځور، ویډیو، ګیف، سټیکر، متن او لینک|Photos, videos, GIFs, stickers, text and links
حساسیت|حساسیت|Sensitivity
ملایم|نرم|Mild
سخت‌گیر|سخت|Strict
مجازات|سزا|Punishment
پاک|پاک|Delete
اخطار|خبرداری|Warn
سکوت|چوپتیا|Mute
بن|بن|Ban
فیلتر متن پورن|د پورن متن فلټر|Porn text filter
ضد خشونت و خون|د تاوتریخوالي او وینې ضد|Anti-violence and gore
بررسی کانال لینک‌ها|د لینک چینلونو کتنه|Check linked channels
لینک کانال پورن پاک می‌شود، حتی وقتی لینک آزاد است|د پورن چینل لینک پاکېږي، حتی که لینک خلاص وي|Links to porn channels are removed even when links are allowed
هایپر ویژن|هایپر ویژن|Hyper Vision
خون، خشونت، مواد، اسلحه و… در عکس، ویدیو، گیف و استیکر — روی خود سرور. «پاک+مجازات» = همان مجازات ضد پورن|وینه، تاوتریخوالی، مخدره توکي، وسله او… په انځور، ویډیو، ګیف او سټیکر کې — پر خپل سرور. «پاک+سزا» = د پورن ضد هماغه سزا|Blood, violence, drugs, weapons and more in photos, videos, GIFs and stickers — on our own server. “Delete+punish” uses the anti-porn punishment
خون و جسد|وینه او مړي|Blood and bodies
بررسی|کتنه|Review
پاک+مجازات|پاک+سزا|Delete+punish
خاموش|بند|Off
روشن|فعال|On
خشونت و نزاع|تاوتریخوالی او جګړه|Violence and fights
خشونت|تاوتریخوالی|Violence
مواد مخدر|مخدره توکي|Drugs
چرس، تریاک، هیروئین، شیشه، سرنگ — نه سیگار و چلم|چرس، تریاک، هیرویین، شیشه، ستن — سګرټ او چیلم نه|Hashish, opium, heroin, meth, syringes — not cigarettes or hookah
خشونت علیه کودک|د ماشوم پر وړاندې تاوتریخوالی|Violence against children
محتوای جنسی کودک|د ماشوم جنسي محتوا|Child sexual content
محتوای جنسی کودک همیشه پاک و بن می‌شود، با هشدار به مالک|د ماشوم جنسي محتوا تل پاک او بنېږي، مالک ته خبرتیا ځي|Child sexual content is always deleted and banned, with an alert to the owner
آزار حیوان|د څارویو ځورول|Animal cruelty
زدن و شکنجهٔ حیوان، سگ‌جنگی؛ نه قربانی و شکار|د حیوان وهل او شکنجه، سپي‌جنګي؛ نه قرباني او ښکار|Beating and torturing animals, dog fights; not slaughter or hunting
تفنگ، تفنگچه، مرمی. گروپ‌های شکار و نظامی: «بررسی» یا «خاموش»|ټوپک، تمانچه، مرمۍ. د ښکار او نظامي ګروپونه: «کتنه» یا «بند»|Rifles, pistols, ammunition. Hunting and military groups: “Review” or “Off”
بن پله‌ای|ګام په ګام بن|Step by step ban
خون، خشونت و آزار در 7 روز: بار 1 پاک، بار 2 سکوت 1 روز، بار 3 بن|وینه، تاوتریخوالی او ځورول په 7 ورځو کې: 1 ځل پاک، 2 ځل 1 ورځ چوپتیا، 3 ځل بن|Blood, violence and cruelty within 7 days: 1st removed, 2nd silent for 1 day, 3rd banned
اول «بررسی» بماند تا دقتش روی گروپ تو معلوم شود|لومړی دې «کتنه» وي چې ستا په ګروپ کې یې دقت څرګند شي|Keep it on “Review” first to see how accurate it is in your group
اسلحه|وسله|Weapons
گروپ‌های شکار و نظامی: «بررسی» یا «خاموش»|د ښکار او نظامي ګروپونه: «کتنه» یا «بند»|Hunting and military groups: “Review” or “Off”
نماد نفرت و تروریستی|د کرکې او ترهګرۍ نښې|Hate and terror symbols
نماد نفرت|د کرکې نښه|Hate symbols
صلیب شکسته، پرچم داعش، KKK|سواستیکا، د داعش بیرغ، KKK|Swastika, ISIS flag, KKK
خودآزاری|ځان ځورونه|Self-harm
بی‌سروصدا پاک می‌شود|بې غږه پاکېږي|Removed quietly
کارنامهٔ 7 روز|د 7 ورځو کارنامه|7-day record
ادمین‌ها و خیانت|اډمینان او خیانت|Admins and betrayal
ضد خیانت|د خیانت ضد|Anti-betrayal
اخراج یا سکوت دسته‌جمعی: اول هشدار به مالک، بعد عزل|ډله‌ییز ایستل یا چوپتیا: لومړی مالک ته خبرتیا، بیا لرې کول|Mass kicks or mutes: first an alert to the owner, then demotion
حد هشدار|د خبرتیا حد|Alert limit
نفر در 1 دقیقه|کسان په 1 دقیقه کې|people in 1 minute
حد عزل|د لرې کولو حد|Demotion limit
نفر در 3 دقیقه|کسان په 3 دقیقو کې|people in 3 minutes
قفل نام و عکس گروپ|د ګروپ د نوم او انځور قلف|Lock group name and photo
ادمینی عوض کند، ربات خودش از پشتیبان برمی‌گرداند|که اډمین یې بدل کړي، بوټ یې پخپله له بک‌اپه بېرته راوړي|If an admin changes them, the bot restores them from the backup
ادمین‌های گروپ|د ګروپ اډمینان|Group admins
پشتیبان گروپ|د ګروپ بک‌اپ|Group backup
نام، عکس، اجازه‌ها، ادمین‌ها، سنجاق — هر روز خودکار|نوم، انځور، اجازې، اډمینان، ټومبل شوي — هره ورځ پخپله|Name, photo, permissions, admins, pin — automatic every day
ورود اعضا|د غړو ننوتل|New members
ورود با تأیید|په تایید ننوتل|Join approval
لینک گروپ درخواستی می‌شود|د ګروپ لینک په غوښتنه کېږي|The group link becomes request-only
کپچا|کپچا|Captcha
دستی|لاسي|Manual
کپچای ورود|د ننوتلو کپچا|Join captcha
در خود گروپ، بعد از ورود|په خپله ګروپ کې، له ننوتلو وروسته|In the group, after joining
ضد حمله|د برید ضد|Anti-raid
ورود دسته‌جمعی → قفل 10 دقیقه|ډله‌ییز ننوتل ← 10 دقیقې قلف|Mass joins → locked for 10 minutes
سپر مشترک|ګډ ډال|Shared shield
گرفته‌شده در گروپ‌های دیگر → خبر به مالک|په نورو ګروپونو کې نیول شوی ← مالک ته خبر|Caught in other groups → owner is told
ضد تبچی|د تبچي ضد|Anti-spam-bot
شیوهٔ ضد تبچی|د تبچي ضد طریقه|Spam-bot action
خودکار|پخپله|Automatic
فقط گزارش|یوازې راپور|Report only
پایگاه جهانی اسپمرها|د سپمرانو نړیواله ډیټابېس|Global spammer database
ورودی‌ها با پایگاه LolsBot چک می‌شوند؛ اسپمرِ شناخته‌شده همان دمِ در بن می‌شود|نوي غړي د LolsBot په ډیټابېس کې کتل کېږي؛ پېژندل شوی سپمر سمدستي بنېږي|New members are checked against LolsBot; known spammers are banned at the door
ورود از پوشهٔ مشترک|له ګډې پوښې ننوتل|Joins from a shared folder
تبچی‌ها با پوشهٔ چت یک‌جا وارد ده‌ها گروپ می‌شوند؛ امتیاز مشکوک می‌گیرند|تبچي د چټ پوښې له لارې په یو ځل لسګونو ګروپونو ته ننوځي؛ شکمنې نمرې اخلي|Spam bots join dozens of groups at once through chat folders; they get suspicion points
ربات فقط با ادمین|بوټ یوازې د اډمین له خوا|Bots only by admins
رباتی که عضو عادی اضافه کند حذف می‌شود|هغه بوټ چې عادي غړی یې زیات کړي لرې کېږي|Bots added by regular members are removed
لینک رفرال ربات|د بوټ رېفرل لینک|Bot referral links
t.me/…bot?start=… پاک + 10 دقیقه سکوت|t.me/…bot?start=… پاک + 10 دقیقې چوپتیا|t.me/…bot?start=… deleted + 10-minute mute
اسپم ایموجی سفارشی|د ځانګړو ایموجیو سپم|Custom emoji spam
10 ایموجی سفارشی و بیشتر در یک پیام پاک می‌شود|په یو پیغام کې 10 یا ډېر ځانګړي ایموجي پاکېږي|Messages with 10 or more custom emoji are deleted
تبلیغ روی عکس|پر انځور اعلان|Ads on images
متنِ نوشته‌شده روی عکس خوانده می‌شود؛ تبلیغِ تصویریِ تازه‌وارد مثل تبلیغ متنی امتیاز می‌گیرد|پر انځور لیکل شوی متن لوستل کېږي؛ د نوي غړي انځوریز اعلان د متني اعلان په شان نمرې اخلي|Text on images is read; a newcomer's image ad scores like a text ad
لیست سیاه|تور لېست|Blacklist
دورهٔ تازه‌وارد|د نوي غړي دوره|Newcomer period
6 ساعت|6 ساعته|6 hours
24 ساعت|24 ساعته|24 hours
3 روز|3 ورځې|3 days
تازه‌وارد: لینک بسته|نوی غړی: لینک بند|Newcomers: no links
تازه‌وارد: فوروارد بسته|نوی غړی: فوروارډ بند|Newcomers: no forwards
تازه‌وارد: رسانه بسته|نوی غړی: رسنۍ بندې|Newcomers: no media
خوش‌آمد|ښه‌راغلاست|Welcome
متن خوش‌آمد|د ښه‌راغلاست متن|Welcome text
{name} و {group} جای نام می‌نشینند|{name} او {group} د نوم پر ځای راځي|{name} and {group} are replaced by the names
عکس و آزمایش خوش‌آمد|د ښه‌راغلاست انځور او ازموینه|Welcome photo and test
عکس: در گروپ روی عکس ریپلای کن و بنویس «تنظیم عکس خوش‌آمد»|انځور: په ګروپ کې انځور ته ځواب ورکړه او ولیکه «تنظیم عکس خوش‌آمد»|Photo: reply to a photo in the group and write «تنظیم عکس خوش‌آمد»
پیام زمان‌بندی‌شده|مهالویش شوی پیغام|Scheduled messages
هر روز سر همان ساعت به وقت شهر گروپ؛ تا 5 پیام|هره ورځ په هماغه وخت، د ګروپ د ښار په وخت؛ تر 5 پیغامونو|Every day at the same time in the group's city; up to 5 messages
متن تبلیغ گروپ|د ګروپ د اعلان متن|Group ad text
با دستور «تبلیغ» نشان داده می‌شود|د «تبلیغ» په امر ښودل کېږي|Shown by the command «تبلیغ»
ضد اسپم و قفل‌ها|د سپم ضد او قلفونه|Anti-spam and locks
ضد فلود|د فلوډ ضد|Anti-flood
پیام|پیغام|messages
در چند ثانیه|په څو ثانیو کې|Within
ثانیه|ثانیې|seconds
ضد فحش|د ښکنځلو ضد|Anti-swearing
ضد مواد|د مخدره توکو ضد|Anti-drugs
قفل‌ها|قلفونه|Locks
هر قفل 5 حالت: آزاد، پاک، اخطار، سکوت، بن|هر قلف 5 حالتونه: خلاص، پاک، خبرداری، چوپتیا، بن|Each lock has 5 modes: allow, delete, warn, mute, ban
کلمه‌های ممنوع|منع شوې کلمې|Banned words
با ویرگول جدا کن|په کامه یې بېل کړه|Separate with commas
اخطار و مجازات|خبرداری او سزا|Warnings and punishment
سقف اخطار|د خبرداري حد|Warning limit
در سقف|کله چې حد پوره شي|At the limit
فقط پاک|یوازې پاک|Delete only
مدت سکوت|د چوپتیا موده|Mute duration
ساعت|ساعته|hours
حالت‌ها|حالتونه|Modes
حالت شبانه|د شپې حالت|Night mode
پیام اعضای عادی پاک می‌شود|د عادي غړو پیغامونه پاکېږي|Messages of regular members are deleted
از ساعت|له بجې|From
وقت شهر گروپ|د ګروپ د ښار وخت|group city time
تا ساعت|تر بجې|Until
بازی و امتیاز|لوبې او نمرې|Games and points
سرگرمی و بازی‌ها|ساتېري او لوبې|Fun and games
بازی روز|د ورځې لوبه|Daily game
هر شب سر همان ساعت یک «حدس کلمه» شروع می‌شود|هره شپه په هماغه وخت د کلمې د اټکل لوبه پیلېږي|A word-guessing game starts every night at that hour
امتیاز فعالیت|د فعالیت نمرې|Activity points
«رتبه» و «برترین‌ها»|«رتبه» او «برترین‌ها»|«رتبه» and «برترین‌ها»
رای‌گیری بن|د بن رایه اخیستل|Ban vote
اعضا با «رای بن» روی پیام کسی رای می‌دهند|غړي د یو چا پر پیغام په «رای بن» رایه ورکوي|Members vote by replying «رای بن» to someone's message
رای لازم برای بن|د بن لپاره اړینې رایې|Votes needed to ban
گزارش خودکار آمار|د شمېرو پخپله راپور|Automatic stats report
جمعه‌ها 20:00 و اول هر ماه|جمعه 20:00 او د هرې میاشتې لومړۍ|Fridays 20:00 and the 1st of each month
در گروپ|په ګروپ کې|In the group
پیوی مالک|د مالک شخصي چټ|Owner's chat
پاسخ خودکار|پخپله ځواب|Auto replies
پاسخ‌ها|ځوابونه|Replies
کلمه و جواب؛ چند جواب را با / جدا کن (تصادفی)|کلمه او ځواب؛ څو ځوابونه په / بېل کړه (تصادفي)|Word and answer; separate several answers with / (random)
لیست سکوت و بن|د چوپتیا او بن لېست|Muted and banned
لیست سکوت|د چوپتیا لېست|Muted members
فقط سکوت‌هایی که واخان زده|یوازې هغه چوپتیاوې چې واخان کړې|Only mutes made by Wakhan
لیست بن|د بن لېست|Banned members
گزارش و لاگ|راپور او لاګ|Reports and log
گزارش‌های اعضا|د غړو راپورونه|Member reports
پیوی مدیران|د مدیرانو شخصي چټ|Admins' chats
کانال لاگ|د لاګ چینل|Log channel
زبان و شهر|ژبه او ښار|Language and city
زبان ربات در این گروپ|په دې ګروپ کې د بوټ ژبه|Bot language in this group
دری|دري|Dari
پشتو|پښتو|Pashto
شهرِ ساعت|د وخت ښار|Clock city
آزاد|خلاص|Allow
وصل نیست|نه دی نښتی|Not connected
لینک|لینک|Links
فوروارد|فوروارډ|Forwards
تگ|ټګ|Mentions
ربات|بوټ|Bots
هشتگ|هشټګ|Hashtags
اینلاین|انلاین|Inline
کیبورد شیشه‌ای|شیشه‌یي تڼۍ|Buttons
انگلیسی|انګلیسي|English
ایموجی|ایموجي|Emoji
ویرایش|سمون|Edits
اسپم|سپم|Spam
بازی|لوبې|Games
عکس|انځور|Photos
فیلم|ویډیو|Videos
گیف|ګیف|GIFs
استیکر|سټیکر|Stickers
ویس|غږ|Voice
آهنگ|سندره|Music
فایل|فایل|Files
مخاطب و مکان|اړیکه او ځای|Contact and location
نظرسنجی|رایپوښتنه|Polls
ورود و خروج|ننوتل او وتل|Joins and leaves
کابل|کابل|Kabul
تهران|تهران|Tehran
دوشنبه|دوشنبه|Dushanbe
استانبول|استانبول|Istanbul
برلین|برلین|Berlin
دبی|دوبۍ|Dubai
لندن|لندن|London
تورنتو|تورنټو|Toronto
مدیریت|مدیریت|Management
محافظت|ساتنه|Protection
تنظیمات|تنظیمات|Settings
ورود|ننوتل|Joins
خروج|وتل|Leaves
خالص|خالص|Net
پاک‌شده|پاک شوي|Removed
واخان ادمین نیست|واخان اډمین نه دی|Wakhan is not an admin
هیچ محافظتی کار نمی‌کند؛ در تلگرام ربات را ادمین کن|هېڅ ساتنه کار نه کوي؛ په ټیلیګرام کې بوټ اډمین کړه|No protection works; make the bot an admin in Telegram
حق‌های ربات کامل است|د بوټ حقونه بشپړ دي|The bot has all its rights
در تلگرام: ادمین‌ها ← واخان ← حق‌ها|په ټیلیګرام کې: اډمینان ← واخان ← حقونه|In Telegram: Administrators → Wakhan → rights
حذف پیام|پیغام پاکول|Delete messages
بن و سکوت|بن او چوپتیا|Ban users
دعوت با لینک|په لینک بلنه|Invite via link
سنجاق|ټومبل|Pin messages
افزودن ادمین|اډمین زیاتول|Add admins
همهٔ ادمین‌ها امن‌اند|ټول اډمینان خوندي دي|All admins are safe
# ادمین دستی|# لاسي اډمینان|# manual admins
ربات نمی‌تواند هنگام خیانت عزلشان کند؛ از تلگرام ادمینی‌شان را بردار تا «ادمین امن کن» بیاید|بوټ یې د خیانت پر مهال نه شي لرې کولی؛ په ټیلیګرام کې یې اډمیني واخله چې «ادمین امن کن» راشي|The bot cannot demote them during a betrayal; remove their admin role in Telegram so «ادمین امن کن» appears
اشتراک فعال · # روز|ګډون فعال · # ورځې|Plan active · # days
اشتراک تمام شده|ګډون پای ته رسېدلی|Plan expired
زودتر تمدید کن تا محافظت قطع نشود|ژر یې نوی کړه چې ساتنه پرې نه شي|Renew soon so protection does not stop
ضد پورن روشن|د پورن ضد فعال|Anti-porn on
ضد پورن خاموش است|د پورن ضد بند دی|Anti-porn is off
ضد خیانت روشن|د خیانت ضد فعال|Anti-betrayal on
ضد خیانت خاموش است|د خیانت ضد بند دی|Anti-betrayal is off
کانال لاگ وصل است|د لاګ چینل نښتی دی|Log channel connected
کانال لاگ وصل نیست|د لاګ چینل نه دی نښتی|Log channel not connected
کارهای ربات و مدیران جایی ثبت نمی‌شود|د بوټ او مدیرانو کارونه چېرته نه ثبتېږي|Actions of the bot and admins are not recorded anywhere
پشتیبان گروپ تازه است|د ګروپ بک‌اپ نوی دی|Group backup is fresh
پشتیبان گروپ نیست|د ګروپ بک‌اپ نشته|No group backup
پشتیبان کهنه است|بک‌اپ زوړ دی|The backup is old
نام، عکس، ادمین‌ها و سنجاق را نگه می‌دارد|نوم، انځور، اډمینان او ټومبل شوي ساتي|Keeps the name, photo, admins and pin
ورود کنترل می‌شود|ننوتل کنټرولېږي|Joining is controlled
ورود بدون کپچا و بدون تأیید|بې کپچا او بې تاییده ننوتل|Joining without captcha or approval
امروز|نن|Today
دیروز|پرون|Yesterday
"""


def _load():
    ui = {"ps": {}, "en": {}}
    lab = {"ps": {}, "en": {}}
    for line in _UI.strip().split("\n"):
        k, rest = line.split("|", 1)
        if k == "rp_ans":                       # the only text that shows the separator itself
            ui["ps"][k] = "ځواب — څو ځوابونه په | بېل کړه"
            ui["en"][k] = "Answer — separate several with |"
            continue
        ui["ps"][k], ui["en"][k] = rest.split("|")
    for line in _LAB.strip().split("\n"):
        fa, ps, en = line.split("|")
        if fa.startswith("کلمه و جواب؛"):
            fa, ps, en = (x.replace(" / ", " | ") for x in (fa, ps, en))
        lab["ps"][_key(fa)], lab["en"][_key(fa)] = ps, en
    return ui, lab


_NUM = re.compile(r"\d[\d:]*")


def _key(text):
    return _NUM.sub("#", text.strip())


UI, LAB = _load()


def label(text, lang):
    """fixed wording of a label, or None. Numbers are matched by pattern and put back in the same order."""
    d = LAB.get(lang)
    if d is None:
        return None
    out = d.get(_key(text))
    if out is None:
        return None
    nums = iter(_NUM.findall(text))
    return re.sub("#", lambda m: next(nums, "#"), out) if "#" in out else out
