"""نمایش بخشی از فرم ورود پنل برای پیدا کردن دکمه ارسال."""
import re

import requests

html = requests.get("http://127.0.0.1:8010/falcon/admin/login/", timeout=20).text
start = html.find('id="login-form"')
print(html[start : start + 2600])
