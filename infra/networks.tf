// bridge
resource "docker_network" "pine_stage" {
  provider = docker.stage
  name     = "pine"
}

resource "docker_network" "pine" {
  provider = docker.prod
  name     = "pine"
}
