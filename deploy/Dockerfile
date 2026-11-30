# RoadGuard AI on Hugging Face Spaces (free CPU tier)
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 user
WORKDIR /home/user/app
COPY requirements.txt .
# CPU-only PyTorch keeps the image small and the build fast
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r requirements.txt
COPY --chown=user . .
USER user
ENV ROADGUARD_DB=/tmp/roadguard.db ROADGUARD_MODEL=weights/best.pt YOLO_CONFIG_DIR=/tmp/ultralytics
EXPOSE 7860
# Fill the dashboard with sample Bengaluru data on each start (free storage resets on restart)
CMD python scripts/seed_demo.py --path /tmp/roadguard.db && \
    gunicorn -w 1 --threads 4 -t 300 -b 0.0.0.0:7860 app:app
