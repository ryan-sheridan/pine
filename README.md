# PINE - personal information and notes engine

a pipeline and mcp server for moodle and personal notes rag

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
