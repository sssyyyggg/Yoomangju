pipeline {
    agent any

    environment {
        REGISTRY = 'jylee102'
        REGISTRY_CREDENTIALS = 'dockerhub-cred'
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Inject Env') {
            steps {
                withCredentials([file(credentialsId: 'yoomang-env', variable: 'ENV_FILE')]) {
                    sh 'cp $ENV_FILE .env'
                }
            }
        }

        stage('Build & Push Images') {
            steps {
                script {
                    docker.withRegistry('', REGISTRY_CREDENTIALS) {

                        def be = docker.build(
                            "${REGISTRY}/yoomang-be:latest",
                            "./be"
                        )
                        def fe = docker.build(
                            "${REGISTRY}/yoomang-fe:latest",
                            "--no-cache --pull ./fe"
                        )
                        def ai = docker.build(
                            "${REGISTRY}/yoomang-ai:latest",
                            "-f ./ai/Dockerfile ."
                        )

                        be.push()
                        fe.push()
                        ai.push()
                    }
                }
            }
        }

        stage('Deploy to EC2') {
            steps {
                sshagent(['ec2-ssh-key']) {
                    sh '''
                    scp -o StrictHostKeyChecking=no .env ubuntu@3.34.131.12:~/S14P31S102/.env

                    ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 "
                        cd ~/S14P31S102 &&
                        docker compose -f docker-compose.yaml --profile prod pull &&
                        docker compose -f docker-compose.yaml --profile prod up -d --force-recreate --remove-orphans &&

                        docker image prune -f
                    "
                    '''
                }
            }
        }

        stage('Run Data Scripts') {
            steps {
                sshagent(['ec2-ssh-key']) {
                    sh '''
                    ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 "
                        set -e

                        echo 'Waiting for FastAPI container...'
                        sleep 15

                        echo 'Running cluster recipe...'
                         docker exec yoomang-fastapi \
                            python /app/scripts/cluster/cluster_recipe.py

                        echo 'Running ingredient check...'
                        docker exec yoomang-fastapi \
                            python /app/scripts/simulation/ingredient_check.py
                    "
                    '''
                }
            }
        }

        stage('Health Check') {
            steps {
                sshagent(['ec2-ssh-key']) {
                    sh '''
                    ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 "
                        sleep 40 &&
                        curl -k -f https://yoomangju.kr/api/health &&
                        curl -k -f https://yoomangju.kr/ai/health
                    "
                    '''
                }
            }
        }
    }
}