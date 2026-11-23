import json
import pandas as pd

from pathlib import Path
from anthropic import Anthropic
from dotenv import load_dotenv
from typing import Literal
from pydantic import BaseModel, ValidationError, ConfigDict

load_dotenv()
client = Anthropic()

MODEL = "claude-haiku-5-5"
DATA_DIR = Path("data")
RESULTS_FILE = Path("results.json")
CSV_FILE = Path("results.csv")

#for api reply validation
MAX_ATTEMPTS = 3

# Set to a small number while testing, or None to tag everything.
LIMIT = None
MAX_TOKENS = 8000

INTENTS = [
    "order_status", "billing_dispute", "account_access", "service_outage",
    "cancel_service", "plan_change", "product_question", "no_match", "agent"
]
DISPOSITIONS = [
    "resolved", "escalated", "exited_bot", "queue_transfer", "exited_queue",
]
SENTIMENTS = ["positive", "neutral", "negative"]


class TagResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    intent: Literal[tuple(INTENTS)]
    disposition: Literal[tuple(DISPOSITIONS)]
    sentiment: Literal[tuple(SENTIMENTS)]
    summary: str
    sentiment_reason: str
    #rules say that secondary intent can not be no_match or agent
    secondary_intent: Literal[tuple(i for i in INTENTS if i not in {"no_match", "agent"})] | None


def load_transcript(path):
    """Read one transcript JSON file and return it as a dict."""

    with open(path, encoding="utf-8") as f:
        return json.load(f)


def format_transcript(transcript):
    """Turn the turns list into plain text, one line per turn, like:
    agent: Hi, how can I help?
    customer: my internet is down
    """

    lines = []
    for turn in transcript["turns"]:
        lines.append(f"{turn['speaker']}: {turn['text']}")

    return "\n".join(lines)


def build_prompt(transcript_text):
    """Build the instructions sent to the model. This is the important part."""

    return f"""you are acting as a data scientist tagging a customer service transcript from voice and digital/chatbot channels.

Choose the customer's intent from this list: {", ".join(INTENTS)}
- order_status: customer is looking for status or information about their order
- billing_dispute: customer does not understand or feels that there is a problem with the bill
- account_access: customer can't access or login to their account
- service_outage: customer is reporting that the service internet, phone, tv is not working
- cancel_service: customer wants to cancel one or all services
- plan_change: customer wants to change a plan or an option within a plan
- product_question: customer has a question about a service 
- no_match: did not match any of the other intents in the list. when customer text is [no_input]
- agent: the customer's only request is to speak to a person, and no other request from the list is stated. If the customer states another request and also asks for an agent, use the other request as intent and do not use agent.

***secondary intent rules***:
- If the customer also makes a second request from the list, put it in secondary_intent. Otherwise secondary_intent is null.
- Do not use no_match or agent as secondary_intent.
- Details given to complete the main intent request (an account id, an order number, confirming the change) are part of the main intent. They are not a second intent. Only use secondary_intent when the customer asks for something additional.
- A separate question, such as asking the price of the thing being requested, is a second intent even if the virtual agent does not answer it.

Assign a disposition for the session from this {", ".join(DISPOSITIONS) }
- resolved: customer did not need an agent. a positive outcome. not an exit.  
- escalated: The virtual agent hands the customer to a live agent with no specific team or department named.  Colleague is a live agent.
- exited_bot: customer exited the bot before resolved
- queue_transfer: The virtual agent routes the customer to a specific named team, department or queue.
- exited_queue: customer in live agent queue exiting before getting a live agent.

Assign a sentiment for the session from this list {", ".join(SENTIMENTS)}
- positive: customer is happy, positive, no frustration.
- neutral: default. not positive or negative
- negative: customer shows frustration, repeats themselves, is unhappy.
- give a short reason for the sentiment. one short sentence.

summary: provide a summary of what happened in the call. one short sentence.

Return only a single JSON object, with no other text and no code fence. Use exactly these keys:
{{"summary": "...", "intent": "...", "secondary_intent": null, "disposition": "...", "sentiment": "...", "sentiment_reason": "..."}}

Transcript Text:
{transcript_text}
"""


def tag_one(transcript):
    """Send one transcript to the model and return the parsed result dict."""

    prompt = build_prompt(format_transcript(transcript))

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:            

            response = client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                messages=[{"role": "user", "content": prompt}],
            )
            if response.stop_reason == "max_tokens":
                raise ValueError("reply was cut off by max_tokens")
            
            text = "".join(b.text for b in response.content if b.type == "text").strip()
            if text.startswith("```"):
                text = text.split("\n", 1)[1]
                text = text.rsplit("```", 1)[0]

            tagged_result = TagResult.model_validate_json(text).model_dump()
            return tagged_result
        
        except (ValidationError, ValueError) as error:
            print(f"attempt {attempt} failed: {error}")
            if attempt == MAX_ATTEMPTS:
                raise




def main():

    files = sorted(DATA_DIR.glob("T1*.json"))
    results = {}
    for file in files[:LIMIT]:
        transcript = load_transcript(file)
        try: 
            result = tag_one(transcript)
            print(f"{transcript['call_id']} - tagged")
        except Exception as error:
            print(f"{transcript['call_id']} - error: {error}")
            continue
        results[transcript["call_id"]] = result

    #empty results guard
    if not results: 
        print("no results, not writing")
        return
    
    #write JSON
    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    #write csv
    df = pd.DataFrame.from_dict(results, orient="index")
    df.index.name = "call_id"
    df.to_csv(CSV_FILE, encoding="utf-8")

if __name__ == "__main__":
    main()