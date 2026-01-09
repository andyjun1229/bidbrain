FROM python:3.11-slim

WORKDIR /app

COPY requirements-deploy.txt .
RUN pip install --no-cache-dir -r requirements-deploy.txt

COPY . .

CMD ["uvicorn", "main_v2_2:app", "--host", "0.0.0.0", "--port", "8000"]
