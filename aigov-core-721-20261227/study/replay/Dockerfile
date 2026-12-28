FROM python:3.12.16-slim-trixie@sha256:c0f2c86bffc717a7b42cb53ff6022ff5f51f25f355ef496fca4b06b316e78fcd
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN mkdir -p /etc/postgresql-common && printf 'create_main_cluster = false\n' > /etc/postgresql-common/createcluster.conf && \
    apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends postgresql-17 && \
    useradd -m -u 15001 review && /usr/lib/postgresql/17/bin/postgres --version
COPY requirements.constraints.txt /opt/constraints.txt
RUN python -m pip download --only-binary=:all: --no-deps --disable-pip-version-check --no-cache-dir -d /opt/wheels -r /opt/constraints.txt && \
    printf '[global]\nno-index = true\nfind-links = /opt/wheels\nonly-binary = :all:\n' > /etc/pip.conf
USER 15001:15001
WORKDIR /tmp
