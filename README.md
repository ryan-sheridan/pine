# PINE 

MCP as a service for moodle

## setup

```bash
uv sync
```

## run

```bash
uv run uvicorn pine.main:app --reload
```

## docker

```bash
docker buildx build \
  --platform linux/amd64 \
  --load \
  -t pine-app:test .
```

## running container

```bash
docker run --rm -d \
  --platform linux/amd64 \
  --name pine-test \
  -p 8000:8000 \
  pine-app:test
```
