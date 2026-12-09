FROM flonchis-finance-backend:latest

WORKDIR /app

COPY calendario.py .

RUN chmod +x calendario.py

ENTRYPOINT ["python", "calendario.py"]
