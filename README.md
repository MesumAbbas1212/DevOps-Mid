# Assignment Submission Portal - CSC418 DevOps (Midterm + Lab Final)

**Student:** Mesum Abbas  
**Registration No:** FA23-BSE-048  
**Repository:** https://github.com/MesumAbbas1212/DevOps-Mid

## Overview
A Flask-based assignment submission portal that stores submissions in a JSON file inside a single configurable data directory. The project started as the GitHub Actions midterm and now includes a fully containerised Jenkins CI/CD pipeline for the Lab Final.

## Features
- Student submission form (Name, Registration Number, Assignment Title, Submission URL)
- Form validation (required fields and URL validation)
- Display of all submissions
- Persistent storage in `DATA_DIR/submissions.json`
- Pytest suite (3 tests) that writes only to isolated temporary storage
- Docker image and Docker Compose setup (portal + test service)
- Jenkins Pipeline (Pipeline script from SCM) that builds, tests with Docker and Compose, deploys and health-checks the portal
- GitHub webhook trigger through an ngrok tunnel
- Health-checked deployment using the Compose healthcheck

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DATA_DIR` | `./data` (host) / `/app/data` (container) | Directory that holds `submissions.json` |
| `PORT` | `5000` | Port the Flask server listens on (bound to `0.0.0.0`) |

## Running Locally

```bash
pip install -r requirements.txt
python app.py                 # http://localhost:5000
python -m pytest test_app.py -v
```

The tests use pytest's `tmp_path` and `monkeypatch` so they never touch the real `DATA_DIR/submissions.json`.

## Task 2 - Docker

Build the image:

```bash
docker build -t fa23-bse-048-portal:latest .
```

Create a named volume and start the portal:

```bash
docker volume create fa23-bse-048-portal-data
docker run -d --name fa23-bse-048-portal-task2 \
  -p 5000:5000 \
  -e DATA_DIR=/app/data -e PORT=5000 \
  -v fa23-bse-048-portal-data:/app/data \
  fa23-bse-048-portal:latest
```

Add a submission through the form (or `curl`), remove the container (`docker rm -f fa23-bse-048-portal-task2`), start a new container from the same image and volume, and the submission is still listed.

## Task 3 - Docker Compose

```bash
docker compose up -d --build          # builds image and starts the portal with the named volume
docker compose ps                     # portal should be healthy
docker compose run --rm test          # runs pytest inside a container built from the same image
docker compose down                   # stops portal, keeps the named volume and its data
```

`compose.yaml` defines:
- `portal`: builds the image, publishes `5000:5000`, mounts named volume `fa23-bse-048-portal-data` at `/app/data`, sets `DATA_DIR`/`PORT`, defines a healthcheck.
- `test`: uses the same image, runs `pytest`, isolated `DATA_DIR=/tmp/test-data`, has `profiles: ["test"]` so it only runs when explicitly requested.
- Named volume `fa23-bse-048-portal-data` so data survives container removal (only `docker compose down -v` deletes it).

## Jenkins Pipeline (Lab Final)

### Jenkins setup

Custom image (`docker/jenkins/Dockerfile`) extends `jenkins/jenkins:lts` with the Docker CLI, Docker Compose plugin, git, curl, the required Jenkins plugins and an init script that creates the pipeline job.

```bash
docker build -t fa23-bse-048-final-jenkins:latest -f docker/jenkins/Dockerfile docker/jenkins

docker volume create fa23-bse-048-final-jenkins-home

docker run -d --name fa23-bse-048-final-jenkins --user root \
  -p 18081:8080 -p 50001:50000 \
  --add-host=host.docker.internal:host-gateway \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -v fa23-bse-048-final-jenkins-home:/var/jenkins_home \
  -e JAVA_OPTS="-Djenkins.install.runSetupWizard=false" \
  fa23-bse-048-final-jenkins:latest
```

Jenkins: http://localhost:18081 (job `fa23-bse-048-final-pipeline`, Pipeline script from SCM, `Jenkinsfile` on `main`).

### GitHub webhook through ngrok

```bash
ngrok http 18081
```

GitHub repository webhook:
- Payload URL: `https://<ngrok-url>/github-webhook/`
- Content type: `application/json`
- Secret: empty
- Events: just the push event

### Pipeline stages (`Jenkinsfile`)

1. **Docker Version** - prints `docker version` and `docker compose version`.
2. **Build** - `docker build` tagging the image with the build number, commit SHA and `latest`.
3. **Test with Docker** - runs tests in a temporary container, copies out `reports/docker-junit.xml`, removes the container; a failing test exits non-zero and fails the build.
4. **Test with Compose** - `docker compose run` on the `test` service, copies out `reports/compose-junit.xml`, removes the container.
5. **Deploy** - only when both test stages passed: `docker compose up -d --no-build --force-recreate portal`.
6. **Verify Deployment Health** - waits until `docker inspect` reports `healthy` and `GET http://host.docker.internal:5000/` succeeds (bonus: health-checked deployment).

`post { always }` removes every temporary test container (by label, plus named containers) even after failed runs, publishes `reports/*.xml` as JUnit test results and archives them. If a test stage fails, the Deploy stage is skipped, leaving the previously running portal container and its data unchanged.

## Bonus - Docker Hub image with commit SHA tag

Add Jenkins credentials with ID `dockerhub-credentials` (Docker Hub username + access token). The pipeline can then push `$DOCKERHUB_USER/fa23-bse-048-portal:<GIT_COMMIT>` using `--password-stdin` inside `withCredentials`, so the credentials never appear in the Jenkinsfile or console output.

## Midterm CI (GitHub Actions)

The original `.github/workflows/ci.yml` still runs pytest on push, generates `test-report.json`, uploads it and sends the email/Pages artifacts when secrets are configured. See the midterm report for details.

## Test Cases
1. **Complete details and valid URL** - Submission saved and appears in list.
2. **Missing registration number** - Rejected with validation message, not saved.
3. **Invalid submission URL** - Rejected, not saved.
