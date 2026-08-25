FROM python:3.13-slim
# The published python:3.13-slim tag lags Debian's own security updates — a trivy scan on
# 2026-08-23 found 52 HIGH findings in OS packages, most with a fix already published. The base
# tag is only rebuilt when Python is released, so upgrading at build time is what actually gets
# the patches in.
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && apt-get clean \
 && rm -rf /var/lib/apt/lists/*
# `perl-base` carries three CRITICAL CVEs with no fix published upstream (CVE-2026-13221,
# CVE-2026-42496, CVE-2026-8376 as of 2026-08-23) and nothing in this image uses Perl — the
# application is Python, and no runtime path shells out to it. Debian marks it Essential, so the
# removal needs the force flags; verified afterwards that migrations run and the API serves.
# Reinstall it (`apt-get install perl-base`) if a future image ever needs a package whose
# maintainer scripts are written in Perl.
RUN dpkg --purge --force-remove-essential --force-depends perl-base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY pyproject.toml ./
COPY src ./src
COPY alembic.ini ./
COPY migrations ./migrations
# pip is a build-time tool; nothing at runtime imports it. Leaving it behind kept its vendored
# copies of setuptools and msgpack in the image, and trivy reports those as HIGH
# (CVE-2025-47273, GHSA-6v7p-g79w-8964) even though no application code path touches them.
RUN pip install --no-cache-dir . \
 && pip uninstall -y pip setuptools wheel 2>/dev/null || true
EXPOSE 8000
# `--no-access-log`: the access line is emitted by CorrelationIdMiddleware instead, so it
# carries the correlation id and passes through structlog's redaction chain.
CMD ["uvicorn", "agenith.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
