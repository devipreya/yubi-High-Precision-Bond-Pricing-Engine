FROM python:3.12.3-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/src
WORKDIR /app
COPY requirements.txt requirements-oracle.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
 && (pip install --no-cache-dir -r requirements-oracle.txt || echo "QuantLib oracle unavailable: oracle tests will skip")
COPY . .
EXPOSE 8000
# Default: tests + demo + benchmark (~30 s). Dashboard: docker run -p 8000:8000 <img> python -m bondengine serve --host 0.0.0.0
CMD ["sh", "-c", "python -m pytest tests -q && python -m bondengine demo"]
