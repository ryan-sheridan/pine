resource "docker_volume" "pine_db_stage" {
  provider = docker.stage
  name     = "pine-db"

  lifecycle {
    prevent_destroy = true
  }
}

resource "docker_container" "pine_db_stage" {
  provider = docker.stage
  name     = "pine-db"
  image    = "postgres:16-alpine"

  restart = "unless-stopped"

  env = [
    "POSTGRES_USER=pine",
    "POSTGRES_PASSWORD=pine",
    "POSTGRES_DB=pine",
  ]

  volumes {
    volume_name    = docker_volume.pine_db_stage.name
    container_path = "/var/lib/postgresql/data"
  }

  networks_advanced {
    name = docker_network.pine_stage.name
  }
}

resource "docker_volume" "pine_db" {
  provider = docker.prod
  name     = "pine-db"

  lifecycle {
    prevent_destroy = true
  }
}

resource "docker_container" "pine_db" {
  provider = docker.prod
  name     = "pine-db"
  image    = "postgres:16-alpine"

  restart = "unless-stopped"

  env = [
    "POSTGRES_USER=pine",
    "POSTGRES_PASSWORD=pine",
    "POSTGRES_DB=pine",
  ]

  volumes {
    volume_name    = docker_volume.pine_db.name
    container_path = "/var/lib/postgresql/data"
  }

  networks_advanced {
    name = docker_network.pine.name
  }
}
