ARG NODE_BASE=node:24.22.3-alpine
FROM ${NODE_BASE}
RUN apk add --no-cache git python3 \
    && test "$(node -p process.arch)" = arm64 \
    && npm install -g @openai/codex@0.172.0 \
    && test "$(codex --version)" = "codex-cli 0.172.0"
COPY entrypoint.py /entrypoint.py
ENV HOME=/session CODEX_HOME=/session/.codex
WORKDIR /work
USER 1000:1000
ENTRYPOINT ["python3", "-I", "/entrypoint.py"]
