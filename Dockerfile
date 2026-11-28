FROM python:3.13.3-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN mkdir /data && chown 10001:10001 /data
COPY src /app/src
USER 10001:10001
CMD ["python", "-m", "src.service"]
