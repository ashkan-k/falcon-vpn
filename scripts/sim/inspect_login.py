"""بررسی HTML صفحه ورود پنل (تست محلی)."""
import re

import requests

html = requests.get("http://127.0.0.1:8010/falcon/admin/login/", timeout=20).text
print("buttons:", re.findall(r"<button[^>]*>", html))
print("inputs:", re.findall(r"<input[^>]*name=\"[^\"]+\"[^>]*>", html)[:5])
print("forms:", re.findall(r"<form[^>]*>", html))
