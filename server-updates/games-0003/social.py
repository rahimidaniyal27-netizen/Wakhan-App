"""Lobby/match chat (text only) and signed invite-link tokens. No wallet access."""
import base64,hashlib,hmac,re,secrets,unicodedata
from .common import require

TEXT_MAX=300
EMOJI_MAX=16
KINDS=('text','emoji','dice')
HISTORY=300            # rows kept per match
_BASE=r'[<>]|[\x00-\x08\x0b-\x1f\x7f-\x9f]|[%s]'%(chr(0x202a)+'-'+chr(0x202e)+chr(0x2066)+'-'+chr(0x2069)+chr(0xfeff)+chr(0x200e)+chr(0x200f)+chr(0x61c)+chr(0x200b)+chr(0x2800))
_BAD=re.compile(_BASE+'|'+chr(0x200d))      # text: ZWNJ (U+200C) stays for Persian; LRM RLM ALM ZWSP ZWJ and the blank braille U+2800 are blocked
_BAD_EMOJI=re.compile(_BASE)             # emoji may contain ZWJ sequences
EMOJI=((0x1F000,0x1FAFF),(0x2190,0x21FF),(0x2300,0x23FF),(0x25A0,0x25FF),(0x2600,0x27BF),(0x2900,0x297F),(0x2B00,0x2BFF),(0xA9,0xA9),(0xAE,0xAE),(0x203C,0x203C),(0x2049,0x2049),(0x2122,0x2122),(0x2139,0x2139),(0x3030,0x3030),(0x303D,0x303D),(0x3297,0x3299),(0x200D,0x200D),(0xFE0F,0xFE0F),(0x20E3,0x20E3),(0xE0020,0xE007F))
def is_emoji(text):return bool(text) and all(any(a<=ord(c)<=b for a,b in EMOJI) for c in text) and any(ord(c) not in (0x200D,0xFE0F,0x20E3) and not 0x1F3FB<=ord(c)<=0x1F3FF for c in text)

def clean_text(value,kind='text'):
    """Plain text only: no HTML characters, no control or bidi-override characters; max 300 (emoji: 16) characters."""
    require(isinstance(value,str),'bad_text')
    value=unicodedata.normalize('NFC',value);value=re.sub(r'[\r\n\t ]+',' ',value).strip()
    require(0<len(value)<=(EMOJI_MAX if kind=='emoji' else TEXT_MAX),'bad_text')
    if kind!='emoji':require(not _BAD.search(value),'bad_text')
    if kind=='emoji':require(is_emoji(value) and not _BAD_EMOJI.search(value),'bad_text')
    return value

def secret(db):
    db.execute('CREATE TABLE IF NOT EXISTS wkg_keys(k TEXT PRIMARY KEY,v TEXT NOT NULL)')
    r=db.execute("SELECT v FROM wkg_keys WHERE k='link'").fetchone()
    if r:return bytes.fromhex(r[0])
    db.execute("INSERT OR IGNORE INTO wkg_keys VALUES('link',?)",(secrets.token_hex(32),));db.commit()
    return bytes.fromhex(db.execute("SELECT v FROM wkg_keys WHERE k='link'").fetchone()[0])

def _mac(key,body):return hmac.new(key,b'wkg-link1'+body,hashlib.sha256).digest()[:10]

def make_token(key,mid,expires):
    """40 url-safe characters: match id (16 bytes) + expiry (4 bytes) + 10-byte HMAC-SHA256 tag"""
    body=bytes.fromhex(mid)+int(expires).to_bytes(4,'big');return base64.urlsafe_b64encode(body+_mac(key,body)).decode().rstrip('=')

def read_token(key,token,now):
    """returns the match id, or raises link_invalid (shape/signature) / link_expired"""
    require(isinstance(token,str) and re.fullmatch(r'[A-Za-z0-9_-]{40}',token),'link_invalid')
    try:raw=base64.urlsafe_b64decode(token+'==')
    except ValueError:require(False,'link_invalid')
    require(len(raw)==30,'link_invalid');body,tag=raw[:20],raw[20:]
    require(hmac.compare_digest(tag,_mac(key,body)),'link_invalid');require(int.from_bytes(body[16:],'big')>now,'link_expired')
    return body[:16].hex()
