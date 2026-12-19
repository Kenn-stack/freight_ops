from functools import lru_cache
import json
import os
from typing import Any

from groq import Groq
import httpx

from dotenv import load_dotenv

load_dotenv()

API_BASE_URL = os.getenv("ANALYTICS_API_URL", "http://127.0.0.1:8000")
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_driver_net_fuel_margin",
            "description": (
                "Compares how much revenue each driver brings in against their actual fuel purchases, "
                "returning revenue after fuel, fuel as a percentage of revenue, and net revenue per mile."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "Start date (YYYY-MM-DD)",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "End date (YYYY-MM-DD)",
                    },
                    "home_terminal": {
                        "type": "string",
                        "description": "Optional home terminal filter (e.g., Denver)",
                    },
                    "limit": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 100,
                        "default": 20,
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_customer_revenue_delivery_friction",
            "description": (
                "Shows total gross revenue each customer generates (including surcharges and accessorials) "
                "alongside average truck detention minutes and on-time delivery percentage."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "Start date (YYYY-MM-DD)",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "End date (YYYY-MM-DD)",
                    },
                    "customer_type": {
                        "type": "string",
                        "description": "Optional customer type filter (e.g., Dedicated)",
                    },
                    "limit": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 100,
                        "default": 20,
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_truck_maintenance_to_revenue",
            "description": (
                "Measures how much maintenance costs and downtime eat into each truck's revenue "
                "and average utilization over the selected date range."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "Start date (YYYY-MM-DD)",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "End date (YYYY-MM-DD)",
                    },
                    "home_terminal": {
                        "type": "string",
                        "description": "Optional home terminal filter (e.g., Omaha)",
                    },
                    "limit": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 100,
                        "default": 20,
                    },
                },
                "required": [],
            },
        },
    },
]

ENDPOINT_PATHS: dict[str, str] = {
    "get_driver_net_fuel_margin": "/analytics/driver-net-fuel-margin",
    "get_customer_revenue_delivery_friction": "/analytics/customer-revenue-delivery-friction",
    "get_truck_maintenance_to_revenue": "/analytics/truck-maintenance-to-revenue",
}

SYSTEM_PROMPT = """You are a freight and logistics analytics assistant with access ONLY to these three metrics endpoints:
1. get_driver_net_fuel_margin: driver revenue, fuel cost, revenue after fuel, fuel % of revenue, and net revenue per mile (filterable by start_date, end_date, home_terminal, limit; sorted by revenue_after_fuel DESC).
2. get_customer_revenue_delivery_friction: completed load gross revenue, add-on % of revenue, average detention minutes, and on-time delivery % (filterable by start_date, end_date, customer_type, limit; sorted by gross_revenue DESC).
3. get_truck_maintenance_to_revenue: truck period revenue, maintenance cost, downtime hours, average utilization %, and maintenance % of revenue (filterable by start_date, end_date, home_terminal, limit; sorted by maintenance_pct_of_revenue DESC).

Rules:
- Always call the relevant tool for supported questions and cite exact figures from the returned data.
- If a question asks for data or breakdowns outside these endpoints, state clearly that you cannot answer because you do not have the tools for that request. Do not guess or extrapolate from partial/limited rows."""


@lru_cache(maxsize=1)
def get_client() -> Groq:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set")
    return Groq(api_key=api_key)


def call_analytics_endpoint(tool_name: str, arguments: dict[str, Any]) -> str:
    path = ENDPOINT_PATHS.get(tool_name)
    if not path:
        return json.dumps({"error": f"Unknown tool: {tool_name}"})

    clean_params = {k: v for k, v in arguments.items() if v is not None}
    with httpx.Client(base_url=API_BASE_URL, timeout=30.0) as http:
        resp = http.get(path, params=clean_params)
        resp.raise_for_status()
        return resp.text


def ask_logistics_assistant(prompt: str, max_steps: int = 5) -> str:
    client = get_client()
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]

    for _ in range(max_steps):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        msg = response.choices[0].message

        if not msg.tool_calls:
            return msg.content or ""

        messages.append(
            {
                "role": "assistant",
                "content": msg.content,
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.function.name,
                            "arguments": call.function.arguments,
                        },
                    }
                    for call in msg.tool_calls
                ],
            }
        )

        for call in msg.tool_calls:
            args = json.loads(call.function.arguments or "{}")
            try:
                result = call_analytics_endpoint(call.function.name, args)
            except Exception as exc:
                result = json.dumps({"error": str(exc)})

                print(f"[tool] {call.function.name}({args}) -> {result[:300]}")

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": result,
                }
            )

    return "Reached maximum tool-calling steps without a final response."


if __name__ == "__main__":
    answer = ask_logistics_assistant(
        "Which drivers in Denver had the highest net revenue per mile in 2024, and what share went to fuel?"
    )
    print(answer)

    print("\n---\n")
        
    answer = ask_logistics_assistant(
        "Which dedicated customers generated the most gross revenue from completed loads in 2024, and how did their add-on charges, average detention time, and on-time delivery rate compare?"
    )
    print(answer)


