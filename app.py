import os
from fastapi import FastAPI, Request, Query
from fastapi.responses import JSONResponse, PlainTextResponse
from supabase import create_client, Client
import json

app = FastAPI()

# Conexión a Supabase
url: str = os.environ.get("SUPABASE_URL")
key: str = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

@app.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
    hub_verify_token: str = Query(None, alias="hub.verify_token")
):
    if hub_mode == "subscribe" and hub_verify_token == "MI_TOKEN_SECRETO_123":
        return PlainTextResponse(content=hub_challenge)
    return PlainTextResponse(content="Error", status_code=403)

@app.post("/webhook")
async def receive_webhook(request: Request):
    body = await request.body()
    data = json.loads(body.decode('utf-8'))
    
    if data.get("object") == "whatsapp_business_account":
        for entry in data.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                
                # Si es mensaje entrante
                if "messages" in value:
                    msg = value["messages"][0]
                    record = {
                        "id": msg["id"],
                        "from_phone": msg["from"],
                        "direction": "inbound",
                        "msg_type": msg.get("type", "unknown"),
                        "text_body": msg.get("text", {}).get("body", ""),
                        "timestamp": int(msg["timestamp"]),
                        "status": "received"
                    }
                    supabase.table("messages").insert(record).execute()

                # Si es estado de un mensaje saliente
                elif "statuses" in value:
                    status_info = value["statuses"][0]
                    if status_info["status"] == "sent":
                        record = {
                            "id": status_info["id"],
                            "from_phone": status_info["recipient_id"],
                            "direction": "outbound",
                            "msg_type": "text",
                            "text_body": "",
                            "timestamp": int(status_info["timestamp"]),
                            "status": "sent"
                        }
                        supabase.table("messages").insert(record).execute()

    return JSONResponse(content={"status": "ok"})
