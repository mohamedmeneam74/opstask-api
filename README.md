# OpsTask API

OpsTask is a small task-management API used to demonstrate a complete DevOps delivery workflow: containerization, CI, image scanning, GitOps deployment to Kubernetes, and Prometheus/Grafana monitoring with alerting.

The application itself is intentionally simple. The focus of this project is the delivery and operations journey around it.

## Architecture

![OpsTask DevOps Architecture](docs/opstask-architecture.png)

```mermaid
flowchart LR
    Dev[Developer] -->|git push| GH[GitHub Repository]
    GH -->|webhook / polling| Jenkins[Jenkins CI]
    Jenkins -->|build image| Docker[Docker Image]
    Docker -->|Trivy scan| Scan[Security Report]
    Jenkins -->|push build-N tag| Hub[Docker Hub]
    Jenkins -->|update image tag in Git| GH
    GH -->|desired state| Argo[Argo CD]
    Argo -->|sync| K8s[Kubernetes Cluster]
    Hub -->|pull image| K8s

    subgraph K8s[Kubernetes - kubeadm]
        API[Flask API<br/>Deployment x2]
        DB[(MariaDB<br/>StatefulSet + PVC)]
        API --> DB
    end

    NodeExporter[Node Exporter] --> Prom[Prometheus]
    KSM[kube-state-metrics] --> Prom
    Kubelet[kubelet / cAdvisor] --> Prom
    Prom --> Grafana[Grafana Dashboard]
    Prom -->|firing alerts| AM[Alertmanager]
```

## What this project demonstrates

- Flask API backed by MariaDB
- Docker image built with a non-root user
- Docker Compose for local development with healthchecks and a named volume
- Kubernetes Deployment for the stateless API with readiness and liveness probes
- MariaDB as a StatefulSet with a PersistentVolumeClaim and headless Service
- Jenkins Pipeline triggered by a signed GitHub webhook that runs unit tests, builds, scans, pushes, and updates the Kubernetes manifest in Git
- Build-loop prevention so Jenkins manifest commits do not trigger endless builds
- Argo CD GitOps with automated sync, prune, and self-heal
- Prometheus, Grafana, and Alertmanager installed with Helm using kube-prometheus-stack
- A custom PrometheusRule alert for unavailable API replicas
- Secrets kept out of Git using `.gitignore` and example files
- Terraform design for AWS: two-AZ VPC, public ALB, private EC2, NAT Gateway, IAM Role, and a separate encrypted EBS volume for MariaDB data
- Hybrid EC2 bootstrap: User Data for base setup and EBS mounting, Ansible over SSM to install k3s and deploy the Kubernetes manifests
- Database secrets read from SSM Parameter Store at deploy time instead of being committed to Git

## Repository structure

```text
.
├── app/
│   └── app.py
├── ansible/
│   ├── inventory.ini
│   ├── prepare-worker.yaml
│   ├── install-k3s.yaml
│   └── deploy-opstask.yaml
├── argocd/
│   └── opstask-application.yaml
├── k8s/
│   ├── namespace.yaml
│   ├── configmap.yaml
│   ├── secret.example.yaml
│   ├── mariadb-service.yaml
│   ├── mariadb-statefulset.yaml
│   └── app-deployment.yaml
├── monitoring/
│   ├── values.yaml
│   └── opstask-alerts.yaml
├── terraform/
│   ├── versions.tf
│   ├── variables.tf
│   ├── main.tf
│   ├── outputs.tf
│   └── user_data.sh
├── docs/
│   └── opstask-architecture.png
├── tests/
│   ├── conftest.py
│   └── test_app.py
├── docs/
│   ├── opstask-architecture.png
│   ├── cloudwatch-dashboard.png
│   ├── ec2-running.png
│   └── alb.png
├── compose.yaml
├── Dockerfile
├── Jenkinsfile
├── requirements.txt
├── requirements-dev.txt
├── .env.example
└── README.md
```

Real secret files such as `.env` and `k8s/secret.yaml` are intentionally ignored by Git.

## Run locally with Docker Compose

Create a local environment file from the example and replace the placeholder passwords:

```bash
cp .env.example .env
nano .env
docker compose config -q
docker compose up --build -d
docker compose ps
```

Test the API:

```bash
curl http://localhost:5000/health
curl http://localhost:5000/tasks
curl -X POST http://localhost:5000/tasks \
  -H 'Content-Type: application/json' \
  -d '{"title":"first devops task"}'
curl http://localhost:5000/tasks
```

Stop the local stack without deleting database data:

```bash
docker compose down
```

Use `docker compose down -v` only when you intentionally want to delete the local database volume.

## Deploy to Kubernetes

Prerequisites:

- A Kubernetes cluster
- A default StorageClass, or update the manifests to use your StorageClass
- `kubectl` configured for the cluster

Create the real Secret file from the example and replace the placeholder values:

```bash
cp k8s/secret.example.yaml k8s/secret.yaml
nano k8s/secret.yaml
```

Apply the application resources:

```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml
kubectl apply -f k8s/mariadb-service.yaml
kubectl apply -f k8s/mariadb-statefulset.yaml
kubectl apply -f k8s/app-deployment.yaml
kubectl -n opstask get pods,svc,pvc
```

The API Service is exposed as NodePort `30050` in this learning environment:

```bash
curl http://<node-ip>:30050/health
curl http://<node-ip>:30050/tasks
```

## CI with Jenkins

The Jenkins Pipeline is triggered by a signed GitHub webhook on push. It:

1. Checks out the repository.
2. Runs the pytest unit tests in `tests/` with a mocked database connection. A test failure stops the Pipeline before any image is built.
3. Builds `medomeneam/opstask-api:build-<BUILD_NUMBER>`.
4. Scans the image with Trivy as a blocking gate: fixable HIGH or CRITICAL vulnerabilities stop the Pipeline before push.
5. Pushes the image to Docker Hub.
6. Updates the image tag in `k8s/app-deployment.yaml`.
7. Commits and pushes the manifest change back to GitHub.

Jenkins credentials are referenced by ID only:

- `dockerhub-credentials`
- `github-credentials`

A guard stage skips build stages when the latest commit was created by Jenkins CI or contains `[skip ci]`. This prevents the manifest-update commit from creating an endless build loop.

## GitOps with Argo CD

After Argo CD is installed in the cluster, apply the Application:

```bash
kubectl apply -f argocd/opstask-application.yaml
kubectl -n argocd get application opstask
```

Argo CD watches the `k8s/` directory in Git and keeps the cluster aligned with the desired state using automated sync, prune, and self-heal.

The placeholder file `k8s/secret.example.yaml` is explicitly excluded from Argo CD sync so it can never overwrite the real in-cluster Secret.

## Monitoring with Prometheus, Grafana, and Alertmanager

Monitoring is installed with Helm and the kube-prometheus-stack chart. The values in `monitoring/values.yaml` are sized for a small local cluster and use persistent storage for Prometheus, Grafana, and Alertmanager.

Create the Grafana admin Secret without committing the password:

```bash
kubectl create namespace monitoring
kubectl -n monitoring create secret generic grafana-admin \
  --from-literal=admin-user=admin \
  --from-literal=admin-password='<choose-a-strong-password>'
```

Install or upgrade the monitoring stack:

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm upgrade --install monitoring prometheus-community/kube-prometheus-stack \
  --version 96.9.1 \
  --namespace monitoring \
  -f monitoring/values.yaml \
  --wait --timeout 10m
kubectl apply -f monitoring/opstask-alerts.yaml
kubectl -n monitoring get pods,svc,pvc
```

Access the UIs through port-forwarding:

```bash
kubectl -n monitoring port-forward svc/monitoring-grafana 3000:80
kubectl -n monitoring port-forward svc/monitoring-kube-prometheus-prometheus 19090:9090
kubectl -n monitoring port-forward svc/monitoring-kube-prometheus-alertmanager 19093:9093
```

The custom alert `OpsTaskDeploymentUnavailable` fires when the OpsTask Deployment has fewer than two available replicas for more than one minute.

## AWS deployment with Terraform and Ansible

The `terraform/` directory contains the AWS infrastructure for running OpsTask on a single private EC2 instance behind a public Application Load Balancer. It was applied and verified live in `eu-north-1` on 29-30 December 2026, then the hourly resources were destroyed after testing to control cost.

Design summary:

- VPC across two Availability Zones with public and private subnets
- Internet Gateway for the public subnets and one NAT Gateway for private-subnet outbound traffic
- Application Load Balancer in the public subnets forwarding HTTP traffic to the EC2 NodePort `30050`
- Single EC2 instance in a private subnet with no public IP and no SSH ingress
- IAM Role and Instance Profile for SSM access and least-privilege reads of OpsTask parameters from SSM Parameter Store
- Separate encrypted EBS volume for MariaDB data, mounted by User Data and bound to the MariaDB PersistentVolumeClaim by Ansible
- User Data performs first-boot base setup, mounts the EBS volume, clones this repository, and runs the Ansible playbooks that install k3s and deploy the same Kubernetes manifests used locally, so a replacement instance comes up with the application running

Traffic path:

```text
User -> ALB :80 -> EC2 NodePort :30050 -> Kubernetes Service :5000 -> Flask Pod :5000
```

Before any live apply, create a budget alert, create the database parameters in SSM Parameter Store as SecureString values, and review the Terraform plan and hourly cost. NAT Gateway, ALB, EC2, Elastic IP, and EBS storage are billable resources. Learning resources should be destroyed the same day after verification.

On AWS, infrastructure monitoring uses a CloudWatch dashboard with EC2 `CPUUtilization` and ALB `HealthyHostCount`, `UnHealthyHostCount`, and `TargetResponseTime`, because the small learning instance is not sized for the full Prometheus/Grafana stack used locally.

![CloudWatch dashboard](docs/cloudwatch-dashboard.png)

![EC2 instance running](docs/ec2-running.png)

![Application Load Balancer](docs/alb.png)

Validate the code without creating resources:

```bash
cd terraform
terraform fmt
terraform init
terraform validate
```

## Verification performed

- Local Compose stack returned a healthy API and persisted tasks across container recreation.
- Kubernetes API and MariaDB Pods recovered after Pod deletion.
- MariaDB data persisted through the PVC after Pod recreation.
- Jenkins built and pushed versioned images and updated the Git manifest.
- Argo CD synced the application and corrected manual replica drift through self-heal.
- Prometheus targets were verified as up.
- A Grafana dashboard was created for available replicas, Pod restarts, CPU usage, and memory usage.
- The custom alert was observed firing in Prometheus, active in Alertmanager, and resolved after replicas returned to two.
- Five pytest unit tests pass locally and in the Jenkins Test stage.
- A signed GitHub webhook triggers the Pipeline on push, and the guard stage skips the manifest-update commit so builds do not loop.
- The Terraform plan was reviewed before apply (31 resources to add, none to change or destroy).
- The ALB `/health` endpoint returned database and status ok, a task was created through the ALB, and the task persisted after the MariaDB Pod was deleted and recreated on the separate EBS volume.
- A replacement EC2 instance deployed the application automatically from User Data and Ansible, and the CloudWatch dashboard showed one healthy target, zero unhealthy targets, and target response time.

## Security notes

- Real passwords and tokens are not committed to Git.
- `.env` and `k8s/secret.yaml` are ignored by Git.
- Example files contain placeholders only.
- Grafana reads its admin credentials from a Kubernetes Secret.
- Jenkins reads Docker Hub and GitHub credentials from the Jenkins Credentials Store.

For production, use a dedicated secrets manager such as HashiCorp Vault or a cloud secrets manager with External Secrets Operator, or use encrypted GitOps secrets with Sealed Secrets or SOPS.

## Current limitations

- This is a learning and portfolio environment, not a production platform.
- Storage uses local-path volumes, which are node-local.
- The API is exposed through NodePort instead of Ingress with TLS.
- The Flask application does not expose a `/metrics` endpoint yet, so monitoring currently covers Kubernetes and infrastructure metrics.
- Alertmanager has no external receiver configured yet, such as email, Slack, or PagerDuty.
- The AWS design uses one EC2 instance and one NAT Gateway, so it is not highly available.
- The AWS design is HTTP only until a domain and ACM certificate are added for HTTPS.

## Future improvements

- Add application metrics and RED dashboards for request rate, errors, and duration.
- Add Ingress, TLS, and a real domain.
- Add backup and restore procedures for MariaDB.
- Add NetworkPolicies and stricter RBAC.
- Configure Alertmanager receivers and routing by severity.
- Add EBS snapshots, scheduled MariaDB backups to S3, and a tested restore procedure.
- Move MariaDB to RDS and the workload to a managed Kubernetes service in a larger production-style project.

## Author

Mohamed Meneam
