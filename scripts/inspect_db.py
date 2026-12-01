import sqlite3, json
con = sqlite3.connect('data/bot.db')
con.row_factory = sqlite3.Row
for t in ['plans', 'users', 'orders', 'bot_settings', 'panel_vpnserver', 'panel_ticket', 'payments']:
    try:
        rows = con.execute(f'SELECT * FROM {t}').fetchall()
        print('==', t, len(rows))
        for r in rows[:8]:
            print(dict(r))
    except Exception as e:
        print('ERR', t, e)
print('--- tables ---')
print([r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")])
