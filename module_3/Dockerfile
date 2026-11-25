FROM python:3.12-slim

WORKDIR /workspace

# --- Environment variables ---
# Prevent .pyc files and enable unbuffered output for cleaner container logs
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    # General HuggingFace cache inside the workspace so downloads persist when
    # /workspace is bind-mounted. The host folder shadows anything baked here.
    HF_HOME=/workspace/.cache/huggingface \
    # The embedding model is baked in OUTSIDE /workspace (see model pre-download
    # below) because the -v "$PWD":/workspace bind mount would hide anything
    # baked under /workspace at runtime.
    SENTENCE_TRANSFORMERS_HOME=/opt/models/sentence-transformers \
    HOST=0.0.0.0 \
    CLIENT_PORT=8502

# --- OS packages ---
# Core tools (curl, git, etc.) plus Module 3.2 diagnostics/build dependencies:
#   build-essential / python3-dev  — compile Python packages with C extensions
#   sqlite3                        — inspect SQLite DBs used by storage MCP server
#   jq                             — parse/pretty-print JSON from MCP responses
#   unzip / less / tree            — general file inspection
#   iproute2 / net-tools / lsof    — inspect listening ports and network state
#   dnsutils                       — DNS lookup inside the container
#   make                           — run Makefiles in lesson starter kits
RUN apt-get update && apt-get install -y \
    curl \
    git \
    bash \
    ca-certificates \
    nano \
    procps \
    nodejs \
    npm \
    gettext-base \
    build-essential \
    python3-dev \
    sqlite3 \
    jq \
    unzip \
    less \
    tree \
    iproute2 \
    net-tools \
    lsof \
    dnsutils \
    make \
    && rm -rf /var/lib/apt/lists/*

# --- Python packages ---
# Module 3.2 packages live in requirements.txt:
#   fastmcp / mcp          — local MCP server development
#   sqlite-vec / aiosqlite — persistent storage and vector search on SQLite
#   chromadb / sentence-transformers — local vector retrieval and embeddings
#   rank-bm25              — keyword fallback
#   pytest / httpx         — testing MCP servers and HTTP clients
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Verify critical Module 3.2 imports so the build fails fast on a bad package
# rather than surprising students at runtime.
RUN python3 -c "\
import fastmcp; \
import mcp; \
import aiosqlite; \
import chromadb; \
import sentence_transformers; \
import sklearn; \
import pydantic; \
import httpx; \
import rank_bm25; \
import sqlite_vec; \
print('All Module 3.2 imports OK')"

# --- Optional: pre-download the embedding model (all-MiniLM-L6-v2, ~90 MB) ---
# Why: the retrieval server loads this model at startup. On the internal Docker
# network (or any offline run) it cannot download it, so baking it in makes the
# lesson work without network access.
# To skip: docker build --build-arg PRELOAD_MODEL=false ...
# (the model will then download on first run, if the container has network access)
ARG PRELOAD_MODEL=true
RUN mkdir -p "$SENTENCE_TRANSFORMERS_HOME" && \
    if [ "$PRELOAD_MODEL" = "true" ]; then \
        python3 -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2'); print('Embedding model cached')"; \
    fi

# --- Node/npm agent tooling ---
# Claude Code is the primary agent harness for this course.
RUN npm install -g @anthropic-ai/claude-code

# OpenCode is supported as an alternative harness.
RUN npm install -g opencode-ai

# MCP servers for Slack and Gmail integrations.
RUN npm install -g @modelcontextprotocol/server-slack
RUN npm install -g @gongrzhe/server-gmail-autoauth-mcp

# The gmail MCP server's gaxios dependency bundles node-fetch v2, whose gunzip
# stream handling hits ERR_STREAM_PREMATURE_CLOSE against Google's APIs in some
# container network environments. Delegate its entry point to Node's native
# fetch instead, which does not share the bug.
RUN NODE_FETCH_ENTRY=/usr/local/lib/node_modules/@gongrzhe/server-gmail-autoauth-mcp/node_modules/node-fetch/lib/index.js && \
    { \
        echo "'use strict';"; \
        echo "module.exports = exports = globalThis.fetch;"; \
        echo "Object.defineProperty(exports, '__esModule', { value: true });"; \
        echo "exports.default = exports;"; \
        echo "exports.Headers = globalThis.Headers;"; \
        echo "exports.Request = globalThis.Request;"; \
        echo "exports.Response = globalThis.Response;"; \
        echo "exports.FetchError = Error;"; \
        echo "exports.AbortError = Error;"; \
    } > "$NODE_FETCH_ENTRY"

# Verify Node tooling versions (non-fatal for version flags, fatal for missing binaries).
RUN node --version && \
    npm --version && \
    (claude --version 2>/dev/null || claude version 2>/dev/null || echo "claude installed (no --version flag)") && \
    (opencode --version 2>/dev/null || opencode version 2>/dev/null || echo "opencode installed (no --version flag)")

# --- ngrok ---
RUN curl -sSL https://ngrok-agent.s3.amazonaws.com/ngrok.asc \
    | tee /etc/apt/trusted.gpg.d/ngrok.asc >/dev/null \
    && echo "deb https://ngrok-agent.s3.amazonaws.com buster main" \
    | tee /etc/apt/sources.list.d/ngrok.list \
    && apt-get update && apt-get install -y ngrok \
    && rm -rf /var/lib/apt/lists/*

# --- Claude Code configuration ---
RUN mkdir -p /root/.claude/skills
COPY .claude/ /root/.claude/skills/

RUN mkdir -p /root/.claude/agents
COPY .claude/agents/ /root/.claude/agents/

# Default settings + status line
COPY settings.json /root/.claude/settings.json
COPY statusline.sh /root/.claude/statusline.sh
RUN chmod +x /root/.claude/statusline.sh

# --- Workspace directory structure for Module 3.2 ---
# /workspace itself is typically bind-mounted, so these dirs may be shadowed
# at runtime. Creating them here ensures they exist in the image-only case
# and documents the expected layout for the lesson. Lesson starter files should
# live in the course repo, not only in the image.
# (mcp/ is the layout the lesson text uses; mcp-servers/ is kept per the image spec.)
RUN mkdir -p \
    /workspace/mcp/storage \
    /workspace/mcp/retrieval \
    /workspace/mcp-servers/storage \
    /workspace/mcp-servers/retrieval \
    /workspace/.memory/reference \
    /workspace/.cache/huggingface \
    /workspace/.cache/sentence-transformers \
    /workspace/docs \
    /workspace/tests \
    /memory/reference

# Bake the reference corpus into the image so the retrieval server works
# without a bind-mount. Mounting -v "$PWD/.memory":/memory at runtime
# will shadow this with a live corpus for development use.
COPY .memory/reference/ /memory/reference/

# --- Entrypoint ---
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# --- Shell quality-of-life for learners ---
RUN echo 'export PS1="ai-course:\w# "' >> /root/.bashrc && \
    echo 'alias ll="ls -alF"' >> /root/.bashrc && \
    echo 'alias la="ls -A"' >> /root/.bashrc && \
    echo 'alias l="ls -CF"' >> /root/.bashrc && \
    echo 'alias python="python3"' >> /root/.bashrc && \
    echo 'alias py="python3"' >> /root/.bashrc && \
    echo 'alias pip="pip3"' >> /root/.bashrc && \
    echo 'alias ports="lsof -i -P -n"' >> /root/.bashrc && \
    echo 'alias mcp-servers="find /workspace/mcp /workspace/mcp-servers -maxdepth 3 -type f 2>/dev/null | sort"' >> /root/.bashrc

ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["/bin/bash"]
