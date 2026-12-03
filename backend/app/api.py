from fastapi import APIRouter
from app.schemas import RecordRequest, QueryRequest,BudgetRequest
from app.ai_extract import parse_expense, parse_query
from app import db
from datetime import datetime

router=APIRouter()
@router.post("/record")
def record_expense(req:RecordRequest):
    data=parse_expense(req.text)
    if not data.get("amount"):
        return {"status":"pending","message":"未识别到金额","data":data}
    conn=db.get_conn()
    try:
        tid=db.insert_transaction(
            conn=conn,
            amount=data["amount"],
            merchant=data.get("merchant"),
            category=data.get("category") or "其他",
            occurred_at=data.get("occurred_at") or datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            source="text",
            raw_input=req.text
        )
        return {"status":"confirmed","id":tid,"data":data}
    finally:
        conn.close()

@router.post("/query")
def query_expense(req:QueryRequest):
    cond=parse_query(req.question)
    conn=db.get_conn()
    try:
        sql="select sum(amount) as total from transactions where 1=1"
        params=[]
        if cond.get("category"):
            sql+=" and category = ?"
            params.append(cond["category"])
        if cond.get("start_date"):
            sql+=" and occurred_at >= ?"
            params.append(cond["start_date"]+" 00:00:00")
        if cond.get("end_date"):
            sql+=" and occurred_at <= ?"
            params.append(cond["end_date"]+" 23:59:59")
        cur=conn.cursor()
        cur.execute(sql,tuple(params))
        result=cur.fetchone()
        total=result["total"] if result and result["total"] else 0
        return {"answer":f"在您查询的范围内,总消费为{total}元","detail":cond}
    finally:
        conn.close()
@router.post("/budget")
def set_budget(req:BudgetRequest):
    conn=db.get_conn()
    try:
        cur=conn.cursor()
        cur.execute("insert or replace into budgets(category,period,amount,threshold) values (?,?,?,0.8)",
                    (req.category,req.period,req.amount))
        conn.commit()
        return {"msg":"设置预算成功"}
    finally:
        conn.close()
@router.get("/stats")
def get_stats(month:str):
    conn=db.get_conn()
    try:
        cur=conn.cursor()
        cur.execute("""
        select category ,sum(amount) as total from transactions where occourd_at like ? and status='confirmed' group by category"""
                    (f"{month}%",))
        rows=cur.fetchall()
        return{row ["category"]:row["total"] for row in rows}
    finally:
        conn.close()