FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    git curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /repo

RUN pip install --no-cache-dir \
    pytest pytest-cov pytest-timeout hypothesis

CMD ["bash"]