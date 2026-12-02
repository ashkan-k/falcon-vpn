"""Test script for Round 4 changes - simple version."""
import sys
from pathlib import Path

bot_path = Path(__file__).resolve().parent.parent / "falconvpn_bot"
admin_path = Path(__file__).resolve().parent.parent / "falconvpn_admin"

results = []

# Test 1
with open(bot_path / "handlers" / "admin.py", "r", encoding="utf-8") as f:
    if "_notify_other_admins" in f.read():
        results.append("Test 1: OK - Admin notification function exists")
    else:
        results.append("Test 1: FAIL - Admin notification function not found")

# Test 2
with open(bot_path / "utils" / "keyboard.py", "r", encoding="utf-8") as f:
    content = f.read()
    if "wallet_inline_keyboard" in content and "افزایش موجودی" in content:
        results.append("Test 2: OK - Wallet increase balance button exists")
    else:
        results.append("Test 2: FAIL - Wallet increase balance button not found")

# Test 3
with open(bot_path / "handlers" / "services.py", "r", encoding="utf-8") as f:
    if "عملیات موفق" in f.read():
        results.append("Test 3: OK - Success message after toggle exists")
    else:
        results.append("Test 3: FAIL - Success message after toggle not found")

# Test 4
with open(bot_path / "handlers" / "services.py", "r", encoding="utf-8") as f:
    content = f.read()
    if "service_volume" in content and "service_days" in content:
        results.append("Test 4: OK - Separate volume/days messages exist")
    else:
        results.append("Test 4: FAIL - Separate volume/days messages not found")

# Test 5
with open(bot_path / "handlers" / "shop.py", "r", encoding="utf-8") as f:
    content = f.read()
    if "qr_labels" in content and "send_activation_messages" in content:
        results.append("Test 5: OK - Separate QR codes for multiple configs")
    else:
        results.append("Test 5: FAIL - Separate QR codes not found")

# Test 6
with open(bot_path / "utils" / "helpers.py", "r", encoding="utf-8") as f:
    content = f.read()
    if "sanitize_config_name" in content and "trial" in content:
        results.append("Test 6: OK - Config name validation exists")
    else:
        results.append("Test 6: FAIL - Config name validation not found")

# Test 7 - Check that button text is "QR کانفیگ" not "و کانفیگ QR"
with open(bot_path / "handlers" / "services.py", "r", encoding="utf-8") as f:
    content = f.read()
    if "QR کانفیگ" in content and "و کانفیگ QR" not in content:
        results.append("Test 7: OK - Button text is 'QR کانفیگ' (correct)")
    else:
        results.append("Test 7: FAIL - Button text issue exists")

# Test 8
with open(bot_path / "handlers" / "dashboard.py", "r", encoding="utf-8") as f:
    content = f.read()
    if "kind_label" in content:
        results.append("Test 8: OK - Transaction list UI improved")
    else:
        results.append("Test 8: FAIL - Transaction list UI not improved")

# Test 9
with open(bot_path / "handlers" / "dashboard.py", "r", encoding="utf-8") as f:
    if "ltr_mark" in f.read():
        results.append("Test 9: OK - Right-alignment fix applied")
    else:
        results.append("Test 9: FAIL - Right-alignment fix not found")

# Test 10
with open(admin_path / "templates" / "guide" / "service.html", "r", encoding="utf-8") as f:
    if "window.open" in f.read():
        results.append("Test 10: OK - VPN app button fixed with window.open")
    else:
        results.append("Test 10: FAIL - VPN app button fix not found")

# Test 11
with open(admin_path / "templates" / "panel" / "plan_form.html", "r", encoding="utf-8") as f:
    content = f.read()
    if 'name="category"' in content and "volume" in content and "unlimited" in content:
        results.append("Test 11: OK - Admin panel plan types exist")
    else:
        results.append("Test 11: FAIL - Admin panel plan types not found")

# Test 12
with open(admin_path / "templates" / "panel" / "plans.html", "r", encoding="utf-8") as f:
    content = f.read()
    if 'name="cat"' in content and 'name="state"' in content and 'name="src"' in content:
        results.append("Test 12: OK - Admin panel filters exist")
    else:
        results.append("Test 12: FAIL - Admin panel filters not found")

# Write results to file
output_file = Path(__file__).parent.parent / "docs" / "round4-test-results.txt"
output_file.parent.mkdir(exist_ok=True)
content = "\n".join(results) + "\n\n--- Summary ---\n"
ok_count = sum(1 for r in results if "OK" in r)
fail_count = sum(1 for r in results if "FAIL" in r)
content += f"Passed: {ok_count}/12\nFailed: {fail_count}/12\n"
output_file.write_text(content, encoding="utf-8")

# Print simple summary without Persian
print("Test results written to:", output_file)
print(f"Passed: {ok_count}/12")
print(f"Failed: {fail_count}/12")
