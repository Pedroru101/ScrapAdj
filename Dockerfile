FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar scripts desde src/
COPY src/scrape_distribuido.py .
COPY src/consolidar_empresas.py .

# Comando principal
CMD ["python", "scrape_distribuido.py"]
