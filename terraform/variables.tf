variable "aws_region" {
  description = "AWS region where OpsTask infrastructure will be created"
  type        = string
  default     = "eu-central-1"
}

variable "project_name" {
  description = "Project name used in resource names and tags"
  type        = string
  default     = "opstask"
}

variable "environment" {
  description = "Environment name such as dev or prod"
  type        = string
  default     = "dev"
}

variable "vpc_cidr" {
  description = "CIDR block for the OpsTask VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "private_subnet_cidrs" {
  description = "CIDR blocks for the private subnets"
  type        = list(string)
  default     = ["10.0.11.0/24", "10.0.12.0/24"]
}
variable "availability_zones" {
  description = "Availability Zones used by the network"
  type        = list(string)
  default     = ["eu-central-1a", "eu-central-1b"]
}

variable "public_subnet_cidrs" {
  description = "CIDR blocks for the public subnets"
  type        = list(string)
  default     = ["10.0.1.0/24", "10.0.2.0/24"]
}

variable "app_port" {
  description = "NodePort exposed by the OpsTask Kubernetes Service"
  type        = number
  default     = 30050
}
variable "instance_type" {
  description = "EC2 instance type for the OpsTask application"
  type        = string
  default     = "t3.small"
}

variable "db_volume_size" {
  description = "Size in GiB for the separate MariaDB EBS volume"
  type        = number
  default     = 10
}

