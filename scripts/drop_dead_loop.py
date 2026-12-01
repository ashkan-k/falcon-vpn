from pathlib import Path

p = Path("falconvpn_bot/handlers/services.py")
s = p.read_text(encoding="utf-8")
dead = (
    '    for line in (svc.get("links") or []):\n'
    '        if isinstance(line, str) and "vless://" in line:\n'
    "            break\n"
)
print("count:", s.count(dead))
s = s.replace(dead, "")
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
