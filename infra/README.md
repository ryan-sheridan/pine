# pine - infra

IaC for the pine application on AWS, single EC2 instance running the app as a docker container, with a static IP.

## arch

- EC2 instance lives in `compute.tf` uses the latest ubuntu image. Associate with a public IP address and our subnet is the first default.
- Elastic IP `compute.tf` is our static IP address we can allocate to our instance. I want the same across start and stop cycles due to learner lab only giving us 4 hours at a time, and I dont want to keep changing GH CI variables.
- We describe security group in `security.tf` allowing only inbound SSH, HTTP and HTTPS connections, we are allowed to make any outbound connections.
- Key pair in `security.tf`, registered with AWS, used by CI and manual SSH.
- Latest ubuntu image + account's default VPC/subnets, stored in `data.tf`

## file layout

`versions.tf`: terraform provider requirements, AWS provider config, default tags
`variables.tf`: input variables, region, instance type, image, ssh key, etc.
`data.tf`: default VPC/subnets, latest ubuntu image
`security.tf`: key pair + security group
`compute.tf`: EC2 instance, EIP, `user_data` bootstrap
`outputs.tf`: ip, url, instance id, ssh command

## usage

make use of `terraform plan` before this

```
terraform init
AWS_PROFILE=college-lab terraform apply
```

region is pinned to `us-east-1`

## outputs

- `ip` - EIP (static)
- `url` - `http://<ip>/`
- `instance_id` - EC2 instance ID
- `ssh` - SSH command (`ssh -i ~/.ssh/stage_deploy ubuntu@<ip>`)
