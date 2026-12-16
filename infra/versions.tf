#   terraform init
#   AWS_PROFILE=college-lab terraform apply

terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.5"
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

provider "docker" {
  alias = "stage"
  host  = "ssh://ubuntu@${aws_eip.pine_stage.public_ip}"
}

provider "docker" {
  alias = "prod"
  host  = "ssh://ubuntu@${aws_eip.pine.public_ip}"
}
