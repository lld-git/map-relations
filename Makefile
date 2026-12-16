# Todos os alvos rodam em Docker (princípio 13 do CLAUDE.md).
# Na máquina ficam só Git, editor, Docker e navegador.

COMPOSE = docker compose
RUN = $(COMPOSE) run --rm app
# `make eval RUN=<execução>` sobrescreve RUN na linha de comando; o alvo eval usa RUN_APP.
RUN_APP = $(COMPOSE) run --rm app
name = $(notdir $(PDF))
stem = $(basename $(notdir $(PDF)))

# Em sincronia com DOCLING_OPTIONS_SLUG em map_relations/ingest/store.py:
# mudar as flags exige mudar o slug (e vice-versa) — cria um cache novo.
DOCLING_FLAGS = --no-ocr --no-tables --image-export-mode placeholder --page-batch-size 1

.PHONY: eval mlflow mlflow-stop test lint typecheck schema schema-check check ci ci-test ci-prod gold-fill gold-convert gold-validate gold-template gold-compare ingest map shell docling compare compare-all clean-processed
.PHONY: eval mlflow mlflow-stop test lint typecheck schema schema-check check ci ci-context ci-test ci-prod gold-fill gold-convert gold-validate ingest map shell docling compare compare-all clean-processed docs docs-stop docs-build

test:
	$(RUN) uv run pytest

lint:
	$(RUN) uv run ruff check .

typecheck:
	$(RUN) uv run mypy .

schema:
	$(RUN) uv run python -m scripts.generate_schemas
	$(RUN) uv run python -m scripts.generate_ontology

schema-check:
	$(RUN) uv run python -m scripts.generate_schemas --check
	$(RUN) uv run python -m map_relations ontology check
	$(RUN) uv run python -m scripts.generate_ontology --check

check: lint typecheck schema-check test

# ── make ci: reproduz os dois jobs de .github/workflows/ci.yml (B02 §2) ───────
# Portão antes do commit de fechamento e do PR; `make check` é o ciclo rápido.
# O contexto do build é o ÍNDICE do Git (git archive da árvore staged: o que o
# checkout do CI veria, D8): o que não foi `git add`ado fica de fora, inclusive
# modificações. O índice é extraído para uma pasta e o build usa a PASTA como
# contexto, não um tar por stdin: só com pasta o Docker aplica o .dockerignore,
# como no checkout do CI (um tar por stdin o ignora, e o `make ci` passou
# enquanto o CI falhava em eval/reports/.gitkeep, excluído pelo .dockerignore).
# Os testes rodam sem volumes e
# sem `user: 0:0` (código assado na imagem, appuser), como no CI.
# tests/test_ci_sync.py falha se as listas `docker run` daqui e do ci.yml
# divergirem; a tag local da dev é maprelations-app (princípio 14).
CI_DEV = maprelations-app
CI_PROD = map-relations-prod
CI_CONTEXT = git archive --format=tar $$(git write-tree)
CI_DIR = /tmp/maprelations-ci-context

ci: ci-test ci-prod
	rm -rf /tmp/maprelations-ci-context
	docker image prune -f

ci-context:
	rm -rf /tmp/maprelations-ci-context
	mkdir -p $(CI_DIR)
	$(CI_CONTEXT) | tar -x -C $(CI_DIR)

ci-test: ci-context
	docker build --target dev -t $(CI_DEV) $(CI_DIR)
	docker run --rm $(CI_DEV) uv run ruff check .
	docker run --rm $(CI_DEV) uv run mypy .
	docker run --rm $(CI_DEV) uv run python -m scripts.generate_schemas --check
	docker run --rm $(CI_DEV) uv run python -m map_relations ontology check
	docker run --rm $(CI_DEV) uv run python -m scripts.generate_ontology --check
	docker run --rm $(CI_DEV) uv run pytest

ci-prod: ci-context
	docker build --target prod -t $(CI_PROD) $(CI_DIR)
	docker run --rm $(CI_PROD) python -c "import map_relations.core.models"
	docker run --rm $(CI_PROD) python -m map_relations ingest --help
	docker run --rm $(CI_PROD) sh -c "test ! -e .github && test ! -e Makefile"

# Avaliação (B02 §7) e MLflow (§8). Sem caminho padrão para data/golden/.
# make eval RUN=eval/runs/x/run.json GOLD=data/golden/processo.gold.json [TRACK=1]
# make mlflow   -> interface em http://127.0.0.1:5010 (dados em ./mlflow_data/)
eval:
ifndef RUN
	$(error uso: make eval RUN=<execução> GOLD=<gabarito> [TRACK=1] [CANONICAL=<canonical.txt>])
endif
ifndef GOLD
	$(error uso: make eval RUN=<execução> GOLD=<gabarito> [TRACK=1] [CANONICAL=<canonical.txt>])
endif
	$(RUN_APP) python -m map_relations eval --run $(RUN) --gold $(GOLD) $(if $(CANONICAL),--canonical $(CANONICAL)) $(if $(TRACK),--track)

mlflow:
	mkdir -p mlflow_data
	$(COMPOSE) --profile mlflow up -d mlflow
	@echo "MLflow em http://127.0.0.1:5010 (make mlflow-stop para parar)"

mlflow-stop:
	$(COMPOSE) --profile mlflow stop mlflow

# Gabarito (B02 §5 e §6). Sem caminho padrão para data/golden/: sempre explícito.
# make gold-fill GOLD=data/golden/a.json OUT=data/golden/b.json
# make gold-convert DRAFT=data/golden/processo.json OUT=data/golden/processo.gold.json
# make gold-validate GOLD=data/golden/processo.gold.json [PREV=<versão anterior>]
gold-fill:
ifndef GOLD
	$(error uso: make gold-fill GOLD=<arquivo> OUT=<arquivo novo>)
endif
	$(RUN) python -m map_relations gold fill-offsets --gold $(GOLD) --out $(OUT) $(if $(REPORT),--report $(REPORT))

gold-convert:
ifndef DRAFT
	$(error uso: make gold-convert DRAFT=<rascunho> OUT=<arquivo novo>)
endif
	$(RUN) python -m map_relations gold convert-draft --draft $(DRAFT) --out $(OUT) $(if $(REPORT),--report $(REPORT))

gold-validate:
ifndef GOLD
	$(error uso: make gold-validate GOLD=<arquivo> [PREV=<versão anterior>])
endif
	$(RUN) python -m map_relations gold validate --gold $(GOLD) $(if $(PREV),--previous $(PREV))

# Uso único (B02d): make gold-migrate GOLD=data/golden/processo.gold.json OUT=<arquivo novo>
gold-migrate:
ifndef GOLD
	$(error uso: make gold-migrate GOLD=<gabarito> OUT=<arquivo novo>)
endif
	$(RUN) python -m map_relations gold migrate --gold $(GOLD) --out $(OUT)

# Capítulo de controle (B02 §9)
# make gold-template GOLD=data/golden/processo.gold.json CHAPTER=5 OUT=data/golden/processo.controle.cap5.json
# make gold-compare REF=<humano> CAND=<modelo> CHAPTER=5 [REPORT=<json>]
gold-template:
ifndef GOLD
	$(error uso: make gold-template GOLD=<gabarito> CHAPTER=<n> OUT=<arquivo novo>)
endif
	$(RUN) python -m map_relations gold template --gold $(GOLD) --chapter $(CHAPTER) --out $(OUT)

gold-compare:
ifndef REF
	$(error uso: make gold-compare REF=<humano> CAND=<modelo> CHAPTER=<n> [REPORT=<json>])
endif
	$(RUN) python -m map_relations gold compare --reference $(REF) --candidate $(CAND) --chapter $(CHAPTER) $(if $(REPORT),--report $(REPORT))

# Uso: make ingest PDF=livro.pdf  (o arquivo deve estar em data/raw/).
# Para PDF a rota padrão é o Docling; sem cache (exit 3), roda o serviço e repete.
ingest:
ifndef PDF
	$(error uso: make ingest PDF=<arquivo em data/raw>)
endif
	@$(RUN) python -m map_relations ingest /app/data/raw/$(name); st=$$?; \
	if [ $$st -eq 3 ]; then \
		$(MAKE) --no-print-directory docling PDF=$(name) && \
		$(RUN) python -m map_relations ingest /app/data/raw/$(name); \
	else exit $$st; fi

# Gera docs/mapa/imports.svg (pydeps) e docs/mapa/codigo_morto.txt (vulture).
# Nota: com o pacote instalável (ADR 007) os módulos chamam map_relations.* e
# --only map_relations volta a funcionar; --cluster produz o mesmo grafo que sem
# (há um único pacote de topo, nada externo para agrupar) e fica mantido por spec.
# tests/ e __pycache__ não entram (fora do pacote).
map:
	$(RUN) uv run pydeps research/map_relations \
		--only map_relations \
		--cluster \
		--rmprefix map_relations. \
		--noshow -T svg -o docs/mapa/imports.svg
	$(RUN) sh -c 'uv run vulture research/map_relations scripts \
		docs/mapa/vulture_whitelist.py --min-confidence 60 \
		--ignore-names "model_config,cls,req,ref,item_id,_offsets_valid,_confidence_range,_level_range" \
		> docs/mapa/codigo_morto.txt; \
		[ -s docs/mapa/codigo_morto.txt ] || echo "(nenhum candidato a código morto)" \
		> docs/mapa/codigo_morto.txt; true'

shell:
	$(RUN) bash

# Converte um PDF com o Docling para o cache (ADR 008 §4), por faixas de
# páginas (RANGE, padrão 40). Cada faixa é um processo separado — a memória é
# liberada entre faixas, então o livro inteiro cabe na VM sem aumentá-la.
# Cada faixa vira pages_XXXX-YYYY.json; a junção é feita no ingest (nível dos
# MdBlocks, com página absoluta). Pula faixas já convertidas.
RANGE = 40
docling:
ifndef PDF
	$(error uso: make docling PDF=<arquivo em data/raw>)
endif
	@dir=$$($(COMPOSE) run --rm -T app python -m map_relations prepare /app/data/raw/$(name)); \
	ranges=$$($(COMPOSE) run --rm -T app python -m map_relations docling-ranges /app/data/raw/$(name) --size $(RANGE)); \
	mkdir -p "$$dir"; \
	for r in $$ranges; do \
		s=$$(printf '%04d' $${r%-*}); e=$$(printf '%04d' $${r#*-}); \
		out="$$dir/pages_$$s-$$e.json"; \
		if [ -f "$$out" ]; then echo "faixa $$r: cache ok"; continue; fi; \
		echo "== faixa $$r =="; \
		$(COMPOSE) --profile docling run --rm docling sh -c \
			"/usr/bin/time -v docling convert /data/raw/$(name) --to json $(DOCLING_FLAGS) \
			 --page-range $$r --output /$$dir 2> /$$dir/time-$$r.txt; \
			 mv /$$dir/$(stem).json /$$dir/pages_$$s-$$e.json; \
			 grep 'Maximum resident set size' /$$dir/time-$$r.txt"; \
		rm -f "$$dir/time-$$r.txt"; \
	done

# Compara pdf_loader × Docling; grava data/processed/<hash>/comparacao_docling.md
compare: docling
	$(RUN) python -m map_relations compare /app/data/raw/$(name)

# Roda a comparação para todos os PDFs listados em eval/pdfs/conjunto.txt
compare-all:
	@grep -vE '^\s*(#|$$)' eval/pdfs/conjunto.txt | while read -r pdf; do \
		echo "== $$pdf =="; \
		$(MAKE) --no-print-directory compare PDF=$$pdf || exit 1; \
	done

# Lista pastas órfãs de data/processed/ (APPLY=1 remove de verdade)
clean-processed:
	$(RUN) python -m map_relations clean $(if $(APPLY),--apply,)

# Site da documentação (Zensical), só local: http://127.0.0.1:8020 (CLAUDE.md).
# make docs-build gera ./site/ (no .gitignore) e falha se a conversão falhar.
docs:
	mkdir -p site
	$(COMPOSE) --profile docs up -d --build docs
	@echo "Documentação em http://127.0.0.1:8020 (make docs-stop para parar)"

docs-stop:
	$(COMPOSE) --profile docs stop docs

docs-build:
	mkdir -p site
	$(COMPOSE) --profile docs run --rm docs zensical build
