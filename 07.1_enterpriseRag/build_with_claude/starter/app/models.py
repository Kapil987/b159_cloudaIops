"""The only file that talks to Bedrock. Change MODEL_FAMILY in .env to switch models."""
import json
import os

import boto3
from botocore.config import Config
from dotenv import load_dotenv
from langsmith import traceable

load_dotenv()

MODELS = {
    "nova": os.getenv("NOVA_MODEL_ID", "us.amazon.nova-pro-v1:0"),
    "nova-lite": os.getenv("NOVA_LITE_MODEL_ID", "us.amazon.nova-2-lite-v1:0"),
    "claude": os.getenv("CLAUDE_MODEL_ID", "us.anthropic.claude-sonnet-4-6"),
}
CHAT_MODEL = MODELS[os.getenv("MODEL_FAMILY", "nova")]
JUDGE_MODEL = MODELS[os.getenv("JUDGE_FAMILY", "nova-lite")]
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL_ID", "amazon.titan-embed-text-v2:0")
REGION = os.getenv("AWS_REGION", "us-east-1")

# Retry short network failures and rate limits instead of crashing.
RETRY = Config(retries={"mode": "standard", "total_max_attempts": 8}, connect_timeout=5, read_timeout=60)
bedrock = boto3.client("bedrock-runtime", region_name=REGION, config=RETRY)


@traceable(run_type="llm")
def chat(system: str, user: str, model: str = CHAT_MODEL) -> str:
    # Converse has one format for every Bedrock model, so Nova and Claude need no separate code.
    response = bedrock.converse(
        modelId=model,
        system=[{"text": system}],
        messages=[{"role": "user", "content": [{"text": user}]}],
        inferenceConfig={"maxTokens": 500, "temperature": 0},
    )
    return response["output"]["message"]["content"][0]["text"]

# Sorts a message into one of the given options, e.g. to decide which route a question should take.
def choose(rules: str, message: str, options: list[str]) -> str:
    """Let the small, fast model pick one word. If its reply is not an option, use the first one."""
    reply = chat(rules, f"Message: {message}", model=MODELS["nova-lite"])
    word = reply.split()[0].strip("*.,:").lower()  # small models like to explain, so read only the first word
    return word if word in options else options[0]

# Turns text into a list of numbers (a vector) that captures its meaning, so we can search for similar text.
def embed(text: str) -> list[float]:
    response = bedrock.invoke_model(modelId=EMBEDDING_MODEL, body=json.dumps({"inputText": text}))
    return json.loads(response["body"].read())["embedding"]
