"""بررسی سریع صفحات پنل: ورود، داشبورد و آیتم تیکت در سایدبار."""
import http.cookiejar
import re
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8010"
jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def get(path):
    with opener.open(BASE + path, timeout=15) as r:
        return r.status, r.read().decode("utf-8", "replace")


def csrf(html):
    m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
    return m.group(1) if m else ""


status, html = get("/falcon/login/")
data = urllib.parse.urlencode(
    {
        "csrfmiddlewaretoken": csrf(html),
        "username": "admin",
        "password": "Falcon@2026",
    }
).encode()
req = urllib.request.Request(BASE + "/falcon/login/", data=data)
req.add_header("Referer", BASE + "/falcon/login/")
with opener.open(req, timeout=15) as r:
    print("login:", r.status, r.geturl())

for path in ["/falcon/dashboard/", "/falcon/orders/", "/falcon/plans/"]:
    status, html = get(path)
    has_ticket_nav = "panel:tickets" in html or "/falcon/tickets/" in html
    print(f"{path:<24} status={status} ticket_nav={has_ticket_nav}")
    if path.endswith("dashboard/"):
        m = re.search(r'<div class="quick-label">تیکت باز</div>', html)
        print("   ticket card:", bool(m))
