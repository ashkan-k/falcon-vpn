# تسک ۲ — دیتابیس سرور و مشکل ورود به پنل

**نتیجهٔ بررسی: دیپلوی به دیتابیس دست نزده بود.** کاربر `ashkanamir` از ابتدا در دیتابیس پنل سرور وجود نداشت.
با اجازهٔ تو این کاربر ساخته شد و الان ورود کار می‌کند ✅

---

## چرا مطمئنم دیتابیس تغییر نکرده

سه سند مستقل:

### ۱. مقایسهٔ هش رمزها با بکاپ قبل از دیپلوی

قبل از هر تغییری روی سرور، یک بکاپ از دیتابیس گرفته شد: `/root/db-backups/bot_20261125_083024.db`

| کاربر | هش رمز (بکاپ قبل از دیپلوی) | هش رمز (دیتابیس فعلی) |
|---|---|---|
| `admin` | `pbkdf2_sha256$600000$7kTA2yWJt…` | `pbkdf2_sha256$600000$7kTA2yWJt…` |
| `fgjhgjhgjhg` | `pbkdf2_sha256$600000$cb3qcJskc…` | `pbkdf2_sha256$600000$cb3qcJskc…` |

خروجی اسکریپت مقایسه: `IDENTICAL — passwords unchanged by the deploy`

### ۲. کاربر `ashkanamir` در بکاپ قبل از دیپلوی هم نبود

```
=== BACKUP (pre-deploy) auth_user ===
id  username      is_active  is_staff  is_superuser
1   admin         1          1         1
2   fgjhgjhgjhg   1          1         0
```

یعنی این کاربر حتی قبل از کاری که من کردم هم روی سرور وجود نداشته.

### ۳. تست رمز روی دیتابیس زنده

```
user='admin'        superuser=True  | password matches entered one: False
user='fgjhgjhgjhg'  superuser=False | password matches entered one: False
does 'ashkanamir' exist as a panel user?  False
total panel users: 2
```

رمز `<رمز پنل>` با هیچ‌کدام از دو کاربر سرور نمی‌خواند.

## علت واقعی

`ashkanamir` نام کاربری **پنل Marzban** است (همان که ربات با آن به API مرزبان لاگین می‌کند:
`MARZBAN_USERNAME=ashkanamir`)، نه کاربر پنل جنگو. پنل جنگو فقط `admin` و `fgjhgjhgjhg` را داشت.

## کاری که انجام شد (با تایید تو)

یک کاربر سوپر‌یوزر جدید در دیتابیس پنل ساخته شد. **فقط یک رکورد در جدول `auth_user` اضافه شد** —
هیچ جدول کاری (کاربر، سفارش، پرداخت، فاکتور، تیکت) لمس نشد و هیچ رمزی هم عوض نشد.

```
created: True | username: ashkanamir | superuser: True
password check: True
panel users now: [(1,'admin',True), (2,'fgjhgjhgjhg',False), (3,'ashkanamir',True)]
```

### ورود فعلی

| فیلد | مقدار |
|---|---|
| آدرس | https://ashkanmasoumian.com/falcon/login/ |
| نام کاربری | `ashkanamir` |
| رمز | `<رمز پنل>` |

### بازگشت به حالت قبل (اگر نخواستی)

```bash
cd /opt/falcon-admin
/opt/falcon-admin/.venv/bin/python manage.py shell -c "from django.contrib.auth import get_user_model; get_user_model().objects.filter(username='ashkanamir').delete()"
```

## ویدیو

[task2-panel-login.mp4](reports/videos/task2-panel-login.mp4) — ورود واقعی به پنل پروداکشن با کاربر `ashkanamir`
(نام کاربری در بالای صفحه دیده می‌شود) و بازدید صفحه‌های کاربران، سفارش‌ها و حسابداری.
