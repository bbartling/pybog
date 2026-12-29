# syntax=docker/dockerfile:1
# Reproducible CDL engineering toolchain. Build from the repository root:
#   docker build -f toolchain/Dockerfile -t pybog-toolchain:dev .
# The base image, Node distribution and Modelica libraries are pinned in toolchain/lock.json.

FROM openmodelica/openmodelica:v1.26.3-minimal@sha256:1e9a0cc66843883ed69fef22c8715a77d5e7f0e8c8940aeeb6f3bbaed2065cd2

ARG NODE_VERSION=22.24.0
ARG NODE_SHA256=d97f6cf3dcda8aac8401ffc168b0e6b6debb387a10816752e40e4bc88de33fa2
ARG MODELICA_JSON_COMMIT=9f6ec3daa095189ba5f1b1860a07bb40ec68990a
ARG PYBOG_REVISION=unknown

LABEL org.opencontainers.image.title="pybog-toolchain" \
      org.opencontainers.image.description="OpenModelica, Modelica libraries, modelica-json and PyBog for CDL to Niagara builds" \
      org.opencontainers.image.source="https://github.com/bbartling/pybog" \
      org.opencontainers.image.revision="${PYBOG_REVISION}" \
      org.opencontainers.image.licenses="MIT"

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates curl git python3 python3-pip python3-venv xz-utils \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL -o /tmp/node.tar.xz "https://nodejs.org/dist/v${NODE_VERSION}/node-v${NODE_VERSION}-linux-x64.tar.xz" \
    && echo "${NODE_SHA256}  /tmp/node.tar.xz" | sha256sum -c - \
    && tar -xJf /tmp/node.tar.xz -C /usr/local --strip-components=1 \
    && rm /tmp/node.tar.xz \
    && node --version

COPY toolchain/lock.json toolchain/install_profile.py /opt/pybog/
RUN python3 /opt/pybog/install_profile.py /opt/pybog/lock.json /opt/pybog/profiles /tmp/library-cache \
    && rm -rf /tmp/library-cache

COPY toolchain/modelica-json.package-lock.json /tmp/modelica-json.package-lock.json
RUN git clone --filter=blob:none https://github.com/lbl-srg/modelica-json.git /opt/modelica-json \
    && git -C /opt/modelica-json checkout --detach "${MODELICA_JSON_COMMIT}" \
    && test "$(git -C /opt/modelica-json rev-parse HEAD)" = "${MODELICA_JSON_COMMIT}" \
    && cp /tmp/modelica-json.package-lock.json /opt/modelica-json/package-lock.json \
    && cd /opt/modelica-json \
    && npm ci --no-audit --no-fund \
    && npm prune --omit=dev \
    && printf '%s\n' "${MODELICA_JSON_COMMIT}" > /opt/pybog/modelica-json.COMMIT \
    && rm -rf /opt/modelica-json/.git /root/.npm /tmp/modelica-json.package-lock.json

COPY pyproject.toml README.md LICENSE LICENSE-modelica-buildings.html MANIFEST.in /tmp/pybog-src/
COPY src /tmp/pybog-src/src
RUN python3 -m venv /opt/pybog/venv \
    && /opt/pybog/venv/bin/pip install --no-cache-dir /tmp/pybog-src \
    && rm -rf /tmp/pybog-src

COPY tools/bogcheck /opt/pybog/bogcheck
COPY docs/bench-pilot.md docs/pilot-agent.md /opt/pybog/
COPY toolchain/Test-PyBogNiagara.ps1 toolchain/verify.py toolchain/smoke.py toolchain/sbom.py toolchain/entrypoint.sh /opt/pybog/
COPY toolchain/examples /opt/pybog/examples
COPY examples/cdl_bogs/making_cdl/PyBogExamples /opt/pybog/examples/PyBogExamples

RUN useradd --create-home --uid 10001 --shell /bin/bash pybog \
    && mkdir -p /work \
    && chown pybog:pybog /work \
    && chmod 755 /opt/pybog/entrypoint.sh

ENV PATH="/opt/pybog/venv/bin:${PATH}" \
    PYBOG_PROFILE=buildings14 \
    PYBOG_TOOLCHAIN_LOCK=/opt/pybog/lock.json \
    HOME=/home/pybog

USER pybog
WORKDIR /work
ENTRYPOINT ["/opt/pybog/entrypoint.sh"]
CMD ["python3", "/opt/pybog/smoke.py"]
