FROM python:3.12-slim

ARG VERSION=dev
ARG BUILD_DATE

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV LANG=C.UTF-8
ENV TZ=Asia/Shanghai
ENV PYTHON_IN_DOCKER=PYTHON_IN_DOCKER
ENV VERSION=${VERSION}
ENV BUILD_DATE=${BUILD_DATE}

LABEL org.opencontainers.image.title="wuzhong_water" \
      org.opencontainers.image.description="吴中供水用水数据同步到 Home Assistant" \
      org.opencontainers.image.source="https://github.com/Poiig/wuzhong_water" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.created="${BUILD_DATE}"

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY scripts/ /app/scripts/

RUN mkdir -p /data

CMD ["python3", "scripts/main.py"]
