from pathlib import Path

p = Path("falconvpn_bot/handlers/services.py")
s = p.read_text(encoding="utf-8")
old = 'reply_markup=service_detail_keyboard(username, str(svc.get("status") or "")),'
new = 'reply_markup=_detail_markup(username, str(svc.get("status") or "")),'
print("svc occurrences:", s.count(old))
s = s.replace(old, new)
old2 = 'reply_markup=service_detail_keyboard(username, str(fresh.get("status") or "")),'
new2 = 'reply_markup=_detail_markup(username, str(fresh.get("status") or "")),'
print("fresh occurrences:", s.count(old2))
s = s.replace(old2, new2)
p.write_text(s, encoding="utf-8", newline="\n")
print("remaining:", s.count("service_detail_keyboard(username"))
