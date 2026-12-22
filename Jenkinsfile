// Jenkins runs in a container and drives the EC2 host's Docker daemon through the
// mounted socket. Workspace paths do not exist on the host, so files are moved with
// "docker cp" instead of bind mounts.
pipeline {
  agent any
  options { timestamps(); disableConcurrentBuilds() }
  triggers { githubPush() }
  environment {
    APP_IMAGE = "assignment3-task-app:${BUILD_NUMBER}"
    TEST_IMAGE = "assignment3-selenium-tests:${BUILD_NUMBER}"
    // Fixed names: the deployment stays up after the build and the next build replaces it.
    DB_CONTAINER = "assignment3-db"
    APP_CONTAINER = "assignment3-app"
    APP_NETWORK = "assignment3-net"
    LINT_CONTAINER = "assignment3-lint-${BUILD_NUMBER}"
    SELENIUM_CONTAINER = "assignment3-selenium-${BUILD_NUMBER}"
    TEST_CONTAINER = "assignment3-tests-${BUILD_NUMBER}"
    APP_PORT = "5000"
  }
  stages {
    stage('Checkout') {
      steps {
        checkout scm
        sh 'rm -rf reports && mkdir -p reports'
      }
    }
    stage('Code Linting') {
      steps {
        sh '''docker create --name "$LINT_CONTAINER" -w /src python:3.12-slim \
          sh -c "pip install --quiet --root-user-action=ignore flake8 && flake8 app/app.py tests/test_app.py --max-line-length=120 --statistics --tee --output-file=/tmp/flake8.txt"
        docker cp . "$LINT_CONTAINER:/src"
        status=0
        docker start -a "$LINT_CONTAINER" || status=$?
        docker cp "$LINT_CONTAINER:/tmp/flake8.txt" reports/flake8.txt || true
        [ "$status" -eq 0 ] && echo "flake8: no issues found" | tee -a reports/flake8.txt
        exit "$status"'''
      }
      post { always { archiveArtifacts artifacts: 'reports/flake8.txt', allowEmptyArchive: true } }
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
          sh '''docker rm -f "$APP_CONTAINER" "$DB_CONTAINER" >/dev/null 2>&1 || true
          docker network inspect "$APP_NETWORK" >/dev/null 2>&1 || docker network create "$APP_NETWORK"
          docker run -d --restart unless-stopped --name "$DB_CONTAINER" --network "$APP_NETWORK" \
            -e POSTGRES_DB=taskdb -e POSTGRES_USER=taskuser -e POSTGRES_PASSWORD postgres:16-alpine
          for i in $(seq 1 30); do docker exec "$DB_CONTAINER" pg_isready -h 127.0.0.1 -U taskuser -d taskdb && break; sleep 2; done
          docker exec "$DB_CONTAINER" pg_isready -h 127.0.0.1 -U taskuser -d taskdb
          set +x
          DB_PASSWORD_URL=$(docker run --rm -e POSTGRES_PASSWORD "$APP_IMAGE" \
            python -c 'import os,urllib.parse; print(urllib.parse.quote(os.environ["POSTGRES_PASSWORD"], safe=""))')
          export DATABASE_URL="postgresql+psycopg://taskuser:$DB_PASSWORD_URL@$DB_CONTAINER:5432/taskdb"
          set -x
          docker run -d --restart unless-stopped --name "$APP_CONTAINER" --network "$APP_NETWORK" \
            -p "$APP_PORT:5000" -e DATABASE_URL "$APP_IMAGE"'''
        }
        // Host networking checks the published port itself; /health also queries the database.
        sh '''docker run --rm --network host curlimages/curl:8.11.1 -fsS --retry 30 --retry-delay 2 --retry-all-errors \
          "http://127.0.0.1:$APP_PORT/health" || { docker logs "$APP_CONTAINER"; exit 1; }'''
      }
    }
    stage('Containerized Selenium Testing') {
      steps {
        sh 'docker build -t "$TEST_IMAGE" ./tests'
        sh 'docker run -d --shm-size=1g --name "$SELENIUM_CONTAINER" --network "$APP_NETWORK" selenium/standalone-chrome:4.34.0'
        sh '''for i in $(seq 1 30); do docker exec "$SELENIUM_CONTAINER" curl -fsS http://localhost:4444/status | grep -q '"ready": true' && break; sleep 2; done'''
        sh '''APP_IP=$(docker exec "$APP_CONTAINER" hostname -i); APP_IP=${APP_IP%% *}
        status=0
        docker run --name "$TEST_CONTAINER" --network "$APP_NETWORK" -e BASE_URL="http://$APP_IP:5000" \
          -e SELENIUM_URL="http://$SELENIUM_CONTAINER:4444/wd/hub" "$TEST_IMAGE" || status=$?
        docker cp "$TEST_CONTAINER:/reports/report.xml" reports/report.xml
        exit "$status"'''
      }
      post { always { junit testResults: 'reports/report.xml', allowEmptyResults: true } }
    }
  }
  post {
    always {
      sh '''mkdir -p reports
      if [ ! -s reports/report.xml ]; then
        printf '%s\\n' '<testsuite name="Selenium" tests="0" failures="0" errors="0" skipped="0"></testsuite>' > reports/report.xml
      fi
      docker rm -f "$LINT_CONTAINER" "$SELENIUM_CONTAINER" "$TEST_CONTAINER" >/dev/null 2>&1 || true'''
      archiveArtifacts artifacts: 'reports/report.xml', allowEmptyArchive: true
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
