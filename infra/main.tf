#   terraform init
#   AWS_PROFILE=college-lab terraform apply

terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project = "pine"
    }
  }
}

variable "name" {
  description = "Instance/environment name"
  type        = string
  default     = "prod"
}

variable "region" {
  description = "AWS region (AWS Academy is pinned to us-east-1)"
  type        = string
  default     = "us-east-1"
}

variable "instance_type" {
  type    = string
  default = "t3.micro"
}

variable "key_name" {
  type    = string
  default = "pine-deploy"
}

variable "ssh_public_key_file" {
  description = "Public key registered in AWS and used by CI"
  type        = string
  default     = "~/.ssh/stage_deploy.pub"
}

variable "image" {
  description = "Container image to run on boot"
  type        = string
  default     = "ghcr.io/ryan-sheridan/pine:stage"
}

data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
}

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-*-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

resource "aws_key_pair" "pine" {
  key_name   = var.key_name
  public_key = file(pathexpand(var.ssh_public_key_file))
}

resource "aws_security_group" "pine" {
  name        = "pine-${var.name}"
  description = "pine ${var.name}: SSH + HTTP(S)"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_instance" "pine" {
  ami                         = data.aws_ami.ubuntu.id
  instance_type               = var.instance_type
  key_name                    = aws_key_pair.pine.key_name
  vpc_security_group_ids      = [aws_security_group.pine.id]
  subnet_id                   = sort(data.aws_subnets.default.ids)[0]
  associate_public_ip_address = true

  root_block_device {
    volume_size = 8
    volume_type = "gp3"
  }

  user_data = <<-EOF
    #!/bin/bash
    set -euxo pipefail
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -y
    apt-get install -y docker.io
    systemctl enable --now docker
    for i in $(seq 1 30); do
      docker info >/dev/null 2>&1 && break
      sleep 2
    done
    usermod -aG docker ubuntu
    docker pull ${var.image} || true
    docker rm -f pine || true
    docker run -d --name pine --restart unless-stopped -p 80:8000 ${var.image}
  EOF

  tags = {
    Name = "pine-${var.name}"
  }
}

# Static address: survives stop/start, so the report URL keeps working.
resource "aws_eip" "pine" {
  instance = aws_instance.pine.id
  domain   = "vpc"

  tags = {
    Name = "pine-${var.name}"
  }
}

output "ip" {
  value = aws_eip.pine.public_ip
}

output "url" {
  value = "http://${aws_eip.pine.public_ip}/"
}

output "instance_id" {
  value = aws_instance.pine.id
}

output "ssh" {
  value = "ssh -i ~/.ssh/stage_deploy ubuntu@${aws_eip.pine.public_ip}"
}
