APP_NAME := gotask-api
BINARY_PATH := bin/$(APP_NAME)
COMMIT_SHA := $(shell git rev-parse --short HEAD 2>/dev/null || echo local)
IMAGE_TAG := $(APP_NAME):$(COMMIT_SHA)

.PHONY: build run tidy docker-build compose-up compose-down clean

build:
	@mkdir -p bin
	go build -o $(BINARY_PATH) ./cmd/api

run:
	go run ./cmd/api

tidy:
	go mod tidy

docker-build:
	DOCKER_BUILDKIT=1 docker build --progress=plain -t $(IMAGE_TAG) .

compose-up:
	docker compose up --build -d

compose-down:
	docker compose down

clean:
	rm -rf bin build

