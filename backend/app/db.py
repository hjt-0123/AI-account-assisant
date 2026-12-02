import sqlite3
import csv
import os
from pathlib import Path
from contextlib import closing

# 1. 连接 SQLite 数据库
# 注意：ledger.db 放在 backend 目录下（db.py 在 backend/app 里，故向上两级）
DB_PATH = Path(__file__).resolve().parent.parent / "ledger.db"


def get_conn():
    """获取 SQLite 数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    # 让查询结果像字典一样通过 row["字段名"] 访问
    conn.row_factory = sqlite3.Row
    # 开启外键约束（SQLite 默认关闭）
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def insert_transaction(conn, amount, merchant, category, occurred_at, source, raw_input=None, confidence=1.0,
                       status="confirmed"):
    """插入一笔交易，返回新记录的自增 id。"""
    with closing(conn.cursor()) as cur:
        # 【修改点1】把 %s 换成了 ?
        cur.execute(
            """insert into transactions
               (amount, merchant, category, occurred_at, source, raw_input, confidence, status)
               values (?,?,?,?,?,?,?,?)""",
            (amount, merchant, category, occurred_at, source, raw_input, confidence, status))
        tid = cur.lastrowid
    conn.commit()
    return tid


def update_transaction(conn, tid, **fields):
    """按 id 更新指定字段。"""
    # 【修改点2】把 %s 换成了 ?
    sets = ",".join(f"{k}=?" for k in fields.keys())
    with closing(conn.cursor()) as cur:
        cur.execute(f"update transactions set {sets} where id=?", (*fields.values(), tid))
    conn.commit()


def import_csv(conn, path="sample.csv"):
    """逐行读取 CSV 并入库。"""
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            insert_transaction(conn,
                               amount=float(row['amount']),
                               merchant=row['merchant'],
                               category=row['category'],
                               occurred_at=row['occurred_at'],
                               source="csv",
                               raw_input="csv import")


def sum_by_category(conn, month, category):
    """某月某类别一共花了多少（元）。"""
    with closing(conn.cursor()) as cur:
        # 【修改点3】把 %s 换成了 ?
        cur.execute(
            """select coalesce(sum(amount),0) s from transactions
               where category=? and occurred_at like ? and status='confirmed'""",
            (category, f"{month}%")
        )
        row = cur.fetchone()
        return row["s"] if row else 0


def top_category(conn, month):
    """某月花钱最多的类别，返回 {"category": ..., "s": 金额} 或 None。"""
    with closing(conn.cursor()) as cur:
        cur.execute(
            """select category, sum(amount) s from transactions
               where occurred_at like ? and status='confirmed'
               group by category order by s desc limit 1""",
            (f"{month}%",))
        return cur.fetchone()


def spent_vs_budget(conn, month, category):
    """对比某月某类别"已花 vs 预算"，返回字典。"""
    spent = sum_by_category(conn, month, category)

    # 【修改点4】把 %s 换成了 ?
    sql = "SELECT amount, threshold FROM budgets"
    conditions = []
    params = []
    if category:
        conditions.append("category = ?")
        params.append(category)
    if month:
        conditions.append("period = ?")
        params.append(month)
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)

    with closing(conn.cursor()) as cur:
        cur.execute(sql, tuple(params))
        row = cur.fetchone()

    if not row:
        return {"spent": spent, "budget": None, "ratio": None}

    budget = float(row["amount"])
    # 防止除以 0 报错
    ratio = float(spent) / budget if budget > 0 else 0
    return {"spent": spent, "budget": budget, "ratio": ratio, "alert": ratio >= float(row["threshold"])}

# 【修改点5】预算警告的中文文案从 db 层剥离，保留返回字典的纯数据功能
# 如果你个人测试还想要直接打印中文，可以在测试脚本里写，而不是写死在这里。