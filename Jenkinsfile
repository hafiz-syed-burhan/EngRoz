// Jenkinsfile
// -----------
// Declarative pipeline for EngRoz. Assumes a Jenkins agent running
// on the same Ubuntu machine that also runs Docker, so the pipeline
// can build the image and redeploy the container directly with the
// `docker` and `docker compose` CLIs (no remote registry required
// for a single-VM deployment; swap the "Push image" stage in if you
// later move to a separate deploy host).

pipeline {
    agent any

    environment {
        IMAGE_NAME = "engroz"
        IMAGE_TAG  = "${env.BUILD_NUMBER}"
        COMPOSE_PROJECT = "engroz"
    }

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: "10"))
    }

    stages {

        stage("Checkout") {
            steps {
                checkout scm
            }
        }

        stage("Install & lint") {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install --no-cache-dir --upgrade pip
                    pip install --no-cache-dir -r requirements.txt
                    pip install --no-cache-dir pyflakes
                    pyflakes app || true
                '''
            }
        }

        stage("Build Docker image") {
            steps {
                sh "docker build -t ${IMAGE_NAME}:${IMAGE_TAG} -t ${IMAGE_NAME}:latest ."
            }
        }

        stage("Smoke test container") {
            steps {
                sh '''
                    docker run -d --rm --name engroz_smoke_test -p 8010:8000 ${IMAGE_NAME}:${IMAGE_TAG}
                    sleep 6
                    curl -f http://localhost:8010/health
                    docker stop engroz_smoke_test
                '''
            }
        }

        stage("Deploy") {
            steps {
                sh '''
                    docker compose -p ${COMPOSE_PROJECT} down || true
                    docker compose -p ${COMPOSE_PROJECT} up -d --build
                '''
            }
        }

        stage("Post-deploy health check") {
            steps {
                sh '''
                    sleep 8
                    curl -f http://localhost:8000/health
                '''
            }
        }
    }

    post {
        success {
            echo "EngRoz deployed successfully: build #${env.BUILD_NUMBER}"
        }
        failure {
            echo "Build failed - check the stage logs above."
        }
        always {
            sh "docker image prune -f || true"
        }
    }
}
