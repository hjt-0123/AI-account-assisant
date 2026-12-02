from fastapi import FastAPI
from app import api
app=FastAPI(title="AI 记账助手")
app.include_router(api.router,prefix="/api")
@app.get("/")
def read_root():
    return {"message": "欢迎使用AI记账助手"}
