FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV LANG=C.UTF-8
ENV TZ=Asia/Shanghai
ENV PYTHON_IN_DOCKER=PYTHON_IN_DOCKER

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY scripts/ /app/scripts/

RUN mkdir -p /data

CMD ["python3", "scripts/main.py"]
