# syntax=docker/dockerfile:1.7

ARG CUDA_VERSION=12.8.1
ARG CUDA_ARCHS="75;80;86;89;90;120"
ARG LLAMA_CPP_REF=b13608

# ---------------------------------------------------------------------------
# Stage 1: Build llama-server and rpc-server with CUDA + RPC support
# ---------------------------------------------------------------------------
FROM nvidia/cuda:${CUDA_VERSION}-devel-ubuntu22.04 AS llama-builder

ARG CUDA_ARCHS
ARG LLAMA_CPP_REF

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    ca-certificates \
    cmake \
    git \
    libcurl4-openssl-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src

RUN git init llama.cpp \
    && cd llama.cpp \
    && git remote add origin https://github.com/ggml-org/llama.cpp.git \
    && git fetch --depth 1 origin "${LLAMA_CPP_REF}" \
    && git checkout FETCH_HEAD

WORKDIR /src/llama.cpp

RUN RPC_TARGET="rpc-server" \
    && if [ -f tools/rpc/CMakeLists.txt ] && grep -q 'ggml-rpc-server' tools/rpc/CMakeLists.txt; then \
         RPC_TARGET="ggml-rpc-server"; \
       fi \
    && cmake -B build \
      -DCMAKE_BUILD_TYPE=Release \
      -DGGML_CUDA=ON \
      -DGGML_RPC=ON \
      -DCMAKE_CUDA_ARCHITECTURES="${CUDA_ARCHS}" \
      -DCMAKE_EXE_LINKER_FLAGS="-Wl,--allow-shlib-undefined" \
      -DLLAMA_BUILD_TESTS=OFF \
      -DLLAMA_BUILD_EXAMPLES=OFF \
      -DLLAMA_BUILD_SERVER=ON \
    && cmake --build build --config Release --target llama-server "${RPC_TARGET}" -j"$(nproc)" \
    && mkdir -p /opt/llamad/bin \
    && cp -L build/bin/llama-server /opt/llamad/bin/llama-server \
    && cp -L "build/bin/${RPC_TARGET}" /opt/llamad/bin/rpc-server \
    && ln -sf /opt/llamad/bin/rpc-server /opt/llamad/bin/ggml-rpc-server \
    && find build/bin -maxdepth 1 -name '*.so*' -exec cp -a {} /opt/llamad/bin/ \;

# ---------------------------------------------------------------------------
# Stage 2: Runtime image with CUDA runtime, Python 3.11+, and llamad-server
# ---------------------------------------------------------------------------
FROM nvidia/cuda:${CUDA_VERSION}-runtime-ubuntu22.04 AS runtime

ENV DEBIAN_FRONTEND=noninteractive \
    UV_PYTHON_INSTALL_DIR=/opt/python \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:/opt/llamad/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
    LD_LIBRARY_PATH="/opt/llamad/bin:/usr/local/nvidia/lib:/usr/local/nvidia/lib64" \
    LLAMA_SERVER_BIN="/opt/llamad/bin/llama-server" \
    RPC_SERVER_BIN="/opt/llamad/bin/rpc-server" \
    DB_PATH="/app/data/llamad.db"

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    libcurl4 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.6.14 /uv /usr/local/bin/uv
COPY --from=llama-builder /opt/llamad/bin /opt/llamad/bin

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project --python 3.11

COPY src ./src
RUN uv sync --frozen --no-dev --python 3.11 \
    && mkdir -p /app/data

EXPOSE 8080 9090 50052

ENTRYPOINT ["llamad"]
CMD ["coordinator"]
