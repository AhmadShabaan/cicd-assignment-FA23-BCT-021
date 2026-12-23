# Assignment 3: Jenkins CI/CD with Docker and Selenium

A Flask task tracker backed by PostgreSQL, built and deployed by Jenkins, and checked by containerized Selenium tests.

## Contents
- `app/`: Flask app, template, dependencies, Dockerfile
- `tests/`: Selenium suite and test Dockerfile
- `Jenkinsfile`: lint, build, deploy, test, JUnit, archive, and email
- `docker-compose.yml`: local app + PostgreSQL stack
- `REPORT.md`: submission report and evidence checklist

## Run locally
Set `POSTGRES_PASSWORD` in your shell to a strong URL-safe local development value, install Docker and Compose v2, then run `docker compose up --build -d` here. Open `http://localhost:5000`. Stop with `docker compose down`; `docker compose down -v` also removes the database volume.

## Jenkins and AWS setup
On Ubuntu EC2 install Java, Jenkins LTS, Docker Engine, and Git. Install Git, Pipeline, Docker Pipeline, GitHub, JUnit, and Email Extension plugins. Configure a Pipeline from SCM job with script path `Jenkinsfile`. The Jenkins agent must be able to run Docker commands. In Jenkins, add a secret-text credential named `assignment3-db-password`; set the global `EMAIL_TO` environment variable to a real recipient and configure SMTP in Jenkins. The pipeline skips email when `EMAIL_TO` is unset. Store private-repository credentials in Jenkins, never in this repository.

Configure the GitHub job trigger, then add a webhook using the Jenkins URL followed by `/github-webhook/`, content type `application/json`, push event. Limit SSH/Jenkins ingress to trusted addresses and ensure GitHub can reach the Jenkins URL. The pipeline publishes port 5000. The app and database containers stay up after a build and the next build replaces them; lint and test containers are removed. Docker socket access is root-equivalent.

The pipeline has run successfully on EC2 through the Selenium stage. Email delivery still needs SMTP settings and `EMAIL_TO` in Jenkins.
This is a jenkins webhook test
