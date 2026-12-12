FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY sql ./sql
COPY config ./config
RUN pip install --no-cache-dir -e .
# Raw files are mounted at /app/data/raw, never baked into the image
ENV CIVICPULSE_DATA=/app/data
ENTRYPOINT ["python", "-m", "civicpulse"]
CMD ["rebuild"]
