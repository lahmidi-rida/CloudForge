FROM python:3.12-slim
WORKDIR /app
COPY service.py index.html ./
ENV CF_LOG=1 CF_BIND=0.0.0.0 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001:10001
EXPOSE 8800
HEALTHCHECK --interval=10s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8800/health',timeout=2)"
CMD ["python","service.py"]
