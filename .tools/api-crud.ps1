$ErrorActionPreference = 'Stop'
$base = 'http://127.0.0.1:8010/api/v1'
$login = Invoke-RestMethod -Uri "$base/auth/login" -Method POST -Body (@{email='m.jafari@finopal.ir';password='secret123'} | ConvertTo-Json) -ContentType 'application/json' -Headers @{Accept='application/json'}
$h = @{ Accept = 'application/json'; Authorization = "Bearer $($login.data.token)" }
$results = @()

function Try-Call([string]$name, [string]$method, [string]$path, $body) {
  try {
    $params = @{ Uri = "$base$path"; Method = $method; Headers = $h; ContentType = 'application/json' }
    if ($null -ne $body) { $params.Body = ($body | ConvertTo-Json -Depth 6) }
    $r = Invoke-RestMethod @params
    $id = if ($r.data -is [pscustomobject]) { $r.data.id } else { '' }
    $script:results += [pscustomobject]@{ step=$name; ok=$true; status=200; id=$id; msg='' }
    return $r.data
  } catch {
    $code = $_.Exception.Response.StatusCode.value__
    $detail = $_.ErrorDetails.Message
    $script:results += [pscustomobject]@{ step=$name; ok=$false; status=$code; id=''; msg=($detail -replace '\s+',' ').Substring(0,[Math]::Min(160,($detail -replace '\s+',' ').Length)) }
    return $null
  }
}

# --- reads
$customers = Try-Call 'GET /customers' GET '/customers?per_page=5' $null
$reqs = Try-Call 'GET /requests' GET '/requests?per_page=5' $null
$compl = Try-Call 'GET /complaints' GET '/complaints?per_page=5' $null
$calls = Try-Call 'GET /calls' GET '/calls?per_page=5' $null
$surveys = Try-Call 'GET /surveys' GET '/surveys?per_page=5' $null
$ivr = Try-Call 'GET /ivr' GET '/ivr' $null
$users = Try-Call 'GET /users' GET '/users' $null
$settings = Try-Call 'GET /settings' GET '/settings' $null
$retention = Try-Call 'GET /retention' GET '/retention' $null

$custId = $customers.items[0].id

# --- customers
$newCust = Try-Call 'POST /customers' POST '/customers' @{ name='مشتری تست CRUD'; phone='09120000001'; type='individual'; status='active'; email='crud@test.local' }
if ($newCust) {
  Try-Call 'PUT /customers/{id}' PUT "/customers/$($newCust.id)" @{ name='مشتری تست CRUD ویرایش‌شده'; phone='09120000001'; type='individual'; status='active' }
}

# --- requests
$newReq = Try-Call 'POST /requests' POST '/requests' @{ customer_id=$custId; type='inquiry'; subject='درخواست تست CRUD'; description='تست چرخه کامل'; channel='phone'; priority='normal' }
if ($newReq) {
  Try-Call 'POST /requests/{id}/status' POST "/requests/$($newReq.id)/status" @{ status='in_progress'; note='تست تغییر وضعیت' }
  Try-Call 'POST /requests/{id}/reply' POST "/requests/$($newReq.id)/reply" @{ body='پاسخ تستی'; is_internal=$false }
  Try-Call 'POST /requests/{id}/assign' POST "/requests/$($newReq.id)/assign" @{ assignee_id=2 }
  Try-Call 'GET /requests/{id}' GET "/requests/$($newReq.id)" $null
}

# --- calls
$newCall = Try-Call 'POST /calls' POST '/calls' @{ phone='09120000002'; customer_code='C-10240'; ivr_key='1'; status='answered'; duration_sec=95 }
if ($newCall) { Try-Call 'GET /calls/{id}' GET "/calls/$($newCall.id)" $null }

# --- complaints status/followup on existing
$c1 = $compl.items[0]
if ($c1) {
  Try-Call 'POST /complaints/{id}/status' POST "/complaints/$($c1.id)/status" @{ status='investigating'; note='تست' }
  Try-Call 'POST /complaints/{id}/followup' POST "/complaints/$($c1.id)/followup" @{ action='تماس با مشتری'; note='تست پیگیری' }
}

# --- surveys
$s1 = $surveys.items[0]
if ($s1) { Try-Call 'POST /surveys/{id}/followup' POST "/surveys/$($s1.id)/followup" @{ followup_status='in_progress'; followup_note='تست' } }
Try-Call 'POST /surveys' POST '/surveys' @{ call_id=$null; customer_id=$custId; agent_id=2; score=4; comment='تست نظرسنجی' }

# --- ivr
$iv = $ivr.items[0]
if ($iv) { Try-Call 'PUT /ivr/{id}' PUT "/ivr/$($iv.id)" @{ enabled=$true; timeout_sec=15 } }

# --- settings
$st = $settings.items[0]
if ($st) { Try-Call 'PUT /settings/{key}' PUT "/settings/$($st.key)" @{ value=$st.value } }

# --- users
$newUser = Try-Call 'POST /users' POST '/users' @{ name='کاربر تست CRUD'; email='crud.user@finopal.ir'; role='agent'; password='secret123' }
if ($newUser) { Try-Call 'PUT /users/{id}' PUT "/users/$($newUser.id)" @{ name='کاربر تست CRUD ویرایش'; role='agent'; is_active=$false } }

# --- knowledge / governance
$kb = Try-Call 'POST /governance/knowledge' POST '/governance/knowledge' @{ category='پشتیبانی'; title='مقاله تست CRUD'; problem='مشکل تستی'; solution='راهکار تستی'; keywords='تست,crud'; referral_level='کارشناس ارشد'; status='published' }
if ($kb) { Try-Call 'POST /knowledge/{id}/use' POST "/governance/knowledge/$($kb.id)/use" @{} }
$imp = Try-Call 'GET /governance/improvements' GET '/governance/improvements' $null
if ($imp.items.Count -gt 0) { Try-Call 'PUT /improvements/{id}' PUT "/governance/improvements/$($imp.items[0].id)" @{ status='in_progress'; result='تست' } }

# --- AML answer update? check endpoint presence
$aml = Try-Call 'GET /governance/aml' GET '/governance/aml' $null

# --- reports
Try-Call 'GET /reports/series' GET '/reports/series?period=month' $null
Try-Call 'GET /reports/summary' GET '/reports/summary' $null
Try-Call 'GET /kpi' GET '/kpi' $null
Try-Call 'GET /dashboard' GET '/dashboard' $null
Try-Call 'GET /audit-logs' GET '/audit-logs?per_page=5' $null

$results | Format-Table -AutoSize
"PASS: $((($results | Where-Object ok).Count)) / $($results.Count)"
$results | Where-Object { -not $_.ok } | Format-Table step,status,msg -AutoSize
