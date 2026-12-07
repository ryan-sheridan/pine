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

---

# useful cli commands

- `aws configure list-profiles` will list profiles setup in your `~/.aws/credentials`
- `aws sts get-caller-identity --profile college-lab` will validate we are ready to work with these credentials

```bash
aws ec2 describe-instances \
  --profile my-profile \
  --query 'Reservations[].Instances[].[InstanceId,State.Name,InstanceType,Tags[?Key==`Name`].Value|[0],Placement.AvailabilityZone]' \
  --output table
```

this will list the instances we have currently deployed (the query is the reason i made this section)

```bash
----------------------------------------------------------------------------
|                             DescribeInstances                            |
+----------------------+----------+-----------+-------------+--------------+
|  i-09aca87ec6e8c1b1c |  running |  t3.micro |  pine-stage |  us-east-1d  |
|  i-0476a76fdb21d28a8 |  running |  t3.micro |  pine-prod  |  us-east-1d  |
+----------------------+----------+-----------+-------------+--------------+
```

as we can see we have 2 instances running for this project, stage and prod

when first using EC2, stage was setup manually through the dashboard, in the next commit I want to describe it using terraform just like prod

```bash
aws ec2 stop-instances \
  --instance-ids i-0123456789abcdef0 \
  --profile my-profile
```

stop the instance

```bash
aws ec2 wait instance-stopped \
  --instance-ids i-0123456789abcdef0 \
  --profile my-profile
```

wait until its stopped

```bash
aws ec2 describe-instances \
  --instance-ids i-0123456789abcdef0 \
  --profile my-profile \
  --query 'Reservations[].Instances[].[InstanceId,State.Name]' \
  --output table
```

validate it IS stopped

```bash
# terminate
aws ec2 terminate-instances \
  --instance-ids i-0123456789abcdef0 \
  --profile my-profile

# wait for termination
aws ec2 wait instance-terminated \
  --instance-ids i-0123456789abcdef0 \
  --profile my-profile

# verify termination/deletion
aws ec2 describe-instances \
  --instance-ids i-0123456789abcdef0 \
  --profile my-profile
```

instance should be reported as terminated, I only have to do this once, which is why I wont create a script to do so.
