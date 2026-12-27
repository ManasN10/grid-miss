FROM apache/airflow:3.4.1-python3.13
# The project lives in its own environment, so its packages never fight Airflow's.
USER root
RUN mkdir -p /opt/gridmiss && chown airflow /opt/gridmiss
USER airflow
COPY pyproject.toml uv.lock /tmp/project/
RUN cd /tmp/project && UV_PROJECT_ENVIRONMENT=/opt/gridmiss uv sync --frozen --no-dev --no-cache
