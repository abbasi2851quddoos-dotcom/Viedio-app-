FROM python:3.11-slim
RUN apt-get update && apt-get install -y ffmpeg imagemagick fonts-dejavu && rm -rf /var/lib/apt/lists/*
RUN sed -i 's/rights="none" pattern="@\*"/rights="read|write" pattern="@*"/' /etc/ImageMagick-6/policy.xml
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD gunicorn app:app --bind 0.0.0.0:${PORT:-10000} --timeout 600
