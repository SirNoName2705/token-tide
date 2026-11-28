FROM python:3.13-slim-trixie AS providers
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /downloads
RUN curl -fLsS --retry 3 -o ttyd https://github.com/tsl0922/ttyd/releases/download/1.7.7/ttyd.x86_64 \
 && echo '8a217c968aba172e0dbf3f34447218dc015bc4d5e59bf51db2f2cd12b7be4f55  ttyd' | sha256sum -c - && install ttyd /usr/local/bin/ttyd
RUN curl -fLsS --retry 3 -o agy.tgz https://storage.googleapis.com/antigravity-public/antigravity-cli/1.5.18-6386224290725888/linux-x64/cli_linux_x64.tar.gz \
 && echo 'ef379ec869719112f696e8c7cfddf776618712e58fc38e53df80801d6528abb4677782c7c8778f9c09c9123fa44c2c32675d228c06f2a8f7a8f4214e75f5bb26  agy.tgz' | sha512sum -c - \
 && tar xzf agy.tgz antigravity && install antigravity /usr/local/bin/agy
RUN curl -fLsS --retry 3 -o codex.tgz https://github.com/openai/codex/releases/download/rust-v0.169.0/codex-x86_64-unknown-linux-musl.tar.gz \
 && echo '9af4d751fce183faedea629437d5252dbf458eeb04130cf4f97be844621ea985  codex.tgz' | sha256sum -c - \
 && tar xzf codex.tgz codex-x86_64-unknown-linux-musl && install codex-x86_64-unknown-linux-musl /usr/local/bin/codex

FROM python:3.13-slim-trixie
RUN apt-get update && apt-get install -y --no-install-recommends nginx-light ca-certificates git tzdata \
 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.7.5 /uv /usr/local/bin/uv
WORKDIR /opt/ttide
COPY README.md pyproject.toml uv.lock ./
COPY src/ttide src/ttide
RUN uv sync --locked --no-dev --no-editable && uv cache clean
COPY --from=providers /usr/local/bin/ttyd /usr/local/bin/agy /usr/local/bin/codex /usr/local/bin/
COPY icon.png haos/icon.png
COPY haos/ haos/
RUN chmod 755 haos/start haos/menu
ENV PATH="/opt/ttide/.venv/bin:${PATH}" HOME=/data/home CODEX_HOME=/data/home/.codex XDG_STATE_HOME=/data/state PYTHONUNBUFFERED=1
ENTRYPOINT ["/opt/ttide/haos/start"]
