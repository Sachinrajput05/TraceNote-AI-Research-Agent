FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ANSWER_MODE=extractive DATABASE_URL=sqlite:////data/research.db
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m -u 10001 researcher && mkdir /data && chown researcher /data
COPY app/ ./app/
COPY frontend/web/ ./frontend/web/
USER researcher
EXPOSE 8000
CMD ["python","-m","uvicorn","app.api:app","--host","0.0.0.0","--port","8000"]
