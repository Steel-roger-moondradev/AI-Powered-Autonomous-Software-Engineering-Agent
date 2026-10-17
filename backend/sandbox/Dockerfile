
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN useradd --create-home --uid 10001 sandbox

WORKDIR /workspace

USER 10001:10001

CMD ["python", "-m", "pytest", "-q"]
