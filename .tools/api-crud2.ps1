$ErrorActionPreference = 'Stop'
$base = 'http://127.0.0.1:8010/api/v1'

function Try-Call($label, $method, $path, $body) {
  try {
    $r = if ($body -ne $null) {
      Invoke-RestMethod -Uri "$base$path" -Method $method -Headers $script:h -ContentType 'application/json; charset=utf-8' -Body ([System.Text.Encoding]::UTF8.GetBytes(($body | ConvertTo-Json -Depth 6 -Compress)))
    } else {
      Invoke-RestMethod -Uri "$base$path" -Method $method -Headers $script:h
    }
    "PASS  $label"
    return $r
  } catch {
    $code = $_.Exception.Response.StatusCode.value__
    $msg = ''
    try {
      $sr = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
      $msg = $sr.ReadToEnd()
    } catch {}
    "FAIL  $label  [$code] $($msg.Substring(0,[Math]::Min(400,$msg.Length)))"
    return $null
  }
}

$login = Invoke-RestMethod -Uri "$base/auth/login" -Method POST -ContentType 'application/json; charset=utf-8' -Body ([System.Text.Encoding]::UTF8.GetBytes((@{ email = 'm.jafari@finopal.ir'; password = 'secret123' } | ConvertTo-Json -Compress)))
$script:h = @{ Authorization = "Bearer $($login.token)" }
"login ok: $($login.user.name)"

$stamp = (Get-Date).ToString('HHmmss')

# ۱) مشتری
$cust = Try-Call 'POST /customers' 'POST' '/customers' @{ name = "مشتری تست API $stamp"; type = 'merchant'; phone = "0935$stamp"; city = 'تهران' }
if ($cust) { "   → id=$($cust.id) code=$($cust.code)" }

# ۲) ویرایش مشتری
if ($cust) { Try-Call 'PUT /customers/{id}' 'PUT' "/customers/$($cust.id)" @{ city = 'کرج'; status = 'active' } | Out-Null }

# ۳) شکایت (بدون درخواست — باید خودکار درخواست بسازد)
$cmp = Try-Call 'POST /complaints' 'POST' '/complaints' @{ customer_id = $(if ($cust) { $cust.id } else { 1 }); subject = "شکایت تست API $stamp"; description = 'تست خودکار'; severity = 'high' }
if ($cmp) { "   → id=$($cmp.id) code=$($cmp.code) request=$($cmp.request_id)" }

# ۴) درخواست
$req = Try-Call 'POST /requests' 'POST' '/requests' @{ customer_id = $(if ($cust) { $cust.id } else { 1 }); subject = "درخواست تست API $stamp"; type = 'inquiry'; priority = 'normal'; channel = 'phone'; description = 'تست' }
if ($req) { "   → id=$($req.id) code=$($req.code)" }

# ۵) تغییر وضعیت درخواست
if ($req) { Try-Call 'POST /requests/{id}/status' 'POST' "/requests/$($req.id)/status" @{ status = 'in_progress'; note = 'تست' } | Out-Null }

# ۶) پاسخ به درخواست
if ($req) { Try-Call 'POST /requests/{id}/reply' 'POST' "/requests/$($req.id)/reply" @{ body = 'پاسخ تست'; channel = 'phone' } | Out-Null }

# ۷) ارجاع درخواست
if ($req) { Try-Call 'POST /requests/{id}/assign' 'POST' "/requests/$($req.id)/assign" @{ assignee_id = 1; note = 'تست ارجاع' } | Out-Null }

# ۸) وضعیت شکایت
if ($cmp) { Try-Call 'POST /complaints/{id}/status' 'POST' "/complaints/$($cmp.id)/status" @{ status = 'investigating'; note = 'در حال بررسی' } | Out-Null }

# ۹) پیگیری شکایت
if ($cmp) { Try-Call 'POST /complaints/{id}/followup' 'POST' "/complaints/$($cmp.id)/followup" @{ action = 'تماس با مشتری'; note = 'تست پیگیری' } | Out-Null }

# ۱۰) تماس
$call = Try-Call 'POST /calls' 'POST' '/calls' @{ phone = "0912$stamp"; customer_code = $(if ($cust) { $cust.code } else { $null }); status = 'answered'; duration_sec = 95; notes = 'تست' }
if ($call) { "   → id=$($call.id) call_id=$($call.call_id) customer=$($call.customer_id)" }

# ۱۱) مقاله دانش
$kb = Try-Call 'POST /governance/knowledge' 'POST' '/governance/knowledge' @{ category = 'تست'; title = "مقاله تست $stamp"; problem = 'مشکل'; resolution = 'راهکار'; escalation_level = 'کارشناس' }
if ($kb) { "   → id=$($kb.id) code=$($kb.code)" }

# ۱۲) ویرایش مقاله
if ($kb) { Try-Call 'PUT /governance/knowledge/{id}' 'PUT' "/governance/knowledge/$($kb.id)" @{ status = 'draft'; title = "مقاله ویرایش‌شده $stamp" } | Out-Null }

# ۱۳) بایگانی مقاله
if ($kb) { Try-Call 'DELETE /governance/knowledge/{id}' 'DELETE' "/governance/knowledge/$($kb.id)" | Out-Null }

# ۱۴) AML
Try-Call 'PUT /governance/aml/{id}' 'PUT' '/governance/aml/1' @{ answer = 'partial'; evidence = 'تست خودکار'; owner = 'مدیر' } | Out-Null

# ۱۵) نظرسنجی
Try-Call 'POST /surveys' 'POST' '/surveys' @{ request_id = $(if ($req) { $req.id } else { 1 }); score = 4; comment = 'تست' } | Out-Null
Try-Call 'POST /surveys/{id}/followup' 'POST' '/surveys/1/followup' @{ action = 'تماس مجدد'; note = 'تست' } | Out-Null

# ۱۶) کاربران
$u = Try-Call 'POST /users' 'POST' '/users' @{ name = "کاربر تست $stamp"; email = "qa.$stamp@finopal.ir"; password = 'secret123'; role = 'agent' }
if ($u) { Try-Call 'PUT /users/{id}' 'PUT' "/users/$($u.id)" @{ role = 'supervisor' } | Out-Null }

# ۱۷) تنظیمات + تلفن گویا
Try-Call 'PUT /settings' 'PUT' '/settings' @{ sla_first_response_minutes = 20 } | Out-Null
Try-Call 'PUT /ivr/1' 'PUT' '/ivr/1' @{ label = 'منوی اصلی'; active = $true } | Out-Null

# ۱۸) اقدام اصلاحی
Try-Call 'PUT /governance/improvements/{id}' 'PUT' '/governance/improvements/1' @{ status = 'in_progress'; result = 'در حال اجرا' } | Out-Null
