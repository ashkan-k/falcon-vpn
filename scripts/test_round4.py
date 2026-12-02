"""Test script for Round 4 changes."""
import sys
from pathlib import Path

# Add bot to path
bot_path = Path(__file__).resolve().parent.parent / "falconvpn_bot"
sys.path.insert(0, str(bot_path))

def test_changes():
    """Test the changes made in Round 4."""
    output = []
    output.append("=== Round 4 Test Results ===\n")

    # Test 1: Check if admin notification function exists
    output.append("1. Admin notification function:")
    try:
        with open(bot_path / "handlers" / "admin.py", "r", encoding="utf-8") as f:
            content = f.read()
            if "_notify_other_admins" in content:
                output.append("   [OK] _notify_other_admins function exists")
            else:
                output.append("   [FAIL] _notify_other_admins function not found")
    except Exception as e:
        output.append(f"   [ERROR] {e}")

    # Test 2: Check if wallet inline keyboard has increase balance button
    output.append("\n2. Wallet inline keyboard:")
    try:
        with open(bot_path / "utils" / "keyboard.py", "r", encoding="utf-8") as f:
            content = f.read()
            if "wallet_inline_keyboard" in content and "افزایش موجودی" in content:
                output.append("   [OK] Increase balance button exists in wallet keyboard")
            else:
                output.append("   [FAIL] Increase balance button not found")
    except Exception as e:
        output.append(f"   [ERROR] {e}")

    # Test 3: Check if success message is sent after toggle
    output.append("\n3. Success message after toggle:")
    try:
        with open(bot_path / "handlers" / "services.py", "r", encoding="utf-8") as f:
            content = f.read()
            if "عملیات موفق" in content:
                output.append("   [OK] Success message code exists in services.py")
            else:
                output.append("   [FAIL] Success message code not found")
    except Exception as e:
        output.append(f"   [ERROR] {e}")

    # Test 4: Check if volume/days info sent in separate message
    output.append("\n4. Separate message for volume/days:")
    try:
        with open(bot_path / "handlers" / "services.py", "r", encoding="utf-8") as f:
            content = f.read()
            if "service_volume" in content and "service_days" in content:
                output.append("   [OK] Separate message functions exist")
            else:
                output.append("   [FAIL] Separate message functions not found")
    except Exception as e:
        output.append(f"   [ERROR] {e}")

    # Test 5: Check if QR codes sent separately for multiple configs
    output.append("\n5. Separate QR codes for multiple configs:")
    try:
        with open(bot_path / "handlers" / "shop.py", "r", encoding="utf-8") as f:
            content = f.read()
            if "qr_labels" in content and "send_activation_messages" in content:
                output.append("   [OK] Separate QR code logic exists")
            else:
                output.append("   [FAIL] Separate QR code logic not found")
    except Exception as e:
        output.append(f"   [ERROR] {e}")

    # Test 6: Check config name validation
    output.append("\n6. Config name validation:")
    try:
        with open(bot_path / "utils" / "helpers.py", "r", encoding="utf-8") as f:
            content = f.read()
            if "sanitize_config_name" in content and "trial" in content:
                output.append("   [OK] Config name validation function exists")
            else:
                output.append("   [FAIL] Config name validation function not found")
    except Exception as e:
        output.append(f"   [ERROR] {e}")

    # Test 7: Check Persian text removal
    output.append("\n7. Persian text removal:")
    try:
        with open(bot_path / "handlers" / "services.py", "r", encoding="utf-8") as f:
            content = f.read()
            if "کانفیگ QR" in content and "و کانفیگ" not in content:
                output.append("   [OK] Persian text corrected")
            else:
                output.append("   [FAIL] Persian text issue exists")
    except Exception as e:
        output.append(f"   [ERROR] {e}")

    # Test 8: Check transaction list improvement
    output.append("\n8. Transaction list UI improvement:")
    try:
        with open(bot_path / "handlers" / "dashboard.py", "r", encoding="utf-8") as f:
            content = f.read()
            if "kind_label" in content and "┌─" in content:
                output.append("   [OK] Transaction list uses improved UI")
            else:
                output.append("   [FAIL] Transaction list UI not improved")
    except Exception as e:
        output.append(f"   [ERROR] {e}")

    # Test 9: Check right-alignment fix
    output.append("\n9. Right-alignment fix:")
    try:
        with open(bot_path / "handlers" / "dashboard.py", "r", encoding="utf-8") as f:
            content = f.read()
            if "ltr_mark" in content:
                output.append("   [OK] ltr_mark used for right-alignment")
            else:
                output.append("   [FAIL] ltr_mark not found")
    except Exception as e:
        output.append(f"   [ERROR] {e}")

    # Test 10: Check VPN app button fix
    output.append("\n10. VPN app button fix:")
    try:
        admin_path = Path(__file__).resolve().parent.parent / "falconvpn_admin"
        with open(admin_path / "templates" / "guide" / "service.html", "r", encoding="utf-8") as f:
            content = f.read()
            if "window.open" in content:
                output.append("   [OK] window.open used instead of window.location.href")
            else:
                output.append("   [FAIL] window.open not found")
    except Exception as e:
        output.append(f"   [ERROR] {e}")

    # Test 11: Check admin panel plan types
    output.append("\n11. Admin panel plan types:")
    try:
        admin_path = Path(__file__).resolve().parent.parent / "falconvpn_admin"
        with open(admin_path / "templates" / "panel" / "plan_form.html", "r", encoding="utf-8") as f:
            content = f.read()
            if 'name="category"' in content and "volume" in content and "unlimited" in content:
                output.append("   [OK] Plan type selection exists in admin panel")
            else:
                output.append("   [FAIL] Plan type selection not found")
    except Exception as e:
        output.append(f"   [ERROR] {e}")

    # Test 12: Check admin panel filters
    output.append("\n12. Admin panel filters:")
    try:
        admin_path = Path(__file__).resolve().parent.parent / "falconvpn_admin"
        with open(admin_path / "templates" / "panel" / "plans.html", "r", encoding="utf-8") as f:
            content = f.read()
            if 'name="cat"' in content and 'name="state"' in content and 'name="src"' in content:
                output.append("   [OK] Filters exist in admin panel plans page")
            else:
                output.append("   [FAIL] Filters not found")
    except Exception as e:
        output.append(f"   [ERROR] {e}")

    output.append("\n=== Test Complete ===")
    
    # Print all at once
    for line in output:
        print(line)
    
    # Also write to file
    result_file = Path(__file__).parent.parent / "docs" / "round4-test-results.txt"
    result_file.parent.mkdir(exist_ok=True)
    result_file.write_text("\n".join(output), encoding="utf-8")
    print(f"\nResults saved to: {result_file}")
