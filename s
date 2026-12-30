[1mdiff --git a/terraform/user_data.sh b/terraform/user_data.sh[m
[1mindex 3f01b4e..e9011f4 100644[m
[1m--- a/terraform/user_data.sh[m
[1m+++ b/terraform/user_data.sh[m
[36m@@ -2,7 +2,7 @@[m
 set -euxo pipefail[m
 [m
 dnf update -y[m
[31m-dnf install -y git python3 curl tar xfsprogs[m
[32m+[m[32mdnf install -y git python3 curl tar xfsprogs ansible-core[m
 [m
 systemctl enable --now amazon-ssm-agent || true[m
 [m
