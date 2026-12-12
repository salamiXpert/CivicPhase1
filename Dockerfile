FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY sql ./sql
COPY config ./config
RUN pip install --no-cache-dir -e ".[dashboard]"
# Raw files are mounted at /app/data/raw, never baked into the image
ENV CIVICPULSE_DATA=/app/data
ENTRYPOINT ["python", "-m", "civicpulse"]
CMD ["rebuild"]
# Dashboard instead of the pipeline:
#   docker run -p 8501:8501 -v $PWD/data:/app/data -e DASHBOARD_PASSWORD=... --entrypoint streamlit civicpulse \
#       run src/civicpulse/dashboard.py --server.address 0.0.0.0
