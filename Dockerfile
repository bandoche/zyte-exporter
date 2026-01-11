FROM python:3.14-slim

WORKDIR /app
RUN pip install prometheus-client requests

COPY zyte_exporter.py .

EXPOSE 9188
CMD ["python", "zyte_exporter.py"]