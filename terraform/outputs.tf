output "alb_dns_name" {
  description = "Public DNS name of the OpsTask ALB"
  value       = aws_lb.app.dns_name
}

output "vpc_id" {
  description = "ID of the OpsTask VPC"
  value       = aws_vpc.main.id
}

output "public_subnet_ids" {
  description = "IDs of the public subnets"
  value       = aws_subnet.public[*].id
}

output "private_subnet_ids" {
  description = "IDs of the private subnets"
  value       = aws_subnet.private[*].id
}

output "ec2_instance_id" {
  description = "ID of the OpsTask EC2 instance"
  value       = aws_instance.app.id
}

output "ec2_private_ip" {
  description = "Private IP address of the OpsTask EC2 instance"
  value       = aws_instance.app.private_ip
}

output "db_volume_id" {
  description = "ID of the separate MariaDB EBS volume"
  value       = aws_ebs_volume.db.id
}
