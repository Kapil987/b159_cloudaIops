"""All settings in one place.

On your laptop: values come from the .env file.
On AgentCore:   there is no .env file. Keys come from SSM Parameter Store.
"""
import json
import os
from pathlib import Path

import boto3
from dotenv import load_dotenv
from langchain_aws import ChatBedrockConverse

load_dotenv(Path(__file__).parent.parent / ".env")

REGION = os.getenv("AWS_REGION") or "us-east-1"
MODEL_ID = os.getenv("MODEL_ID") or "us.amazon.nova-2-lite-v1:0"

# deploy.py sets KEYS_NAME on AgentCore. It is never set on your laptop.
if os.getenv("KEYS_NAME"):
    ssm = boto3.client("ssm", region_name=REGION)
    saved = ssm.get_parameter(Name=os.environ["KEYS_NAME"], WithDecryption=True)
    os.environ.update(json.loads(saved["Parameter"]["Value"]))

# Observability: with a LangSmith key, LangChain and LangGraph send every step to LangSmith.
os.environ["LANGSMITH_TRACING"] = "true" if os.getenv("LANGSMITH_API_KEY") else "false"
os.environ["LANGSMITH_PROJECT"] = os.getenv("LANGSMITH_PROJECT") or "hr-agent"


def get_model(temperature: float) -> ChatBedrockConverse:
    return ChatBedrockConverse(model=MODEL_ID, region_name=REGION, temperature=temperature, max_tokens=2000)
