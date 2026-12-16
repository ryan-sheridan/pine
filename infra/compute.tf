// describe our ec2 instances
resource "aws_instance" "pine" {
  ami                         = data.aws_ami.ubuntu.id
  instance_type               = var.instance_type
  key_name                    = aws_key_pair.pine.key_name
  vpc_security_group_ids      = [aws_security_group.pine.id]
  subnet_id                   = sort(data.aws_subnets.default.ids)[0]
  associate_public_ip_address = true

  root_block_device {
    volume_size = 16
    volume_type = "gp3"
  }

  // grab docker on boot and pull the pine image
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

    # wait for pinedb before starting the app
    for i in $(seq 1 120); do
      docker network inspect pine >/dev/null 2>&1 && break
      sleep 5
    done

    docker pull ${var.image} || true
    docker rm -f pine || true
    docker run -d --name pine --restart unless-stopped --network pine \
      -e DATABASE_URL=postgresql://pine:pine@pine-db:5432/pine \
      -p 80:8000 ${var.image}
  EOF

  tags = {
    Name = "pine-${var.name}"
  }
}

// stage instance, same shape as prod
resource "aws_instance" "pine_stage" {
  ami                         = data.aws_ami.ubuntu.id
  instance_type               = var.instance_type
  key_name                    = aws_key_pair.pine.key_name
  vpc_security_group_ids      = [aws_security_group.pine_stage.id]
  subnet_id                   = sort(data.aws_subnets.default.ids)[0]
  associate_public_ip_address = true

  root_block_device {
    volume_size = 16
    volume_type = "gp3"
  }

  // grab docker on boot and pull the pine image (DEBUG for swagger docs)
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

    for i in $(seq 1 120); do
      docker network inspect pine >/dev/null 2>&1 && break
      sleep 5
    done

    docker pull ${var.image} || true
    docker rm -f pine || true
    docker run -d --name pine --restart unless-stopped --network pine \
      -e DEBUG=true \
      -e DATABASE_URL=postgresql://pine:pine@pine-db:5432/pine \
      -p 80:8000 ${var.image}
  EOF

  tags = {
    Name = "pine-stage"
  }
}

// due to learner lab resetting our instance after 4 hours, this gives our EC2 a static IP
resource "aws_eip" "pine_stage" {
  instance = aws_instance.pine_stage.id
  domain   = "vpc"

  tags = {
    Name = "pine-stage"
  }
}

// due to learner lab resetting our instance after 4 hours, this gives our EC2 a static IP
resource "aws_eip" "pine" {
  instance = aws_instance.pine.id
  domain   = "vpc"

  tags = {
    Name = "pine-${var.name}"
  }
}
