# Only the web page. The agent itself runs on AgentCore.
FROM python:3.13-slim

# Indian time, so "tomorrow" in the date picker is right
ENV TZ=Asia/Kolkata

WORKDIR /app
COPY requirements-ui.txt .
RUN pip install --no-cache-dir -r requirements-ui.txt

COPY app.py ui_style.py agent_arn.txt ./
COPY .streamlit/config.toml .streamlit/
COPY agent/step2_score.py agent/

# Do not run as root
RUN useradd --create-home hr
USER hr

EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
