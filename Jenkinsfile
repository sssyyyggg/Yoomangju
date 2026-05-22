def ENABLE_NOTIFY = true
def SHOULD_BUILD = true

def notify = { msg ->
    if (!ENABLE_NOTIFY) {
        echo "Notification skipped"
        return
    }

    withCredentials([string(credentialsId: 'mattermost-webhook', variable: 'MM_WEBHOOK')]) {
        writeFile file: 'mattermost.json', text: groovy.json.JsonOutput.toJson([
            text: msg
        ])

        sh '''
        curl -X POST \
          -H "Content-Type: application/json" \
          --data @mattermost.json \
          $MM_WEBHOOK
        '''
    }
}

def rollback = {
    sshagent(['ec2-ssh-key']) {
        sh """
        ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 '
            set -euxo pipefail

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

            TAG=\$PREV_TAG docker compose -f docker-compose.yaml --profile prod pull yoomang-backend nginx &&
            TAG=\$PREV_TAG docker compose -f docker-compose.yaml --profile prod up -d --force-recreate yoomang-backend nginx
        '

        ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 '
            STATUS=\$(docker inspect --format='{{.State.Health.Status}}' yoomang-backend)

            if [ "\$STATUS" != "healthy" ]; then
                echo 'Rollback health check failed'
                exit 1
            fi
        '
        """
    }
}

def hasAppChanges() {

    if (!env.GIT_PREVIOUS_SUCCESSFUL_COMMIT) {
        echo "No previous successful commit found"
        return true
    }

    def changedFiles = sh(
        script: """
            git diff --name-only \
            ${env.GIT_PREVIOUS_SUCCESSFUL_COMMIT} \
            ${env.GIT_COMMIT}
        """,
        returnStdout: true
    ).trim()

    echo "Changed files: ${changedFiles}"

    return changedFiles
        .split('\n')
        .findAll { it?.trim() }
        .any {
            it.startsWith('be/') ||
            it.startsWith('fe/') ||
            it == 'docker-compose.yaml'
        }
}

pipeline {
    agent any

    options {
        disableConcurrentBuilds()
    }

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

        stage('Check Changes') {
            steps {
                script {
                    if (!hasAppChanges()) {
                        SHOULD_BUILD = false
                        currentBuild.result = 'NOT_BUILT'
                        echo 'No app changes detected'
                    }
                }
            }
        }

        stage('Inject Env') {
            when {
                expression { SHOULD_BUILD }
            }

            steps {
                withCredentials([file(credentialsId: 'yoomang-env', variable: 'ENV_FILE')]) {
                    sh """
                    cp $ENV_FILE .env
                    """
                }
            }
        }

        stage('Build & Push Images') {
            when {
                expression { SHOULD_BUILD }
            }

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

                            be.push("${env.TAG}")
                            fe.push("${env.TAG}")
                        }
                    } catch (e) {
                        notify("❌ Build 실패\n```" + e.toString() + "```")
                        error("Build failed")
                    }
                }
            }
        }

        stage('Deploy to EC2') {
            when {
                expression { SHOULD_BUILD }
            }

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

                                TAG=${env.TAG} docker compose -f docker-compose.yaml --profile prod pull yoomang-backend nginx &&
                                TAG=${env.TAG} docker compose -f docker-compose.yaml --profile prod up -d --force-recreate  yoomang-backend nginx
                            "
                            """
                        }
                    } catch (e) {
                        sshagent(['ec2-ssh-key']) {
                            sh """
                                ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 "
                                    docker logs --tail 100 yoomang-backend || true
                                "
                            """
                        }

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

        stage('Health Check') {
            when {
                expression { SHOULD_BUILD }
            }

            steps {
                script {
                    try {
                        sshagent(['ec2-ssh-key']) {
                            sh """
                            ssh -o StrictHostKeyChecking=no ubuntu@3.34.131.12 '
                                set -euxo pipefail

                                echo "Checking Backend Health..."

                                BE_OK=false

                                for i in {1..30}; do
                                  STATUS=\$(docker inspect --format='{{.State.Health.Status}}' yoomang-backend)

                                  if [ "\$STATUS" = "healthy" ]; then
                                    echo "BE healthy"
                                    BE_OK=true
                                    break
                                  fi

                                  echo "Current status: \$STATUS"
                                  sleep 10
                                done

                                if [ "\$BE_OK" = false ]; then
                                  echo "BE health check failed"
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
                if (currentBuild.currentResult == 'NOT_BUILT') {
                    echo "Skipping notification for NOT_BUILT"
                    return
                }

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
                        📦 서비스: yoomangju (BE / FE)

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