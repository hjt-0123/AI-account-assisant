import json
import os
from openai import OpenAI
from datetime import datetime

client = OpenAI(
    api_key=os.getenv("DATA_API_KEY", "sk-填你的Key"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

def parse_expense(text: str) -> dict:
    """解析记账语句"""
    PROMPT = """
    你是一个记账助手。请从用户的一句话中提取消费信息，只输出 JSON 格式。
    JSON 必须包含以下字段：
    - amount: 数字（金额，单位元）。如果无法确定金额，填 null。
    - category: 字符串（只能从：餐饮/交通/购物/居住/娱乐/医疗/其他 中选一个）。
    - occurred_at: 字符串（格式 YYYY-MM-DD HH:MM:SS）。如果是昨天、今天等，请根据当前时间推算。
    - merchant: 字符串（商户名或消费对象），如果没有填 null。
    """
    response = client.chat.completions.create(
        model="qwen-plus",
        messages=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": f"当前时间:{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n用户输入:{text}"}
        ],
        response_format={"type": "json_object"},
        temperature=0
    )
    return json.loads(response.choices[0].message.content)

def parse_query(text: str) -> dict:
    """解析查账语句"""
    PROMPT = """
    你是一个查账助手。请从用户的提问中提取查询条件，只输出 JSON。
    字段要求：
    - category: 字符串（如 餐饮/交通），没提到就填 null。
    - start_date: 查询开始日期，格式 YYYY-MM-DD。如果没提填 null。
    - end_date: 查询结束日期，格式 YYYY-MM-DD。如果没提填 null。
    请根据当前时间推算“上个月”、“昨天”等相对时间。
    """
    response = client.chat.completions.create(
        model="qwen-plus",
        messages=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": f"当前时间:{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n提问:{text}"}
        ],
        response_format={"type": "json_object"},
        temperature=0
    )
    return json.loads(response.choices[0].message.content)