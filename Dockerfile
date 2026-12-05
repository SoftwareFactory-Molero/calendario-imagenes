FROM flonchis-finance-backend:latest

RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libharfbuzz0b \
    libharfbuzz-subset0 \
    libfontconfig1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY calendario.py .

RUN chmod +x calendario.py

ENTRYPOINT ["python", "calendario.py"]
