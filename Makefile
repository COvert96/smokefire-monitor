UV ?= uv
CSV ?= tests/fixtures/pellet-drop.csv

.PHONY: help sync test replay discover
help:
	@echo "make sync | test | replay [CSV=path] | discover"

sync:
	$(UV) sync

test:
	$(UV) run python -m unittest -v

replay:
	$(UV) run smokefire replay "$(CSV)"

discover:
	$(UV) run smokefire discover
