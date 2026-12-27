"""Wording fixes in the translation files: one name («اتاق») for rooms, «All» for filters. Run inside the project folder."""
import json,pathlib
WORDS={
 "en": {
  "همه": "All"
 },
 "fa": {
  "گزارش این دنج": "گزارش این اتاق",
  "دنج، جایگاه‌ها و پس‌زمینه": "اتاق، جایگاه‌ها و پس‌زمینه",
  "پخش فیلم و موسیقی در دنج": "پخش فلم و موسیقی در اتاق",
  "وقتی صدای دنج وصل نمی‌شود": "وقتی صدای اتاق وصل نمی‌شود",
  "این بررسی به میکروفون دسترسی ندارد. برای تأیید صدا باید با یک نفر در دنج صحبت کنی.": "این بررسی به میکروفون دسترسی ندارد. برای تأیید صدا باید با یک نفر در اتاق صحبت کنید.",
  "روش اتصال عوض شد؛ اگر در دنج باشی صدا دوباره وصل می‌شود.": "روش اتصال عوض شد؛ اگر در اتاق باشید، صدا دوباره وصل می‌شود."
 },
 "ps": {
  "د دې دنج راپور": "د دې کوټې راپور"
 }
}
for lang,words in WORDS.items():
    p=pathlib.Path(f'public/i18n/{lang}.json');d=json.loads(p.read_text())
    d['d'].update(words);p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')))
