import json, os
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse
import requests

# All credentials must be supplied as deployment environment variables.
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
REDIS_URL = os.environ.get("UPSTASH_REDIS_REST_URL", "").rstrip("/")
REDIS_TOKEN = os.environ.get("UPSTASH_REDIS_REST_TOKEN", "")
CRON_SECRET = os.environ.get("CRON_SECRET", "")
OWNER_ID = str(os.environ.get("OWNER_ID", "8665018437"))
API = f"https://api.telegram.org/bot{BOT_TOKEN}" if BOT_TOKEN else ""

def redis(cmd):
    if not REDIS_URL or not REDIS_TOKEN:
        raise RuntimeError("Missing Upstash environment variables")
    r = requests.post(REDIS_URL, headers={"Authorization": f"Bearer {REDIS_TOKEN}"},
                      json=cmd, timeout=15)
    r.raise_for_status()
    data = r.json()
    if data.get("error"): raise RuntimeError(data["error"])
    return data.get("result")

def get(key): return redis(["GET", key])
def setv(key, value, nx=False):
    cmd = ["SET", key, str(value)]
    if nx: cmd.append("NX")
    return redis(cmd)
def inc(key, n=1):
    return redis(["INCRBY", key, n])

def tg(method, payload=None):
    if not API: raise RuntimeError("BOT_TOKEN is missing")
    r = requests.post(f"{API}/{method}", json=payload or {}, timeout=20)
    r.raise_for_status()
    data = r.json()
    if not data.get("ok"): raise RuntimeError(data.get("description", "Telegram API error"))
    return data["result"]

def send(chat, text, kb=None):
    p = {"chat_id": chat, "text": text}
    if kb is not None: p["reply_markup"] = kb
    return tg("sendMessage", p)

def edit(chat, mid, text, kb=None):
    # Replace the current menu message and remove its old buttons by default.
    payload = {"chat_id": chat, "message_id": mid, "text": text}
    if kb is not None:
        payload["reply_markup"] = kb
    else:
        payload["reply_markup"] = {"inline_keyboard": []}
    return tg("editMessageText", payload)

def owner(uid): return str(uid) == OWNER_ID
def userkey(uid): return f"user:{uid}"
def creditkey(uid): return f"credits:{uid}"

def home():
    return {"inline_keyboard":[
        [{"text":"𝙷𝙾𝙻𝙾𝙶𝚁𝙰𝙼","callback_data":"menu:holo"}],
        [{"text":"𝙲𝚁𝙴𝙳𝙸𝚃𝚂","callback_data":"menu:credits"}]]}

def colours():
    return {"inline_keyboard":[
        [{"text":"🔴 ℝ𝔼𝔻","callback_data":"colour:red"}],
        [{"text":"🟢 𝔾ℝ𝔼𝔼ℕ","callback_data":"colour:green"}],
        [{"text":"🔵 𝔹𝕃𝕌𝔼","callback_data":"colour:blue"}],
        [{"text":"🟡 𝕐𝔼𝕃𝕃𝕆𝕎","callback_data":"colour:yellow"}],
        [{"text":"⬅️ BACK","callback_data":"menu:home"}]]}

def filemenu(colour):
    return {"inline_keyboard":[
        [{"text":"𝔽𝔽 𝕄𝔸𝕏👿","callback_data":f"file:{colour}:ffmax"}],
        [{"text":"𝔽𝔽 𝕀ℕ𝔻𝕀𝔸 🇮🇳","callback_data":f"file:{colour}:ffindia"}],
        [{"text":"⬅️ BACK","callback_data":"menu:holo"}]]}

def creditmenu():
    return {"inline_keyboard":[
        [{"text":"𝚁𝙴𝙵𝙵𝙴𝚁","callback_data":"credits:refer"}],
        [{"text":"𝙱𝚄𝚈 𝙲𝚁𝙴𝙳𝙸𝚃","callback_data":"credits:buy"}],
        [{"text":"𝙼𝚈 𝙲𝚁𝙴𝙳𝙸𝚃𝚂","callback_data":"credits:mine"}],
        [{"text":"⬅️ BACK","callback_data":"menu:home"}]]}

def adminmenu():
    return {"inline_keyboard":[
        [{"text":"ADD CREDIT","callback_data":"adm:add"}],
        [{"text":"REMOVE CREDIT","callback_data":"adm:remove"}],
        [{"text":"USER STATS","callback_data":"adm:users"}],
        [{"text":"REFERRAL STATS","callback_data":"adm:refs"}],
        [{"text":"ADD FILE","callback_data":"adm:file"}],
        [{"text":"BROADCAST","callback_data":"adm:broadcast"}]]}

def admincolours():
    return {"inline_keyboard":[
        [{"text":"🔴 RED","callback_data":"admcolour:red"}],
        [{"text":"🟢 GREEN","callback_data":"admcolour:green"}],
        [{"text":"🔵 BLUE","callback_data":"admcolour:blue"}],
        [{"text":"🟡 YELLOW","callback_data":"admcolour:yellow"}]]}

def adminfiletypes(c):
    return {"inline_keyboard":[
        [{"text":f"/addfile{c}ffmax","callback_data":f"cmd:{c}:ffmax"}],
        [{"text":f"/addfile{c}ffindia","callback_data":f"cmd:{c}:ffindia"}]]}

def first_start(msg):
    uid = str(msg["from"]["id"])
    redis(["SADD", "bot:users", uid])
    user = msg["from"]
    new = setv(userkey(uid), json.dumps({"id":uid,"name":user.get("first_name",""),
                                         "username":user.get("username","")}), nx=True) == "OK"
    if new:
        setv(creditkey(uid), 10, nx=True)
        inc("stats:users", 1)
        bits = msg.get("text","").split(maxsplit=1)
        if len(bits) > 1 and bits[1].startswith("ref_"):
            ref = bits[1][4:]
            if ref.isdigit() and ref != uid and get(userkey(ref)):
                if setv(f"ref_by:{uid}", ref, nx=True) == "OK":
                    inc(creditkey(ref), 3)
                    inc("stats:referrals", 1)
                    send(ref, f"🎉 New referral! +3 credits. Balance: {get(creditkey(ref))}")
    send(
        msg["chat"]["id"],
        "Welcome to Niloy Bot! 👇\n\nIMPORTANT: Any file you receive from this bot will be automatically deleted after 5 minutes. Please save it before then.",
        home(),
    )

def broadcast_message(admin_chat, message):
    if not message.strip():
        send(admin_chat, "Broadcast message cannot be empty.")
        return
    users = redis(["SMEMBERS", "bot:users"]) or []
    sent = failed = 0
    for target in users:
        try:
            send(int(target), message)
            sent += 1
        except Exception:
            failed += 1
    send(admin_chat, f"📢 Broadcast finished.\nSent: {sent}\nFailed: {failed}\nTotal: {len(users)}")


def command(msg):
    chat = msg["chat"]["id"]; uid = str(msg["from"]["id"])
    text = msg.get("text","").strip(); parts = text.split()
    cmd = parts[0].split("@")[0].lower()
    if cmd == "/start": first_start(msg); return
    if cmd == "/admin":
        if not owner(uid): send(chat,"⛔ Access Denied")
        else: send(chat,"NILOY ADMIN PANEL",adminmenu())
        return
    if cmd == "/addfile":
        if not owner(uid): send(chat,"⛔ Access Denied")
        else: send(chat,"Choose a colour:",admincolours())
        return
    allowed = {"redffmax","redffindia","greenffmax","greenffindia",
               "blueffmax","blueffindia","yellowffmax","yellowffindia"}
    if cmd.startswith("/addfile") and cmd[8:] in allowed:
        if not owner(uid): send(chat,"⛔ Access Denied"); return
        suffix = cmd[8:]
        if suffix.endswith("ffindia"):
            colour, kind = suffix[:-7], "ffindia"
        elif suffix.endswith("ffmax"):
            colour, kind = suffix[:-5], "ffmax"
        else:
            send(chat, "Invalid upload command.")
            return
        setv(f"pending:{uid}", f"{colour}:{kind}")
        send(chat, f"Now send the file as a Telegram document for {colour.upper()} / {kind.upper()}. Use /cancelupload to cancel.")
        return
    if cmd == "/cancelupload" and owner(uid):
        redis(["DEL",f"pending:{uid}"]); send(chat,"Upload cancelled."); return
    if cmd in ("/addcredits","/removecredits"):
        if not owner(uid): send(chat,"⛔ Access Denied"); return
        if len(parts)!=3 or not parts[1].isdigit() or not parts[2].isdigit():
            send(chat,f"Usage: {cmd} USER_ID AMOUNT"); return
        target, amount = parts[1], int(parts[2])
        if not get(userkey(target)): send(chat,"User has not started this bot."); return
        current = int(get(creditkey(target)) or 0)
        updated = current + amount if cmd=="/addcredits" else max(0,current-amount)
        setv(creditkey(target),updated)
        send(chat,f"Updated {target}. New balance: {updated}")
        send(int(target),f"Your credit balance is now {updated}.")
        return
    if cmd == "/broadcast":
        if not owner(uid):
            send(chat, "⛔ Access Denied")
            return
        if len(parts) > 1:
            broadcast_message(chat, " ".join(parts[1:]))
        else:
            setv(f"broadcast:pending:{uid}", "1")
            send(chat, "Send the broadcast message now. Use /cancelbroadcast to cancel.")
        return
    if cmd == "/cancelbroadcast":
        if not owner(uid):
            send(chat, "⛔ Access Denied")
            return
        redis(["DEL", f"broadcast:pending:{uid}"])
        send(chat, "Broadcast cancelled.")
        return
    if owner(uid) and get(f"broadcast:pending:{uid}"):
        if text.startswith("/"):
            redis(["DEL", f"broadcast:pending:{uid}"])
            send(chat, "Broadcast cancelled because a command was received.")
            return
        redis(["DEL", f"broadcast:pending:{uid}"])
        broadcast_message(chat, text)
        return
    if cmd == "/help": send(chat,"Use /start to open the menu.")

def callback(q):
    data=q.get("data", ""); msg=q["message"]; chat=msg["chat"]["id"]; mid=msg["message_id"]
    uid=str(q["from"]["id"])
    tg("answerCallbackQuery", {"callback_query_id": q["id"]})

    # Main user menus: always edit this message instead of stacking new menus.
    if data == "menu:home":
        edit(
            chat, mid,
            "Welcome to Niloy Bot! 👇\n\nIMPORTANT: Any file you receive from this bot will be automatically deleted after 5 minutes. Please save it before then.",
            home(),
        )
    elif data == "menu:holo":
        edit(chat, mid, "Choose a colour:", colours())
    elif data == "menu:credits":
        edit(chat, mid, "Choose an option:", creditmenu())
    elif data.startswith("colour:"):
        c=data.split(":")[1]
        edit(chat, mid, f"{c.upper()} — choose:", filemenu(c))
    elif data.startswith("file:"):
        _, c, k=data.split(":")
        fid=get(f"file:{c}:{k}")
        if fid:
            reserve_script = """
            local balance = tonumber(redis.call('GET', KEYS[1]) or '0')
            if balance < 3 then return -1 end
            return redis.call('DECRBY', KEYS[1], 3)
            """
            remaining = redis(["EVAL", reserve_script, 1, creditkey(uid)])
            if remaining == -1:
                edit(chat, mid, "⛔ You need at least 3 credits to receive a file.")
                return
            try:
                delivered = tg("sendDocument", {"chat_id": chat, "document": fid})
            except Exception:
                redis(["INCRBY", creditkey(uid), 3])
                edit(chat, mid, "❌ File delivery failed. Your 3 credits have been refunded.")
                return
            delete_at = int(__import__("time").time()) + 300
            redis(["ZADD", "scheduled_file_deletions", delete_at,
                   json.dumps({"chat_id": chat, "message_id": delivered["message_id"]})])
            edit(chat, mid, f"✅ {c.upper()} / {k.upper()} file sent.\n3 credits deducted. Balance: {remaining}\n\nThis file will be automatically deleted in 5 minutes. Please save it before then.")
        else:
            edit(chat, mid, "File not uploaded yet. Please contact Admin.")
    # Credit actions replace the menu message too.
    elif data == "credits:refer":
        me=tg("getMe")
        edit(chat, mid, f"🎉 Your referral link:\nhttps://t.me/{me['username']}?start=ref_{uid}")
    elif data == "credits:buy":
        edit(chat, mid, "To buy credits, contact Admin:", {
            "inline_keyboard": [[{"text":"CONTACT ADMIN 🌈", "url":"https://t.me/H4XNILOYR"}]]
        })
    elif data == "credits:mine":
        edit(chat, mid, f"💳 YOUR CREDIT BALANCE\n\n{get(creditkey(uid)) or '0'} CREDITS")

    # Admin menus and actions use the same in-place navigation.
    elif data.startswith("adm") or data.startswith("cmd:"):
        if not owner(uid):
            edit(chat, mid, "⛔ Access Denied")
            return
        if data == "adm:file":
            edit(chat, mid, "Choose a colour:", admincolours())
        elif data.startswith("admcolour:"):
            c=data.split(":")[1]
            edit(chat, mid, f"Choose file type for {c.upper()}:", adminfiletypes(c))
        elif data.startswith("cmd:"):
            _, c, k=data.split(":")
            edit(chat, mid, f"Send this command, then upload the file:\n/addfile{c}{k}")
        elif data == "adm:add":
            edit(chat, mid, "Use: /addcredits USER_ID AMOUNT")
        elif data == "adm:remove":
            edit(chat, mid, "Use: /removecredits USER_ID AMOUNT")
        elif data == "adm:users":
            edit(chat, mid, f"Total users: {get('stats:users') or '0'}")
        elif data == "adm:refs":
            edit(chat, mid, f"Successful referrals: {get('stats:referrals') or '0'}")
        elif data == "adm:broadcast":
            edit(chat, mid, "Use /broadcast then send your message. Use /cancelbroadcast to cancel.")

def document(msg):
    uid=str(msg["from"]["id"]); chat=msg["chat"]["id"]
    if not owner(uid): return
    pending=get(f"pending:{uid}")
    if not pending: return
    doc=msg.get("document")
    if not doc: send(chat,"Please upload as a Telegram document."); return
    c,k=pending.split(":")
    setv(f"file:{c}:{k}",doc["file_id"])
    redis(["DEL",f"pending:{uid}"])
    send(chat,f"✅ Saved {c.upper()} / {k.upper()} file.")

def handle(update):
    if "message" in update:
        m=update["message"]
        if "document" in m: document(m)
        elif "text" in m: command(m)
    elif "callback_query" in update: callback(update["callback_query"])

def cleanup_expired_files():
    now = int(__import__("time").time())
    due = redis(["ZRANGEBYSCORE", "scheduled_file_deletions", "-inf", now, "LIMIT", 0, 100]) or []
    deleted = 0
    for raw in due:
        try:
            item = json.loads(raw)
            tg("deleteMessage", {"chat_id": item["chat_id"], "message_id": item["message_id"]})
            deleted += 1
        except Exception:
            # Keep failed entries queued so a later cron run can retry.
            continue
        redis(["ZREM", "scheduled_file_deletions", raw])
    return deleted


class handler(BaseHTTPRequestHandler):
    def respond(self,status,obj):
        body=json.dumps(obj).encode()
        self.send_response(status); self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        path=urlparse(self.path).path.rstrip("/")
        if path.endswith("/set_webhook") or path.endswith("/set-webhook"):
            host=os.environ.get("VERCEL_URL","")
            if not host: self.respond(500,{"ok":False,"error":"VERCEL_URL missing"}); return
            try:
                result=tg("setWebhook",{"url":f"https://{host}/webhook"})
                self.respond(200,{"ok":True,"result":result})
            except Exception as e: self.respond(500,{"ok":False,"error":str(e)})
        elif path.endswith("/cleanup"):
            supplied = self.headers.get("Authorization", "")
            if not CRON_SECRET or supplied != f"Bearer {CRON_SECRET}":
                self.respond(401, {"ok": False, "error": "Unauthorized"}); return
            try:
                count = cleanup_expired_files()
                self.respond(200, {"ok": True, "deleted_files": count})
            except Exception as e:
                self.respond(500, {"ok": False, "error": str(e)})
        else: self.respond(200,{"ok":True,"service":"Niloy Bot","webhook":"POST /webhook"})
    def do_POST(self):
        try:
            size=int(self.headers.get("Content-Length","0"))
            update=json.loads(self.rfile.read(size) or b"{}")
            handle(update); self.respond(200,{"ok":True})
        except Exception as e: self.respond(200,{"ok":False,"error":str(e)})
