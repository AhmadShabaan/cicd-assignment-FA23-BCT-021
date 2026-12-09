pipeline {
  agent any
  options { timestamps(); disableConcurrentBuilds() }
  environment {
    APP_IMAGE = "assignment3-task-app:${BUILD_NUMBER}"
    TEST_IMAGE = "assignment3-selenium-tests:${BUILD_NUMBER}"
    DB_CONTAINER = "assignment3-db-${BUILD_NUMBER}"
    APP_CONTAINER = "assignment3-app-${BUILD_NUMBER}"
    SELENIUM_CONTAINER = "assignment3-selenium-${BUILD_NUMBER}"
    TEST_NETWORK = "assignment3-net-${BUILD_NUMBER}"
    APP_PORT = "5000"
  }
  stages {
    stage('Checkout') { steps { checkout scm } }
    stage('Code Linting') {
      steps {
        sh 'docker run --rm -v "$WORKSPACE:/src" -w /src python:3.12-slim sh -c "pip install --quiet flake8 && flake8 app/app.py tests/test_app.py --max-line-length=120 --statistics"'
      }
    }
    stage('Code Build') {
      steps {
        sh 'docker build -t "$APP_IMAGE" ./app'
        sh 'docker run --rm "$APP_IMAGE" python -m compileall -q /app'
      }
    }
    stage('Containerized Deployment') {
      steps {
        withCredentials([string(credentialsId: 'assignment3-db-password', variable: 'POSTGRES_PASSWORD')]) {
        sh '''docker network create "$TEST_NETWORK"
        docker run -d --name "$DB_CONTAINER" --network "$TEST_NETWORK" \
          -e POSTGRES_DB=taskdb -e POSTGRES_USER=taskuser -e POSTGRES_PASSWORD="$POSTGRES_PASSWORD" postgres:16-alpine
        for i in $(seq 1 30); do docker exec "$DB_CONTAINER" pg_isready -U taskuser -d taskdb && break; sleep 2; done
        docker exec "$DB_CONTAINER" pg_isready -U taskuser -d taskdb
        DB_PASSWORD_URL=$(python3 -c 'import os,urllib.parse; print(urllib.parse.quote(os.environ["POSTGRES_PASSWORD"], safe=""))')
        docker run -d --name "$APP_CONTAINER" --network "$TEST_NETWORK" -p "$APP_PORT:5000" \
          -e DATABASE_URL="postgresql+psycopg://taskuser:$DB_PASSWORD_URL@$DB_CONTAINER:5432/taskdb" "$APP_IMAGE"
        for i in $(seq 1 30); do
          if curl -fsS http://127.0.0.1:"$APP_PORT"/health; then break; fi
          if [ "$(docker inspect -f '{{.State.Running}}' "$APP_CONTAINER")" != true ]; then
            docker logs "$APP_CONTAINER" >&2
            exit 1
          fi
          sleep 2
        done
        curl -fsS http://127.0.0.1:"$APP_PORT"/health'''
        }
      }
    }
    stage('Containerized Selenium Testing') {
      steps {
        sh 'mkdir -p reports'
        sh 'docker build -t "$TEST_IMAGE" ./tests'
        sh 'docker run -d --name "$SELENIUM_CONTAINER" --network "$TEST_NETWORK" selenium/standalone-chrome:4.34.0'
        sh '''for i in $(seq 1 30); do docker exec "$SELENIUM_CONTAINER" curl -fsS http://localhost:4444/status && break; sleep 2; done'''
        sh 'APP_IP=$(docker inspect -f "{{range.NetworkSettings.Networks}}{{.IPAddress}}{{end}}" "$APP_CONTAINER"); docker run --rm --network "$TEST_NETWORK" -e BASE_URL=http://$APP_IP:5000 -e SELENIUM_URL=http://$SELENIUM_CONTAINER:4444/wd/hub -v "$WORKSPACE/reports:/reports" "$TEST_IMAGE"'
      }
      post { always { junit testResults: 'reports/report.xml', allowEmptyResults: true } }
    }
  }
  post {
    always {
      sh '''mkdir -p reports
      if [ ! -s reports/report.xml ]; then
        printf '%s\\n' '<testsuite name="Selenium" tests="0" failures="0" errors="0" skipped="0"></testsuite>' > reports/report.xml
      fi'''
      archiveArtifacts artifacts: 'reports/report.xml', allowEmptyArchive: true
      sh '''docker rm -f "$APP_CONTAINER" "$DB_CONTAINER" "$SELENIUM_CONTAINER" >/dev/null 2>&1 || true
      docker network rm "$TEST_NETWORK" >/dev/null 2>&1 || true'''
      script {
        if (env.EMAIL_TO?.trim()) {
          emailext to: env.EMAIL_TO,
            subject: "Jenkins #${BUILD_NUMBER}: ${currentBuild.currentResult}",
            body: "Build #${BUILD_NUMBER} finished with status ${currentBuild.currentResult}.\nBuild URL: ${BUILD_URL}",
            attachmentsPattern: 'reports/report.xml',
            attachLog: false
        } else {
          echo 'EMAIL_TO is not configured; skipping email notification.'
        }
      }
    }
  }
}
