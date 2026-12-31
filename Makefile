# Every modal command runs against the project's own workspace and no other.
export MODAL_PROFILE := mishrabhijeet2104

.PHONY: setup test demo llm-up llm-down budget fetch train final eval all

setup:
	uv sync

test:
	uv run pytest -q

demo:
	uv run xword demo

llm-up:
	uv run modal deploy infra/modal_llm.py

llm-down:
	uv run modal app stop --yes crossword-llm

budget:
	uv run xword budget

fetch:
	uv run xword fetch

train:
	uv run xword train

final:
	uv run xword final

eval:
	uv run xword eval

# Recipe lines run one after another, so the order holds even under make -j.
all:
	$(MAKE) fetch
	$(MAKE) train
	$(MAKE) final
	$(MAKE) eval
	uv run xword check outputs/final/final-*.json
