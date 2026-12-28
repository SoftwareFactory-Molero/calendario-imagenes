FROM flonchis-finance-backend:latest

WORKDIR /app

COPY calendario.py .

RUN pip install --no-cache-dir reportlab && chmod +x calendario.py

ENTRYPOINT ["python", "calendario.py"]
