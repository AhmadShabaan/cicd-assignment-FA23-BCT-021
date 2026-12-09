FROM python:3.12-slim
WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY test_app.py .
ENTRYPOINT ["pytest", "-v", "--junitxml=/reports/report.xml"]
