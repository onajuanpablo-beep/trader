FROM mcr.microsoft.com/playwright/python:v1.49.0-noble

WORKDIR /home/jovyan/work
ENV PYTHONPATH=/home/jovyan/work
ENV PYTHONUNBUFFERED=1

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
