"""بازسازی کاربر تست (بدون بازنویسی سقف حجم) + تنظیم مصرف برای صفحه راهنما."""
import json
import urllib.request

SIM = "http://127.0.0.1:8765"
MARZ = "http://127.0.0.1:8099"


def post(url: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload or {}).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode("utf-8")
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        return {"raw": body[:200]}


def users() -> list[dict]:
    with urllib.request.urlopen(MARZ + "/api/users", timeout=15) as r:
        return json.load(r).get("users", [])


post(SIM + "/api/reset")
post(SIM + "/api/user", {"id": 704512309, "username": "ashkan_m", "first_name": "اشکان"})
post(SIM + "/api/start", {"args": []})
post(SIM + "/api/send", {"text": "🎁 تست رایگان ۵۰۰ مگ"})

for u in users():
    print("after trial:", u.get("username"), u.get("data_limit"), u.get("used_traffic"))

# مصرف ~۱۱٪ از ۵۰۰ مگ
used = int(0.112 * 500 * 1024 * 1024)
post(MARZ + "/control/traffic", {"username": "falcon_704512309_trial", "used_traffic": used})

for u in users():
    print("final:", u.get("username"), u.get("data_limit"), u.get("used_traffic"), u.get("expire"))
