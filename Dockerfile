FROM flonchis-finance-backend:latest

RUN apt-get update && apt-get install -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY calendario.py .

RUN chmod +x calendario.py

ENTRYPOINT ["python", "calendario.py"]
