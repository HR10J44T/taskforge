FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
# Build the repository at the exact recorded base commit (see task.toml: base_commit).
RUN git clone {{repo_url}} /app \
    && git checkout --detach {{base_commit}} \
    && test "$(git rev-parse HEAD)" = "{{base_commit}}"

RUN pip install --no-cache-dir -e . pytest
