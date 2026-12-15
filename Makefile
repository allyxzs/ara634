.PHONY: test demo grafico serve assets check clean

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara634 demo

grafico:
	./bin/ara634 grafico assets/grafico.svg

serve:
	./bin/ara634 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara634 grafico /tmp/grafico-634.svg
	diff assets/grafico.svg /tmp/grafico-634.svg

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
