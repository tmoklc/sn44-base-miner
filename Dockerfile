ARG BASE_IMAGE=nvidia/cuda:12.2.2-runtime-ubuntu22.04
FROM ${BASE_IMAGE} AS base

USER root
ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        python3.11 python3.11-venv python3.11-distutils python3-pip \
        git curl wget \
        build-essential pkg-config libssl-dev \
        libglib2.0-0 libsm6 libxrender1 libxext6 \
        ffmpeg \
        yasm nasm libtool autoconf automake \
        libgtk2.0-dev libavcodec-dev libavformat-dev libswscale-dev \
    && rm -rf /var/lib/apt/lists/*

# Rust toolchain for Fiber's transitive Rust dependencies
ENV RUSTUP_HOME=/usr/local/rustup \
    CARGO_HOME=/usr/local/cargo \
    PATH=/usr/local/cargo/bin:$PATH
RUN curl https://sh.rustup.rs -sSf | sh -s -- -y --profile minimal && \
    rustc --version && cargo --version

# Create a Python virtual environment
WORKDIR /app
RUN python3.11 -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --upgrade pip

# ---------------------------------------------------------------------
# Build and test stage
# ---------------------------------------------------------------------
FROM base AS build
ENV PATH="/opt/venv/bin:$PATH"
WORKDIR /app

# Copy project files
COPY pyproject.toml /app/pyproject.toml
COPY src/ /app/src/
COPY models/baseline/ /app/models/baseline/
COPY tests/unit_tests/ /app/tests/unit_tests/

# Install project with test extras and run tests
RUN pip install -e '.[test]'
RUN pytest -q /app/tests/unit_tests

# ---------------------------------------------------------------------
# Final runtime stage
# ---------------------------------------------------------------------
FROM base AS final
ENV PATH="/opt/venv/bin:$PATH" PYTHONPATH=/app/src \
    BASE_MINER_STORAGE=/app/data
WORKDIR /app

# Copy application code and models
COPY --from=build /opt/venv /opt/venv
COPY --from=build /app/src/ /app/src/
COPY --from=build /app/models/ /app/models/

VOLUME ["/app/data"]
EXPOSE 8102
CMD ["python3.11","-m","uvicorn","main:app","--host","0.0.0.0","--port","8102","--log-level","info"]






