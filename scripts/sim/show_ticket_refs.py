"""نمایش متن اطراف ارجاع‌های تیکت در HTML داشبورد."""
import http.cookiejar
import re
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8010"
jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def get(path):
    with opener.open(BASE + path, timeout=15) as r:
        return r.read().decode("utf-8", "replace")


html = get("/falcon/login/")
token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html).group(1)
data = urllib.parse.urlencode(
    {"csrfmiddlewaretoken": token, "username": "admin", "password": "Falcon@2026"}
).encode()
req = urllib.request.Request(BASE + "/falcon/login/", data=data)
req.add_header("Referer", BASE + "/falcon/login/")
opener.open(req, timeout=15).read()

html = get("/falcon/dashboard/")
for m in re.finditer(r"ticket", html, re.I):
    s = max(0, m.start() - 160)
    print("---")
    print(html[s:m.end() + 160].replace("\n", " "))
