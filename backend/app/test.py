import db
from contextlib import closing

# 1. 连数据库
conn = db.get_conn()

# 2. 导入 CSV（注意：重复运行会重复插入，见下面"注意"）
db.import_csv(conn)

# 3. 总数（用 count 查最直接）
with closing(conn.cursor()) as cur:
    cur.execute("select count(*) c from transactions")
    print("总数:", cur.fetchone()["c"])

# 4. 三条验收
print("10月餐饮:", db.sum_by_category(conn, "2026-10", "餐饮"))
print("10月top:", db.top_category(conn, "2026-10"))

# 5. 预算预演：先插一条预算，再对比
with closing(conn.cursor()) as cur:
    cur.execute(
        "insert into budgets(category, period, amount) values ('餐饮','2026-10',1000)"
    )
conn.commit()
print("餐饮预算:", db.spent_vs_budget(conn, "2026-10", "餐饮"))