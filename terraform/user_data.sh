#!/bin/bash
set -euxo pipefail

dnf update -y
dnf install -y git python3 tar xfsprogs ansible-core

systemctl enable --now amazon-ssm-agent || true

mkdir -p /opt/opstask
mkdir -p /var/lib/opstask-db
chown ec2-user:ec2-user /opt/opstask
DEVICE=""
for i in $(seq 1 60); do
  if [ -b /dev/sdf ]; then
    DEVICE="/dev/sdf"
    break
  fi

  if [ -b /dev/nvme1n1 ]; then
    DEVICE="/dev/nvme1n1"
    break
  fi

  sleep 2
done

if [ -z "$DEVICE" ]; then
  echo "Database EBS volume device was not found" >&2
  exit 1
fi

if ! blkid "$DEVICE" >/dev/null 2>&1; then
  mkfs.xfs "$DEVICE"
fi

UUID="$(blkid -s UUID -o value "$DEVICE")"

if ! grep -q "$UUID" /etc/fstab; then
  echo "UUID=$UUID /var/lib/opstask-db xfs defaults,nofail 0 2" >> /etc/fstab
fi

mountpoint -q /var/lib/opstask-db || mount /var/lib/opstask-db
chown ec2-user:ec2-user /var/lib/opstask-db
chmod 750 /var/lib/opstask-db

echo "OpsTask EC2 bootstrap completed"
git clone https://github.com/mohamedmeneam74/opstask-api.git /tmp/opstask-api
cd /tmp/opstask-api
ansible-playbook ansible/install-k3s.yaml
ansible-playbook ansible/deploy-opstask.yaml