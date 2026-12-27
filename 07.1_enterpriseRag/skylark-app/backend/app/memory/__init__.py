"""
Long-term memory, stored in AWS Bedrock AgentCore. See agentcore_backend.py.
"""
from app.memory.agentcore_backend import recall_memory, save_memory

__all__ = ["recall_memory", "save_memory"]
