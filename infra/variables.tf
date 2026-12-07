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
