pipeline {
    agent any

    triggers {
        githubPush()
    }

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    environment {
        IMAGE_NAME = 'fa23-bse-048-portal'
        TEST_LABEL = 'fa23-bse-048.role=test'
    }

    stages {
        stage('Docker Version') {
            steps {
                sh '''
                    echo "=== Docker CLI and daemon version ==="
                    docker version
                    echo "=== Docker Compose version ==="
                    docker compose version
                '''
            }
        }

        stage('Build') {
            steps {
                sh '''
                    set -eu
                    rm -rf reports
                    mkdir -p reports
                    echo "Building image for commit ${GIT_COMMIT} (build ${BUILD_NUMBER})"
                    docker build \
                      --label "fa23-bse-048.component=portal" \
                      --label "fa23-bse-048.commit=${GIT_COMMIT}" \
                      -t "${IMAGE_NAME}:${BUILD_NUMBER}" \
                      -t "${IMAGE_NAME}:${GIT_COMMIT}" \
                      -t "${IMAGE_NAME}:latest" \
                      .
                    docker image ls "${IMAGE_NAME}"
                '''
            }
        }

        stage('Test with Docker') {
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    sh '''
                        set -eu
                        mkdir -p reports
                        rm -f reports/docker-junit.xml
                        docker rm -f "test-docker-${BUILD_NUMBER}" >/dev/null 2>&1 || true

                        set +e
                        docker run \
                          --name "test-docker-${BUILD_NUMBER}" \
                          --label "${TEST_LABEL}" \
                          -e DATA_DIR=/tmp/test-data \
                          "${IMAGE_NAME}:${BUILD_NUMBER}" \
                          python -m pytest test_app.py -v -o junit_suite_name=DockerTests --junitxml=/tmp/junit.xml
                        docker_status=$?
                        set -e

                        docker cp "test-docker-${BUILD_NUMBER}:/tmp/junit.xml" reports/docker-junit.xml >/dev/null 2>&1 || true
                        docker rm -f "test-docker-${BUILD_NUMBER}" >/dev/null 2>&1 || true
                        echo "Docker test container exit code: ${docker_status}"
                        exit ${docker_status}
                    '''
                }
            }
        }

        stage('Test with Compose') {
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    sh '''
                        set -eu
                        mkdir -p reports
                        rm -f reports/compose-junit.xml
                        docker rm -f "compose-test-${BUILD_NUMBER}" >/dev/null 2>&1 || true

                        set +e
                        docker compose run --no-deps --name "compose-test-${BUILD_NUMBER}" test \
                          python -m pytest test_app.py -v -o junit_suite_name=ComposeTests --junitxml=/tmp/compose-junit.xml
                        compose_status=$?
                        set -e

                        docker cp "compose-test-${BUILD_NUMBER}:/tmp/compose-junit.xml" reports/compose-junit.xml >/dev/null 2>&1 || true
                        docker rm -f "compose-test-${BUILD_NUMBER}" >/dev/null 2>&1 || true
                        echo "Compose test container exit code: ${compose_status}"
                        exit ${compose_status}
                    '''
                }
            }
        }

        stage('Deploy') {
            when {
                expression { return currentBuild.currentResult == 'SUCCESS' }
            }
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    sh '''
                        set -eu
                        docker compose up -d --no-build --force-recreate portal
                        docker compose ps
                    '''
                }
            }
        }

        stage('Verify Deployment Health') {
            when {
                expression { return currentBuild.currentResult == 'SUCCESS' }
            }
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    sh '''
                        set -eu
                        status="starting"
                        for i in $(seq 1 30); do
                          status=$(docker inspect --format '{{.State.Health.Status}}' fa23-bse-048-portal 2>/dev/null || echo missing)
                          echo "Health check attempt ${i}: ${status}"
                          if [ "${status}" = "healthy" ]; then
                            break
                          fi
                          sleep 2
                        done

                        if [ "${status}" != "healthy" ]; then
                          echo "Portal did not become healthy (last status: ${status})"
                          docker logs --tail 50 fa23-bse-048-portal || true
                          exit 1
                        fi

                        curl -fsS http://host.docker.internal:5000/ > /dev/null
                        echo "Portal is healthy and responding to HTTP requests on port 5000"
                    '''
                }
            }
        }
    }

    post {
        always {
            sh '''
                for c in $(docker ps -aq --filter "label=${TEST_LABEL}"); do
                  docker rm -f "$c" >/dev/null 2>&1 && echo "Removed test container $c" || echo "Could not remove $c"
                done
                docker rm -f "test-docker-${BUILD_NUMBER}" "compose-test-${BUILD_NUMBER}" >/dev/null 2>&1 || true
                echo "Temporary test containers cleaned up"
            '''
            junit testResults: 'reports/*.xml', allowEmptyResults: true, skipPublishingChecks: true
            archiveArtifacts artifacts: 'reports/*.xml', allowEmptyArchive: true
        }
        success {
            echo "Pipeline succeeded: ${IMAGE_NAME}:${GIT_COMMIT} was tested, deployed and verified healthy."
        }
        failure {
            echo "Pipeline failed: Deploy was skipped, so the previously running portal and its data were left unchanged."
        }
    }
}
