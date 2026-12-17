import hashlib
import hmac
import json
import os
import random
import re
import string
import sys
import time
from datetime import datetime
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
GUEST_JSON_FILE = os.path.join(CURRENT_DIR, "guest_accounts.json")
GUEST_TXT_FILE = os.path.join(CURRENT_DIR, "guest_accounts.txt")
AUTHORIZED_USERS_FILE = os.path.join(CURRENT_DIR, "authorized_users.json")

APP_ID = 100067
CLIENT_SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
REGISTER_ENDPOINT = "https://100067.connect.garena.com/api/v2/oauth/guest:register"
TOKEN_ENDPOINT = "https://100067.connect.garena.com/oauth/guest/token/grant"

REGION_CONFIG = {
    "BD": {
        "name": "Bangladesh",
        "lang": "bn",
        "pkg": "com.dts.freefireth",
        "default_app_ver": "1.134.1",
        "ips": [
            "103.145.210.140",
            "103.191.178.178",
            "103.191.179.228",
            "103.205.180.12",
            "103.108.144.50",
        ],
    },
    "IND": {
        "name": "India",
        "lang": "hi",
        "pkg": "com.dts.freefiremax",
        "default_app_ver": "2.133.1",
        "ips": [
            "103.212.144.10",
            "49.36.128.45",
            "106.51.72.18",
            "117.211.89.20",
        ],
    },
    "ME": {
        "name": "Middle East",
        "lang": "ar",
        "pkg": "com.dts.freefireth",
        "default_app_ver": "1.135.4",
        "ips": [
            "178.130.120.15",
            "82.167.12.33",
            "212.100.220.14",
        ],
    },
}

CLIENT_AGENTS = [
    "GarenaMSDK/4.0.42(KB2003 ;Android 13;en;HK;app 2.130.1 2019118332;)",
    "GarenaMSDK/4.0.42(SM-G998B ;Android 14;en;IN;app 2.131.0 2019118527;)",
    "GarenaMSDK/4.0.42(CPH2095 ;Android 12;en;ID;app 2.129.1 2019118142;)",
    "GarenaMSDK/4.0.42(Redmi 2404ARN45A ;Android 13;en;IN;app 2.132.0 2019118721;)",
    "GarenaMSDK/4.0.42(SM-A546E ;Android 14;ar;AE;app 2.134.1 2019121229;)",
]

RESET = "\033[0m"
BOLD = "\033[1m"
CYAN = "\033[96m"
BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
MAGENTA = "\033[95m"
RED = "\033[91m"
WHITE = "\033[97m"
DIM = "\033[90m"

BOX_W = 44


def clear_term():
    os.system("cls" if os.name == "nt" else "clear")


def print_header():
    clear_term()
    print(f"  {BOLD}{CYAN}╭{'─' * BOX_W}╮{RESET}")
    title = "RA7 TOP"
    left_p = (BOX_W - len(title)) // 2
    right_p = BOX_W - len(title) - left_p
    print(f"  {BOLD}{CYAN}│{' ' * left_p}{WHITE}{title}{CYAN}{' ' * right_p}│{RESET}")
    sub = "GUEST ACCOUNT GENERATOR"
    s_left = (BOX_W - len(sub)) // 2
    s_right = BOX_W - len(sub) - s_left
    print(f"  {CYAN}│{DIM}{' ' * s_left}{sub}{RESET}{CYAN}{' ' * s_right}│{RESET}")
    print(f"  {BOLD}{CYAN}╰{'─' * BOX_W}╯{RESET}\n")


def render_panel(section: str, rows: list, accent: str = CYAN):
    print(f"  {accent}┌─ {BOLD}{WHITE}{section}{RESET}{accent} {'─' * max(1, BOX_W - len(section) - 4)}┐{RESET}")
    for label, val, val_col in rows:
        line_plain = f" {label} : {val}" if label else f" {val}"
        pad = max(0, BOX_W - len(line_plain))
        if label:
            print(f"  {accent}│ {DIM}{label:<10}{RESET}{accent}: {val_col}{val}{RESET}{' ' * pad}│{RESET}")
        else:
            print(f"  {accent}│ {val_col}{val}{RESET}{' ' * pad}│{RESET}")
    print(f"  {accent}└{'─' * BOX_W}┘{RESET}")


def render_bar(region: str, current: int, total: int, uid: str = "", ok: bool = True):
    bar_w = 18
    done = int(bar_w * current / total) if total > 0 else 0
    meter = f"{GREEN}{'▰' * done}{DIM}{'▱' * (bar_w - done)}{RESET}"
    pct = int(100 * current / total) if total > 0 else 0
    now_s = datetime.now().strftime("%H:%M:%S")
    badge = f"{GREEN}OK{RESET}" if ok else f"{RED}ERR{RESET}"
    uid_s = f" {DIM}│{RESET} {WHITE}{uid}{RESET}" if uid else ""
    print(f"  {DIM}{now_s}{RESET} {BOLD}{CYAN}[{region}]{RESET} {meter} {YELLOW}{pct:>3}%{RESET} ({current}/{total}) {badge}{uid_s}", flush=True)


def build_password(region: str) -> str:
    pool = string.ascii_uppercase + string.digits
    p1 = "".join(random.choice(pool) for _ in range(5))
    p2 = "".join(random.choice(pool) for _ in range(5))
    return f"RA7-TOP_{region}_{p1}_{p2}"


def create_signature(body: str) -> str:
    return hmac.new(CLIENT_SECRET.encode("utf-8"), body.encode("utf-8"), hashlib.sha256).hexdigest()


def resolve_region_version(sess: requests.Session, region: str) -> dict:
    reg = region.upper()
    cfg = REGION_CONFIG.get(reg, REGION_CONFIG["ME"])
    app_version = cfg["default_app_ver"]
    lang = cfg["lang"]
    pkg = cfg["pkg"]

    try:
        ps = sess.get(
            f"https://play.google.com/store/apps/details?id={pkg}&hl={lang}&gl=US",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=3,
        )
        if ps.status_code == 200:
            matches = re.findall(r'\[\[\["(\d+\.\d+\.\d+)"\]\]', ps.text)
            if matches:
                best = max(matches, key=lambda v: tuple(int(x) for x in v.split(".")))
                if tuple(int(x) for x in best.split(".")) >= (1, 134, 1):
                    app_version = best
    except Exception:
        pass

    ver_info = {
        "region": reg,
        "lang": lang,
        "app_version": app_version,
        "game_version": "1.135.4",
        "release_version": "OB55",
        "server_url": "https://loginbp.ppmainecoonghj.com/",
        "client_ip": random.choice(cfg["ips"]),
    }

    try:
        url = (
            f"https://version.ggwhitehawk.com/live/ver.php?version={app_version}"
            f"&lang={lang}&device=android&channel=android&appstore=googleplay"
            f"&region={reg}&whitelist_version=1.3.0&whitelist_sp_version=1.0.0"
        )
        r = sess.get(url, timeout=5)
        if r.status_code == 200:
            j = r.json()
            ver_info["server_url"] = j.get("server_url") or ver_info["server_url"]
            ver_info["game_version"] = j.get("remote_version") or ver_info["game_version"]
            ver_info["release_version"] = j.get("latest_release_version") or ver_info["release_version"]
    except Exception:
        pass

    return ver_info


def request_guest_uid(sess: requests.Session, password: str, agent: str, client_ip: str) -> str:
    payload = {"app_id": APP_ID, "client_type": 2, "password": password, "source": 2}
    body = json.dumps(payload, separators=(",", ":"))
    sig = create_signature(body)
    headers = {
        "User-Agent": agent,
        "Accept": "application/json",
        "Content-Type": "application/json; charset=utf-8",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
        "Authorization": f"Signature {sig}",
        "X-Forwarded-For": client_ip,
        "X-Real-IP": client_ip,
    }
    res = sess.post(REGISTER_ENDPOINT, data=body, headers=headers, timeout=15)
    res.raise_for_status()
    data = res.json()
    if data.get("code") != 0 or not isinstance(data.get("data"), dict) or "uid" not in data["data"]:
        raise RuntimeError(f"Register failed: {data}")
    return str(data["data"]["uid"])


def request_guest_auth(sess: requests.Session, uid: str, password: str, agent: str, client_ip: str) -> dict:
    form = {
        "uid": str(uid),
        "password": password,
        "response_type": "token",
        "client_type": "2",
        "client_secret": CLIENT_SECRET,
        "client_id": str(APP_ID),
    }
    headers = {
        "User-Agent": agent,
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "Connection": "Keep-Alive",
        "X-Forwarded-For": client_ip,
        "X-Real-IP": client_ip,
    }
    res = sess.post(TOKEN_ENDPOINT, data=form, headers=headers, timeout=20)
    res.raise_for_status()
    data = res.json()
    return {
        "open_id": str(data.get("open_id") or ""),
        "access_token": str(data.get("access_token") or ""),
    }


def persist_account(entry: dict):
    records = []
    if os.path.exists(GUEST_JSON_FILE):
        try:
            with open(GUEST_JSON_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, list):
                    records = loaded
        except Exception:
            records = []

    if not any(str(item.get("uid")) == str(entry["uid"]) for item in records):
        records.append(entry)
        with open(GUEST_JSON_FILE, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2, ensure_ascii=False)

    with open(GUEST_TXT_FILE, "a", encoding="utf-8") as tf:
        tf.write(f"{entry['uid']}:{entry['password']}\n")


def run_generator(region: str, count: int) -> list:
    sess = requests.Session()
    sess.verify = False
    created = []
    ver_info = resolve_region_version(sess, region)
    print()
    try:
        for idx in range(1, count + 1):
            agent = random.choice(CLIENT_AGENTS)
            password = build_password(region)
            client_ip = random.choice(REGION_CONFIG.get(region, REGION_CONFIG["ME"])["ips"])
            try:
                uid = request_guest_uid(sess, password, agent, client_ip)
                auth = request_guest_auth(sess, uid, password, agent, client_ip)
                entry = {
                    "uid": uid,
                    "password": password,
                    "region": region,
                    "lang": ver_info["lang"],
                    "client_ip": client_ip,
                    "open_id": auth["open_id"],
                    "access_token": auth["access_token"],
                    "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                }
                persist_account(entry)
                created.append(entry)
                render_bar(region, idx, count, uid=uid, ok=True)
                print(f"    {DIM}PASS {RESET}{WHITE}{password}{RESET}")
            except Exception as err:
                render_bar(region, idx, count, uid=str(err)[:22], ok=False)
            if idx < count:
                time.sleep(random.uniform(1.0, 1.6))
    finally:
        sess.close()
    return created



# Telegram bot interface (owner only). Existing account-generation functions above are unchanged.
BOT_TOKEN = os.environ.get("BOT_TOKEN", "9048571766:AAELA6ZQ7-VOIjWyT9nmqg75JY1Oq5py7jU").strip()
OWNER_ID_RAW = os.environ.get("OWNER_ID", "9136922044").strip()

def telegram_api(method: str, payload: dict = None):
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is missing")
    # Send JSON as explicit UTF-8 bytes so Arabic and emoji are preserved.
    body = json.dumps(payload or {}, ensure_ascii=False).encode("utf-8")
    response = requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/{method}",
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        timeout=40,
    )
    response.raise_for_status()
    result = response.json()
    if not result.get("ok"):
        raise RuntimeError(str(result))
    return result.get("result")

def send_message(chat_id: int, text: str, reply_markup: dict = None):
    payload = {"chat_id": chat_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return telegram_api("sendMessage", payload)

def send_document(chat_id: int, file_path: str):
    """Send a generated output file to the owner through Telegram."""
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is missing")
    with open(file_path, "rb") as document:
        response = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendDocument",
            data={"chat_id": str(chat_id)},
            files={"document": (os.path.basename(file_path), document)},
            timeout=60,
        )
    response.raise_for_status()
    result = response.json()
    if not result.get("ok"):
        raise RuntimeError(str(result))
    return result.get("result")

def answer_callback(callback_id: str, text: str = ""):
    return telegram_api("answerCallbackQuery", {
        "callback_query_id": callback_id,
        "text": text,
    })

def owner_keyboard():
    """Main Telegram menu: use buttons instead of typing routine commands."""
    return {
        "inline_keyboard": [
            [{"text": "🔎 فحص الحسابات وإرسال التقرير", "callback_data": "audit:check"}],
            [{"text": "📊 الإحصائيات فقط", "callback_data": "audit:stats"}],
            [{"text": "🇧🇩 Bangladesh (BD)", "callback_data": "region:BD"}],
            [{"text": "🇮🇳 India (IND)", "callback_data": "region:IND"}],
            [{"text": "🌍 Middle East (ME)", "callback_data": "region:ME"}],
            [{"text": "🏠 القائمة الرئيسية", "callback_data": "menu"}],
        ]
    }

def load_authorized_users(owner_id: int) -> set:
    """Load allowed Telegram IDs; the owner is always authorized."""
    users = {owner_id}
    if os.path.isfile(AUTHORIZED_USERS_FILE):
        try:
            with open(AUTHORIZED_USERS_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
            if isinstance(saved, list):
                for item in saved:
                    try:
                        users.add(int(item))
                    except (TypeError, ValueError):
                        continue
        except (OSError, json.JSONDecodeError):
            pass
    return users


def save_authorized_users(users: set, owner_id: int):
    """Persist authorized IDs without ever removing the owner."""
    users = {int(user_id) for user_id in users}
    users.add(owner_id)
    temp_file = AUTHORIZED_USERS_FILE + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(sorted(users), f, indent=2)
    os.replace(temp_file, AUTHORIZED_USERS_FILE)



def load_account_records():
    """Read locally saved account records without contacting Garena."""
    records = []
    sources = [
        (GUEST_JSON_FILE, "guest_accounts.json"),
        (os.path.join(CURRENT_DIR, "accounts.json"), "accounts.json"),
    ]
    for path, label in sources:
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        row = dict(item)
                        row["_source"] = label
                        records.append(row)
            elif isinstance(data, dict):
                # Accept a single account object as well as a list.
                row = dict(data)
                row["_source"] = label
                records.append(row)
        except (OSError, json.JSONDecodeError) as err:
            records.append({"_read_error": f"{label}: {err}"})
    return records


def build_account_audit():
    """Return a local completeness report; this does not verify live account status."""
    records = load_account_records()
    errors = [r["_read_error"] for r in records if "_read_error" in r]
    accounts = [r for r in records if "_read_error" not in r]
    minimal_fields = ("uid", "password")
    extended_fields = ("uid", "password", "nickname", "open_id", "access_token",
                       "account_id", "jwt", "session_key", "session_iv")
    seen = {}
    duplicate_uids = set()
    minimal_ok = 0
    extended_ok = 0
    access_token_count = 0
    jwt_count = 0
    details = []

    for acc in accounts:
        uid = str(acc.get("uid") or "").strip()
        if uid:
            if uid in seen:
                duplicate_uids.add(uid)
            else:
                seen[uid] = 1
        if all(acc.get(k) not in (None, "") for k in minimal_fields):
            minimal_ok += 1
        missing = [k for k in extended_fields if acc.get(k) in (None, "")]
        if not missing:
            extended_ok += 1
        if acc.get("access_token"):
            access_token_count += 1
        if acc.get("jwt"):
            jwt_count += 1
        # Never include passwords, access tokens, JWTs, or session keys in reports.
        details.append({
            "uid": uid or "(missing UID)",
            "nickname": str(acc.get("nickname") or "—"),
            "region": str(acc.get("region") or "—"),
            "source": str(acc.get("_source") or "—"),
            "status": "complete" if not missing else "incomplete",
            "missing": missing,
        })

    summary = {
        "total": len(accounts),
        "minimal_complete": minimal_ok,
        "full_complete": extended_ok,
        "incomplete": len(accounts) - extended_ok,
        "duplicate_uid_count": len(duplicate_uids),
        "with_access_token": access_token_count,
        "with_jwt": jwt_count,
        "errors": errors,
        "details": details,
    }
    return summary


def create_audit_report_files(audit):
    """Create a text report without exposing credentials or session secrets."""
    txt_path = os.path.join(CURRENT_DIR, "account_audit_report.txt")
    lines = [
        "RA7 TOP - LOCAL ACCOUNT AUDIT",
        "This report checks saved fields only; it does NOT prove accounts are active.",
        "",
        f"Total records: {audit['total']}",
        f"UID + password present: {audit['minimal_complete']}",
        f"All expected fields present: {audit['full_complete']}",
        f"Incomplete records: {audit['incomplete']}",
        f"Duplicate UIDs: {audit['duplicate_uid_count']}",
        f"Records with access_token field: {audit['with_access_token']}",
        f"Records with jwt field: {audit['with_jwt']}",
        "",
        "ACCOUNT DETAILS",
    ]
    for item in audit["details"]:
        missing = ", ".join(item["missing"]) if item["missing"] else "none"
        lines.append(
            f"UID: {item['uid']} | Nickname: {item['nickname']} | Region: {item['region']} "
            f"| Source: {item['source']} | Status: {item['status']} | Missing: {missing}"
        )
    if audit["errors"]:
        lines.extend(["", "FILE ERRORS", *audit["errors"]])
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return txt_path


def format_audit_summary(audit):
    return (
        "🔎 تقرير فحص الحسابات المحلي\n\n"
        f"📦 إجمالي السجلات: {audit['total']}\n"
        f"✅ UID وكلمة مرور موجودان: {audit['minimal_complete']}\n"
        f"🟢 جميع الحقول المطلوبة موجودة: {audit['full_complete']}\n"
        f"⚠️ سجلات ناقصة: {audit['incomplete']}\n"
        f"♻️ UID مكرر: {audit['duplicate_uid_count']}\n"
        f"🔑 تحتوي على access_token: {audit['with_access_token']}\n"
        f"🪪 تحتوي على JWT: {audit['with_jwt']}\n\n"
        "ملاحظة: هذا فحص للبيانات المحفوظة فقط، ولا يؤكد أن الحسابات نشطة أو أن الرموز ما زالت صالحة."
        + ("\n\n⚠️ أخطاء قراءة: " + str(len(audit['errors'])) if audit['errors'] else "")
    )

def run_telegram_bot():
    if not BOT_TOKEN:
        raise RuntimeError("Set BOT_TOKEN environment variable.")
    if not OWNER_ID_RAW.isdigit():
        raise RuntimeError("Set OWNER_ID to the numeric Telegram owner ID.")
    owner_id = int(OWNER_ID_RAW)

    print("Telegram bot started. Owner-only access is enabled.")
    offset = None
    waiting_for_count = {}
    authorized_users = load_authorized_users(owner_id)
    save_authorized_users(authorized_users, owner_id)

    while True:
        try:
            params = {"timeout": 30}
            if offset is not None:
                params["offset"] = offset
            updates = telegram_api("getUpdates", params)

            for update in updates:
                offset = update["update_id"] + 1

                message = update.get("message")
                callback = update.get("callback_query")

                if callback:
                    callback_user_id = callback.get("from", {}).get("id")
                    callback_chat_id = callback.get("message", {}).get("chat", {}).get("id")
                    if callback_user_id not in authorized_users:
                        answer_callback(callback["id"], "غير مصرح لك باستخدام هذا البوت.")
                        continue

                    data = callback.get("data", "")
                    if data == "cancel":
                        waiting_for_count.pop(callback_user_id, None)
                        answer_callback(callback["id"], "تم الإلغاء")
                        send_message(callback_chat_id, "تم إلغاء العملية.", owner_keyboard())
                        continue
                    if data == "menu":
                        answer_callback(callback["id"], "القائمة الرئيسية")
                        send_message(callback_chat_id, "🏠 القائمة الرئيسية\nاختر العملية من الأزرار:", owner_keyboard())
                        continue
                    if data in ("audit:check", "audit:stats"):
                        try:
                            audit = build_account_audit()
                            send_message(callback_chat_id, format_audit_summary(audit), owner_keyboard())
                            if data == "audit:check":
                                report_path = create_audit_report_files(audit)
                                send_document(callback_chat_id, report_path)
                            answer_callback(callback["id"], "اكتمل الفحص")
                        except Exception as audit_err:
                            answer_callback(callback["id"], "تعذر إكمال الفحص")
                            send_message(callback_chat_id, f"❌ تعذر فحص الملفات المحلية: {str(audit_err)[:1000]}", owner_keyboard())
                        continue
                    if data.startswith("region:"):
                        region = data.split(":", 1)[1]
                        if region not in REGION_CONFIG:
                            answer_callback(callback["id"], "اختيار غير صالح.")
                            continue
                        waiting_for_count[callback_user_id] = region
                        answer_callback(callback["id"], "تم اختيار المنطقة.")
                        send_message(
                            callback_chat_id,
                            f"✅ المنطقة: {region}\nأرسل عدد الحسابات المطلوب إنشاؤها:",
                            {"inline_keyboard": [[{"text": "❌ إلغاء", "callback_data": "cancel"}], [{"text": "🏠 القائمة الرئيسية", "callback_data": "menu"}]]}
                        )
                    continue

                if not message:
                    continue

                user_id = message.get("from", {}).get("id")
                chat_id = message.get("chat", {}).get("id")
                text = (message.get("text") or "").strip()

                # Only the owner and IDs explicitly authorized by the owner can use the bot.
                if user_id not in authorized_users:
                    send_message(chat_id, "⛔ ليس لديك إذن لاستخدام هذا البوت.")
                    continue

                # Authorization management is restricted to the owner.
                if text.startswith("/adduser"):
                    if user_id != owner_id:
                        send_message(chat_id, "⛔ هذا الأمر خاص بالمالك.")
                        continue
                    parts = text.split()
                    if len(parts) != 2 or not parts[1].isdigit():
                        send_message(chat_id, "طريقة الاستخدام: /adduser TELEGRAM_ID")
                        continue
                    new_user_id = int(parts[1])
                    if new_user_id in authorized_users:
                        send_message(chat_id, f"ℹ️ المستخدم {new_user_id} لديه صلاحية بالفعل.")
                    else:
                        authorized_users.add(new_user_id)
                        save_authorized_users(authorized_users, owner_id)
                        send_message(chat_id, f"✅ تمت إضافة المستخدم {new_user_id} بنجاح.")
                    continue

                if text.startswith("/removeuser"):
                    if user_id != owner_id:
                        send_message(chat_id, "⛔ هذا الأمر خاص بالمالك.")
                        continue
                    parts = text.split()
                    if len(parts) != 2 or not parts[1].isdigit():
                        send_message(chat_id, "طريقة الاستخدام: /removeuser TELEGRAM_ID")
                        continue
                    remove_id = int(parts[1])
                    if remove_id == owner_id:
                        send_message(chat_id, "⛔ لا يمكن إزالة صلاحية المالك.")
                    elif remove_id not in authorized_users:
                        send_message(chat_id, "ℹ️ هذا المستخدم غير موجود في قائمة المصرح لهم.")
                    else:
                        authorized_users.remove(remove_id)
                        save_authorized_users(authorized_users, owner_id)
                        waiting_for_count.pop(remove_id, None)
                        send_message(chat_id, f"✅ تمت إزالة المستخدم {remove_id}.")
                    continue

                if text == "/users":
                    if user_id != owner_id:
                        send_message(chat_id, "⛔ هذا الأمر خاص بالمالك.")
                        continue
                    user_list = "\\n".join(str(item) for item in sorted(authorized_users))
                    send_message(chat_id, "👥 المستخدمون المصرح لهم:\\n" + user_list)
                    continue

                if text in ("/check", "/stats"):
                    try:
                        audit = build_account_audit()
                        send_message(chat_id, format_audit_summary(audit))
                        report_path = create_audit_report_files(audit)
                        send_document(chat_id, report_path)
                    except Exception as audit_err:
                        send_message(chat_id, f"❌ تعذر فحص الملفات المحلية: {str(audit_err)[:1000]}")
                    continue

                if text in ("/start", "/menu"):
                    send_message(
                        chat_id,
                        "👋 مرحباً بك في RA7 TOP\nاختر العملية من الأزرار:",
                        owner_keyboard()
                    )
                    continue

                if text == "/cancel":
                    waiting_for_count.pop(user_id, None)
                    send_message(chat_id, "تم إلغاء العملية.")
                    continue

                if user_id in waiting_for_count:
                    if not text.isdigit() or int(text) <= 0:
                        send_message(chat_id, "أرسل رقماً صحيحاً أكبر من صفر، أو /cancel للإلغاء.")
                        continue

                    region = waiting_for_count.pop(user_id)
                    count = int(text)
                    send_message(
                        chat_id,
                        f"⏳ بدأت العملية.\nالمنطقة: {region}\nالعدد المطلوب: {count}\n"
                        "قد يستغرق التنفيذ بعض الوقت."
                    )

                    started_at = time.time()
                    try:
                        created = run_generator(region=region, count=count)
                        elapsed = time.time() - started_at
                        send_message(
                            chat_id,
                            "✅ انتهت العملية.\n"
                            f"🌍 المنطقة: {region}\n"
                            f"👤 الحسابات المنشأة: {len(created)} / {count}\n"
                            f"⏱ الوقت: {elapsed:.1f} ثانية\n"
                            "💾 الحفظ: guest_accounts.json و guest_accounts.txt"
                        )
                        # Send both saved result files to the owner in Telegram.
                        for output_file in (GUEST_TXT_FILE, GUEST_JSON_FILE):
                            if os.path.isfile(output_file):
                                try:
                                    send_document(chat_id, output_file)
                                except Exception as file_err:
                                    send_message(
                                        chat_id,
                                        f"⚠️ تعذر إرسال الملف {os.path.basename(output_file)}: {str(file_err)[:500]}"
                                    )
                    except Exception as err:
                        send_message(chat_id, f"❌ حدث خطأ أثناء التنفيذ:\n{str(err)[:3000]}")
                    continue

                send_message(chat_id, "استخدم الأزرار الموجودة في القائمة. اضغط /start إذا أردت إظهارها من جديد.", owner_keyboard())

        except requests.RequestException as err:
            print(f"Telegram connection error: {err}")
            time.sleep(5)
        except Exception as err:
            print(f"Bot error: {err}")
            time.sleep(3)


if __name__ == "__main__":
    try:
        run_telegram_bot()
    except KeyboardInterrupt:
        print("\nBot stopped.")
