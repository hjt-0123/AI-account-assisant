r"""初始化 ledger.db：执行 schema_sqlite.sql 建表；transactions 表为空时导入 sample.csv。

用法：.\.venv\Scripts\python init_db.py
"""
import csv
import pathlib

import db

BASE = pathlib.Path(__file__).resolve().parent.parent  # backend/ 目录

conn = db.get_conn()

# 1. 建表（schema 里全是 CREATE TABLE IF NOT EXISTS，可重复执行）
conn.executescript((BASE / "schema_sqlite.sql").read_text(encoding="utf-8"))
conn.commit()

n = conn.execute("select count(*) from transactions").fetchone()[0]
print(f"建表完成，transactions 当前有 {n} 行")

# 2. 表为空才导入示例数据；sample.csv 可能是 GBK，自动试两种编码
if n == 0 and (BASE / "sample.csv").exists():
    rows = []
    for enc in ("utf-8-sig", "gbk"):
        try:
            with open(BASE / "sample.csv", encoding=enc) as f:
                rows = list(csv.DictReader(f))
            print(f"sample.csv 以 {enc} 编码读取成功，共 {len(rows)} 行")
            break
        except UnicodeDecodeError:
            continue
    else:
        print("sample.csv 编码无法识别（试过 utf-8 / gbk），跳过导入")

    for row in rows:
        db.insert_transaction(
            conn,
            amount=float(row["amount"]),
            merchant=row["merchant"],
            category=row["category"],
            occurred_at=row["occurred_at"],
            source="csv",
            raw_input="csv import",
        )

    n = conn.execute("select count(*) from transactions").fetchone()[0]
    print(f"导入完成，transactions 现在共 {n} 行")

conn.close()
