# Obraz appky AthleteCoach pre server. Postaví sa príkazom: docker compose build (pozri README, kapitola Nasadenie)
FROM python:3.13-slim

# knižnice systému, ktoré potrebuje OpenCV (kreslenie a čítanie videa)
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
# PyTorch (pre detektor prekážok YOLO) len pre procesor: je oveľa menší ako verzia pre grafické karty
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r requirements.txt
COPY . .

# databáza a nahraté súbory sú v /app/data, ktorý je pripojený zvonka (volume), aby prežil novú verziu appky
ENV ATLETCOACH_DB=/app/data/atletcoach.db \
    ATLETCOACH_DATA=/app/data \
    ATLETCOACH_ZALOHY=/app/zalohy \
    HTTPS=1
EXPOSE 8000
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "4", "--timeout", "600", "wsgi:app"]
