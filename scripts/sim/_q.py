import sqlite3

c = sqlite3.connect("scripts/sim/state/bot_sim.db")
rows = c.execute("select id,category,data_limit_gb,days,price,is_active from plans order by id").fetchall()
for r in rows:
    print(repr(r))
