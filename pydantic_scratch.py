from typing import Literal
from pydantic import BaseModel, ValidationError

INTENTS = [
    "order_status", "billing_dispute", "account_access", "service_outage",
    "cancel_service", "plan_change", "product_question", "no_match", "agent"
]
DISPOSITIONS = [
    "resolved", "escalated", "exited_bot", "queue_transfer", "exited_queue",
]
SENTIMENTS = ["positive", "neutral", "negative"]

class TagResult(BaseModel):
    intent: Literal[tuple(INTENTS)]
    disposition: Literal[tuple(DISPOSITIONS)]
    sentiment: Literal[tuple(SENTIMENTS)]
    summary: str
    sentiment_reason: str
    secondary_intent: Literal[tuple(i for i in INTENTS if i not in {"no_match", "agent"})] | None

good = {"intent": "agent", "disposition": "resolved", "sentiment": "positive", "summary": "this is the sumamry", "sentiment_reason": "the reason", "secondary_intent": None}
bad1 = {"intent": "sales", "disposition": "resolved", "sentiment": "positive", "summary": "this is the sumamry", "sentiment_reason": "the reason", "secondary_intent": "billing_dispute"}
bad2 = {"intent": "agent", "disposition": "transfer", "sentiment": "positive", "summary": "this is the sumamry", "sentiment_reason": "the reason", "secondary_intent": "billing_dispute"}
bad3 = {"intent": "agent", "disposition": "resolved", "sentiment": "very positive", "summary": "this is the sumamry", "sentiment_reason": "the reason", "secondary_intent": "billing_dispute"}
bad4 = {"intent": "agent", "disposition": "resolved", "sentiment": "positive", "summary": 1, "sentiment_reason": 2, "secondary_intent": "agent"}



try:
    print(TagResult(**good))
except ValidationError as error:
    print(error)

try:
    print(TagResult(**bad1))
except ValidationError as error:
    print(error)

try:
    print(TagResult(**bad2))
except ValidationError as error:
    print(error)

try:
    print(TagResult(**bad3))
except ValidationError as error:
    print(error)

try:
    print(TagResult(**bad4))
except ValidationError as error:
    print(error)