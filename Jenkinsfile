pipeline {
    agent any
    def notify = null

    environment {
        REGISTRY = 'jylee102'
        REGISTRY_CREDENTIALS = 'dockerhub-cred'
        TAG = ''
    }

    stages {

        stage('Checkout') {
            steps {
                script {
                    checkout scm

                    env.GIT_COMMIT_SHORT = sh(
                        script: "git rev-parse --short HEAD",
                        returnStdout: true
                    ).trim()

                    env.GIT_BRANCH_NAME = sh(
                        script: "git rev-parse --abbrev-ref HEAD",
                        returnStdout: true
                    ).trim()

                    env.GIT_REPO = sh(
                        script: "git config --get remote.origin.url",
                        returnStdout: true
                    ).trim()

                    env.MR_NUMBER = sh(
                        script: "git log -1 --pretty=%s | grep -oE '#[0-9]+' | tr -d '#' || echo 'unknown'",
                        returnStdout: true
                    ).trim()

                    env.TAG = "${env.BUILD_NUMBER}-${env.GIT_COMMIT_SHORT}"
                }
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
                    notify = { msg ->
                        withCredentials([string(credentialsId: 'mattermost-webhook', variable: 'MM_WEBHOOK')]) {
                            sh """
                            curl -X POST -H 'Content-Type: application/json' \
                            -d '{"text": "${msg.replace("\n", "\\n")}"}' \
                            ${MM_WEBHOOK}
                            """
                        }
                    }

                    try {
                        docker.withRegistry('', REGISTRY_CREDENTIALS) {

                            def TAG = env.TAG

                            def be = docker.build(
                                "${REGISTRY}/yoomang-be:${TAG}",
                                "./be"
                            )
                            def fe = docker.build(
                                "${REGISTRY}/yoomang-fe:${TAG}",
                                "--no-cache --pull ./fe"
                            )
                            def ai = docker.build(
                                "${REGISTRY}/yoomang-ai:${TAG}",
                                "-f ./ai/Dockerfile ."
                            )

                            be.push("${TAG}")
                            fe.push("${TAG}")
                            ai.push("${TAG}")
                        }
                    } catch (e) {
                        notify("❌ Build 실패\n```" + e.toString() + "```")
                        error("Build failed")
                    }
                }
            }
        }

        stage('Deploy to EC2') {
            steps {
                script {
                    sshagent(['ec2-ssh-key']) {
                        sh """
                        scp -o StrictHostKeyChecking=no .env ubuntu@3.34.131.12:~/S14P31S102/.env

                        ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 '
                            cd ~/S14P31S102 &&
                            TAG=${env.TAG} docker compose -f docker-compose.yaml --profile prod pull &&
                            TAG=${env.TAG} docker compose -f docker-compose.yaml --profile prod up -d --force-recreate --remove-orphans &&

                            docker image prune -f
                        '
                        """
                    }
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
                script {
                    try {
                        sshagent(['ec2-ssh-key']) {
                            sh '''
                            ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 "
                                sleep 40 &&
                                curl -k -f https://yoomangju.kr/api/health &&
                                curl -k -f https://yoomangju.kr/ai/health
                            "
                            '''
                        }
                    } catch (e) {
                        notify("🔴 HealthCheck 실패\n```" + e.toString() + "```")
                        error("Health check failed")
                    }
                }
            }
        }
    }

    post {
        success {
            echo "✅ CI/CD Pipeline SUCCESS"
        }

        failure {
            echo "❌ CI/CD Pipeline FAILED"
        }

        always {
            withCredentials([string(credentialsId: 'mattermost-webhook', variable: 'MM_WEBHOOK')]) {
                script {
                    def status = currentBuild.currentResult
                    def isSuccess = (status == 'SUCCESS')

                    def icon = isSuccess ? '✅' : '❌'
                    def emoji = isSuccess ? ':jenkins_muscle:' : ':angry_jenkins_face:'
                    def statusText = isSuccess ? '성공' : '실패'

                    def branch = env.GIT_BRANCH_NAME ?: "unknown"
                    def commit = env.GIT_COMMIT_SHORT ?: "unknown"
                    def buildUrl = env.BUILD_URL
                    def buildNumber = env.BUILD_NUMBER

                    def repoUrl = env.GIT_REPO.replace(".git", "")

                    def mrLink = "N/A"
                    if (env.MR_NUMBER != "unknown") {
                        mrLink = "${env.GIT_REPO.replace('.git','')}/-/merge_requests/${env.MR_NUMBER}"
                    }

                    def message = """
                    ${icon} **[Yoomangju CI/CD] 배포 ${statusText}**

                    ${emoji} 배포 결과: **${statusText}**
                    📦 서비스: yoomangju (BE / FE / AI)

                    🌿 브랜치: `${branch}`
                    🔖 커밋: `${commit}`

                    🔀 MR: [${env.MR_NUMBER}](${mrLink})
                    🔗 MR 링크: ${mrLink}

                    🔢 빌드 번호: #${buildNumber}
                    🔗 Jenkins: ${buildUrl}
                    """.stripIndent()

                    sh """
                    curl -X POST -H 'Content-Type: application/json' \
                    -d '{"text": "${message.replace("\n", "\\n")}"}' \
                    ${MM_WEBHOOK}
                    """
                }
            }
        }
    }
}