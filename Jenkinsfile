pipeline {
    agent any

    environment {
        IMAGE_NAME = 'medomeneam/opstask-api'
        IMAGE_TAG = "build-${env.BUILD_NUMBER}"
    }

    stages {
        stage('Checkout') {
            when {
    expression { env.SKIP_BUILD != 'true' }
}
		steps {
                checkout scm
            }
        }
stage('Check Commit') {
    steps {
        script {
            def author = sh(
                script: "git log -1 --pretty=%an",
                returnStdout: true
            ).trim()

            def message = sh(
                script: "git log -1 --pretty=%B",
                returnStdout: true
            ).trim()

            env.SKIP_BUILD =
                (author == 'Jenkins CI' || message.contains('[skip ci]'))
                ? 'true'
                : 'false'

            echo "Commit author: ${author}"
            echo "Skip build: ${env.SKIP_BUILD}"
        }
    }
}
        stage('Build Image') {
when {
    expression { env.SKIP_BUILD != 'true' }
}
            steps {
                sh 'docker build -t ${IMAGE_NAME}:${IMAGE_TAG} .'
            }
        }
stage('Test') {
    when {
        expression { env.SKIP_BUILD != 'true' }
    }
    steps {
        sh '''
            python3 -m venv .venv-ci
            .venv-ci/bin/pip install -r requirements.txt -r requirements-dev.txt
            .venv-ci/bin/python -m pytest -q
        '''
    }
}
stage('Scan Image') {
	when {
    	expression { env.SKIP_BUILD != 'true' }
}   
 steps {
        sh '''
            trivy image \
              --no-progress \
              --severity HIGH,CRITICAL \
              --ignore-unfixed \
              --exit-code 1 \
              --timeout 15m \
              --skip-version-check \
              --scanners vuln \
              ${IMAGE_NAME}:${IMAGE_TAG}
        '''
    }
}

stage('Push Image') {
when {
    expression { env.SKIP_BUILD != 'true' }
}    
steps {
        withCredentials([
            usernamePassword(
                credentialsId: 'dockerhub-credentials',
                usernameVariable: 'DOCKERHUB_USERNAME',
                passwordVariable: 'DOCKERHUB_TOKEN'
            )
        ]) {
            sh '''
                echo "$DOCKERHUB_TOKEN" | docker login \
                  -u "$DOCKERHUB_USERNAME" \
                  --password-stdin

                docker push ${IMAGE_NAME}:${IMAGE_TAG}
                docker logout
            '''
        }
    }
}
stage('Update Kubernetes Manifest') {
when {
    expression { env.SKIP_BUILD != 'true' }
}   
 steps {
        withCredentials([
            usernamePassword(
                credentialsId: 'github-credentials',
                usernameVariable: 'GITHUB_USERNAME',
                passwordVariable: 'GITHUB_TOKEN'
            )
        ]) {
            sh '''
                git config user.name "Jenkins CI"
                git config user.email "jenkins@opstask.local"

                sed -i "s|image: medomeneam/opstask-api:.*|image: ${IMAGE_NAME}:${IMAGE_TAG}|" \
                  k8s/app-deployment.yaml

                git diff -- k8s/app-deployment.yaml
                git add k8s/app-deployment.yaml

                if git diff --cached --quiet; then
                    echo "Kubernetes manifest already uses ${IMAGE_TAG}"
                    exit 0
                fi

                git commit -m "Update OpsTask image to ${IMAGE_TAG} [skip ci]"
                git push \
                  https://${GITHUB_USERNAME}:${GITHUB_TOKEN}@github.com/mohamedmeneam74/opstask-api.git \
                  HEAD:main
            '''
        }
    }
}
    }
}
