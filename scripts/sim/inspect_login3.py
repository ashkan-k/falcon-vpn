"""بازرسی فیلدهای فرم ورود پنل سفارشی."""
import re

import requests

html = requests.get("http://127.0.0.1:8010/falcon/login/", timeout=20).text
print(re.findall(r"<input[^>]*>", html)[:6])
print(re.findall(r"<button[^>]*>[^<]*</button>", html)[:4])
