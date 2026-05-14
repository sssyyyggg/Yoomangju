def ENABLE_NOTIFY = true

def notify = { msg ->
    if (!ENABLE_NOTIFY) {
        echo "Notification skipped"
        return
    }

    withCredentials([string(credentialsId: 'mattermost-webhook', variable: 'MM_WEBHOOK')]) {
        sh """
        curl -X POST -H 'Content-Type: application/json' \
        --data '{"text":"${msg.replace('"','\\"').replace('\n','\\n')}"}' \
        ${MM_WEBHOOK}
        """
    }
}

def rollback = {
    sshagent(['ec2-ssh-key']) {
        sh """
        ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 '
            set -e

            if [ ! -f ~/S14P31S102/.deploy_version ]; then
                echo 'No deploy history found'
                exit 1
            fi

            PREV_TAG=\$(tail -n 2 ~/S14P31S102/.deploy_version | head -n 1)

            if [ -z "\$PREV_TAG" ]; then
                echo 'No rollback target'
                exit 1
            fi

            echo 'Rollback target:' \$PREV_TAG

            cd ~/S14P31S102 &&

            TAG=\$PREV_TAG docker compose -f docker-compose.yaml --profile prod pull &&
            TAG=\$PREV_TAG docker compose -f docker-compose.yaml --profile prod up -d --force-recreate --remove-orphans
        '

        ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 '
            sleep 20 &&
            curl -k -f https://yoomangju.kr/api/health &&
            curl -k -f https://yoomangju.kr/ai/health || {
                echo 'Rollback health check failed'
                exit 1
            }
        '
        """
    }
}

pipeline {
    agent any

    environment {
        REGISTRY = 'jylee102'
        REGISTRY_CREDENTIALS = 'dockerhub-cred'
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

                    env.GIT_BRANCH_NAME = env.GIT_BRANCH ?: "unknown"

                    env.GIT_REPO = sh(
                        script: "git config --get remote.origin.url",
                        returnStdout: true
                    ).trim()

                    env.TAG = "${env.BUILD_NUMBER}-${env.GIT_COMMIT_SHORT}"
                    echo "Generated TAG=${env.TAG}"
                }
            }
        }

        stage('Inject Env') {
            steps {
                withCredentials([file(credentialsId: 'yoomang-env', variable: 'ENV_FILE')]) {
                    sh """
                    cp $ENV_FILE .env
                    """
                }
            }
        }

        stage('Build & Push Images') {
            steps {
                script {
                    try {
                        docker.withRegistry('', REGISTRY_CREDENTIALS) {

                            echo "Build TAG=${env.TAG}"

                            def be = docker.build(
                                "${REGISTRY}/yoomang-be:${env.TAG}",
                                "--pull ./be"
                            )
                            def fe = docker.build(
                                "${REGISTRY}/yoomang-fe:${env.TAG}",
                                "--no-cache --pull ./fe"
                            )
                            def ai = docker.build(
                                "${REGISTRY}/yoomang-ai:${env.TAG}",
                                "--no-cache --pull -f ./ai/Dockerfile ."
                            )

                            be.push("${env.TAG}")
                            fe.push("${env.TAG}")
                            ai.push("${env.TAG}")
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
                    try {
                        sshagent(['ec2-ssh-key']) {
                            sh """
                            scp -o StrictHostKeyChecking=no .env ubuntu@3.34.131.12:~/S14P31S102/.env
                            scp -o StrictHostKeyChecking=no docker-compose.yaml \
                            ubuntu@3.34.131.12:~/S14P31S102/docker-compose.yaml

                            ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 "
                                cd ~/S14P31S102 &&

                                TAG=${env.TAG} docker compose -f docker-compose.yaml --profile prod pull &&
                                TAG=${env.TAG} docker compose -f docker-compose.yaml --profile prod up -d --force-recreate --remove-orphans &&

                                docker image prune -f
                            "
                            """
                        }
                    } catch (e) {
                        try {
                            rollback()
                            notify("🔴 배포 실패 → 자동 롤백 수행")
                        } catch (rollbackError) {
                            notify("🚨 롤백 실패\n```" + rollbackError.toString() + "```")
                        }
                        error("Deploy failed")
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

        stage('Warmup AI Model') {
            steps {
                sshagent(['ec2-ssh-key']) {
                    sh '''
                    ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 "
                        docker exec yoomang-fastapi python -c \\"from sentence_transformers import CrossEncoder; CrossEncoder('BAAI/bge-reranker-v2-m3')\\"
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
                            sh """
                            ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 '
                                set -e

                                echo "Checking Backend Health..."

                                BE_OK=false

                                for i in {1..30}; do
                                  if curl -k -f https://yoomangju.kr/api/health; then
                                    echo "BE healthy"
                                    BE_OK=true
                                    break
                                  fi

                                  echo "Waiting for BE..."
                                  sleep 10
                                done

                                if [ "\$BE_OK" = false ]; then
                                  echo "BE health check failed"
                                  exit 1
                                fi

                                echo "Checking AI Health..."

                                AI_OK=false

                                for i in {1..30}; do
                                  if curl -k -f https://yoomangju.kr/ai/health; then
                                    echo "AI healthy"
                                    AI_OK=true
                                    break
                                  fi

                                  echo "Waiting for AI..."
                                  sleep 10
                                done

                                if [ "\$AI_OK" = false ]; then
                                  echo "AI health check failed"
                                  exit 1
                                fi
                            '

                            ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 "
                                mkdir -p ~/S14P31S102 &&

                                printf '%s\n' '${env.TAG}' >> ~/S14P31S102/.deploy_version &&

                                tail -n 3 ~/S14P31S102/.deploy_version \
                                > ~/S14P31S102/.deploy_version.tmp &&

                                mv ~/S14P31S102/.deploy_version.tmp \
                                ~/S14P31S102/.deploy_version
                            "
                            """
                        }
                    } catch (e) {
                        try {
                            rollback()
                            notify("🔴 Health Check 실패 → 자동 롤백 수행")
                        } catch (rollbackError) {
                            notify("🚨 롤백 실패\n```" + rollbackError.toString() + "```")
                        }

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
            script {
                if (ENABLE_NOTIFY) {

                    withCredentials([string(credentialsId: 'mattermost-webhook', variable: 'MM_WEBHOOK')]) {
                        def status = currentBuild.currentResult
                        def isSuccess = (status == 'SUCCESS')

                        def icon = isSuccess ? '✅' : '❌'
                        def emoji = isSuccess ? ':jenkins_muscle:' : ':angry_jenkins_face:'
                        def statusText = isSuccess ? '성공' : '실패'

                        def branch = env.GIT_BRANCH_NAME ?: "unknown"
                        def commit = env.GIT_COMMIT_SHORT ?: "unknown"
                        def buildUrl = env.BUILD_URL
                        def buildNumber = env.BUILD_NUMBER

                        def repoUrl = (env.GIT_REPO ?: "").replace(".git", "")

                        def message = """
                        ${icon} **[Yoomangju CI/CD] 배포 ${statusText}**

                        ${emoji} 배포 결과: **${statusText}**
                        📦 서비스: yoomangju (BE / FE / AI)

                        🌿 브랜치: `${branch}`
                        🔖 커밋: `${commit}`

                        빌드 번호: [#${buildNumber}](${buildUrl})
                        """.stripIndent()

                        notify(message)
                    }

                } else {
                    echo "Notifications disabled"
                }
            }
        }
    }
}