.PHONY: help up down build logs ps restart sim-scale clean seed-check

help:                ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

up:                  ## Build & start the full stack
	cp -n .env.example .env || true
	docker compose up -d --build

down:                ## Stop the stack
	docker compose down

build:               ## Rebuild images
	docker compose build

logs:                ## Tail logs (all services)
	docker compose logs -f --tail=100

ps:                  ## Show running services
	docker compose ps

restart:             ## Restart a service: make restart S=simulator
	docker compose restart $(S)

sim-scale:           ## Change device count: make sim-scale N=2000
	SIM_TOTAL_DEVICES=$(N) docker compose up -d --no-deps simulator

clean:               ## Stop and remove volumes (DESTROYS DATA)
	docker compose down -v
