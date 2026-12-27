# Rules for this project

- Work only inside this folder. Don't open the parent folder.
- Build only the step I ask for. Before any code, explain in plain words: the problem, why we need this part, and a simpler option. Then stop and wait for my OK.
- Keep the code short and easy to read. No extra features.
- Use `chat` and `embed` from `app/models.py` for every model call. Don't change that file.
- Use Qdrant in memory. No Docker and no new packages. These are already installed: boto3, qdrant-client, rank-bm25, langsmith, ragas, langchain-aws, langgraph, fastapi, uvicorn.
- Put `@traceable` from langsmith on the main functions, so we can see each step in LangSmith.
- Run everything with `uv run`. When the step is done, run the proof command and show me the output.
