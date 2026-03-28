FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir "numpy<2.0"

RUN pip install --no-cache-dir \
    torch==2.2.2 torchvision==0.17.2 \
    transformers==4.40.0 \
    "fastapi==0.110.0" "uvicorn==0.29.0" python-multipart \
    "jinja2==3.1.3" pillow scikit-learn joblib \
    reportlab \
    grpcio grpcio-tools protobuf

COPY src/ src/
COPY models/ models/

ENV PYTHONPATH=/app

EXPOSE 8000

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
