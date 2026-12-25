# The Azure environment. Without make, run the scripts directly.
.PHONY: up down

up: ## Create it and wait until the site answers
	scripts/cloud-up.sh

down: ## Delete it, including its database
	scripts/cloud-down.sh
