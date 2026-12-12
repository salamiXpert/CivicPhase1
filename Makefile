.PHONY: test rebuild
test:
	python -m pytest -q
rebuild:
	python -m civicpulse rebuild
