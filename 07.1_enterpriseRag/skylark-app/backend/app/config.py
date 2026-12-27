from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    POSTGRES_DSN: str

    # Vector storage — chunk embeddings live in a self-hosted Qdrant
    # container, keyed by the same chunk_id UUID as the Postgres primary
    # key. See app/retrieval/vector_store.py. No API key needed for a
    # local/self-hosted instance (unlike Qdrant Cloud).
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_API_KEY: str = ""
    QDRANT_COLLECTION: str = "rag_chunks"

    # Redis — used for both caching and queueing (replaces SQS entirely).
    # See app/storage/queue.py (Redis Streams) and app/storage/cache.py
    # (plain key+TTL cache, also backs the embedding rate limiter).
    REDIS_URL: str = "redis://localhost:6379/0"
    INGESTION_STREAM: str = "ingestion_queue"
    INGESTION_CONSUMER_GROUP: str = "workers"

    # Bifrost: every model call goes through this gateway. The names after
    # "bedrock/" are aliases in bifrost-data/config.json.
    BIFROST_URL: str = "http://localhost:8080/v1"
    BIFROST_API_KEY: str = ""
    MODEL_FAMILY: Literal["nova", "claude"] = "nova"  # which model answers
    PLANNER_MODEL: str = "bedrock/nova-lite"  # small and fast, it only picks a route
    EMBEDDING_MODEL: str = "bedrock/embeddings_model"

    @property
    def GENERATION_MODEL(self) -> str:
        return f"bedrock/{self.MODEL_FAMILY}"

    AWS_REGION: str = "us-east-1"
    BEDROCK_GUARDRAIL_ID: str
    BEDROCK_GUARDRAIL_VERSION: str = "DRAFT"
    # Bedrock rerank calls go direct via boto3 (not through Bifrost) — see
    # app/retrieval/reranker.py and the RERANK_ENABLED toggle below.
    BEDROCK_RERANK_MODEL_ARN: str = "arn:aws:bedrock:us-east-1::foundation-model/amazon.rerank-v1:0"

    # --- Toggles ---------------------------------------------------------
    # Long-term memory: AWS Bedrock AgentCore. Off while AGENTCORE_MEMORY_ID is empty.
    MEMORY_BACKEND: Literal["agentcore"] = "agentcore"
    AGENTCORE_MEMORY_ID: str = ""

    # Reranking: off (candidates returned as-is) or on (Bedrock rerank
    # model, direct boto3 call). See app/retrieval/reranker.py.
    RERANK_ENABLED: bool = False

    # Feedback (thumbs up/down): the `feedback` table always exists
    # (schema.sql); this only gates whether POST /feedback and the
    # Streamlit buttons are active. See api.py, streamlit_app.py.
    FEEDBACK_ENABLED: bool = False

    AUTH0_DOMAIN: str
    AUTH0_CLIENT_ID: str
    AUTH0_CLIENT_SECRET: str
    AUTH0_CALLBACK_URL: str = "http://localhost:8501"
    # Must be exactly the claim name set in the Auth0 post-login Action.
    AUTH0_ROLES_CLAIM: str = "https://skylark-air/roles"

    # Signs our session tokens, see app/session.py. Use a long random value.
    SESSION_SECRET: str = Field(min_length=32)

    S3_BUCKET_NAME: str

    # FastAPI backend (api.py) — streamlit_app.py and pages/ call this
    # over HTTP instead of importing app/ modules directly.
    BACKEND_URL: str = "http://localhost:8000"

    class Config:
        env_file = ".env"
        # pydantic-settings defaults to extra="forbid" — rejecting any .env
        # key not declared as a field above. Vars read
        # elsewhere (LANGSMITH_*, BIFROST_ADMIN_*) legitimately live in .env,
        # so a strict 1:1 match here would break every time.
        extra = "ignore"


settings = Settings()  # crashes immediately at import time if a required var is missing
