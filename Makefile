# PropL - Intuitionistic Propositional Logic Theorem Prover
# Makefile for dataset generation and analysis

# Detect Python 3.10+ (required for match statements)
PYTHON := $(shell which python3.12 python3.11 python3.10 2>/dev/null | head -1)
ifeq ($(PYTHON),)
    PYTHON := python3
endif

# Project paths
MAKEFILE_DIR := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
PROJECT_ROOT := $(abspath $(MAKEFILE_DIR)/..)
VENV := $(PROJECT_ROOT)/venv
VENV_PYTHON := $(VENV)/bin/python3
PIP := $(VENV)/bin/pip

# Directories
DATA_DIR := data_5_vars
FIG_DIR := fig
OUT_DIR := out

# Parameters (can be overridden: make generate NUM_VARS=3)
NUM_VARS ?= 5
NUM_SAMPLES ?= 100

.PHONY: all setup clean test demo generate generate-verified figures stats help check-lean

# Default target
all: help

help:
	@echo "PropL - Intuitionistic Propositional Logic Theorem Prover"
	@echo ""
	@echo "Setup targets:"
	@echo "  make setup      - Create venv and install dependencies"
	@echo "  make clean      - Remove generated files and venv"
	@echo ""
	@echo "Demo targets (no Lean required):"
	@echo "  make test       - Run basic import tests"
	@echo "  make demo       - Generate sample proofs (no Lean REPL needed)"
	@echo ""
	@echo "Dataset generation:"
	@echo "  make generate          - Generate Lean proofs"
	@echo "  make generate-verified - Generate and verify with Lean REPL"
	@echo ""
	@echo "Analysis targets:"
	@echo "  make stats      - Run statistics on generated data"
	@echo "  make figures    - Generate visualizations"
	@echo ""
	@echo "Parameters:"
	@echo "  NUM_VARS=5      - Number of propositional variables"
	@echo "  NUM_SAMPLES=100 - Number of samples for demo/figures"

# Setup virtual environment and package structure
setup: $(VENV)/bin/activate

$(VENV)/bin/activate:
	@echo "Creating virtual environment..."
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install z3-solver tqdm click matplotlib numpy
	@echo "Setting up package structure..."
	mkdir -p $(PROJECT_ROOT)/propositional_logic
	touch $(PROJECT_ROOT)/propositional_logic/__init__.py
	@if [ ! -L $(PROJECT_ROOT)/propositional_logic/random_gen ]; then \
		ln -sf ../PropL/random_gen $(PROJECT_ROOT)/propositional_logic/random_gen; \
	fi
	@echo "Setup complete!"

# Clean generated files
clean:
	rm -rf $(DATA_DIR) $(FIG_DIR) $(OUT_DIR)
	rm -rf __pycache__ random_gen/__pycache__ random_gen/**/__pycache__
	rm -rf $(VENV)
	rm -rf $(PROJECT_ROOT)/propositional_logic

# Test basic imports
test: setup
	@echo "Testing imports..."
	cd $(PROJECT_ROOT) && PYTHONPATH=$(PROJECT_ROOT) $(VENV_PYTHON) -c "from propositional_logic.random_gen.data import *; print('data.py OK')"
	cd $(PROJECT_ROOT) && PYTHONPATH=$(PROJECT_ROOT) $(VENV_PYTHON) -c "from propositional_logic.random_gen.theorem_encoding import *; print('theorem_encoding.py OK')"
	cd $(PROJECT_ROOT) && PYTHONPATH=$(PROJECT_ROOT) $(VENV_PYTHON) -c "from propositional_logic.random_gen.proof_construction import *; print('proof_construction.py OK')"
	@echo "All imports successful!"

# Demo: generate sample proofs without Lean REPL
demo: setup $(OUT_DIR)
	@echo "Generating sample proofs..."
	cd $(PROJECT_ROOT) && PYTHONPATH=$(PROJECT_ROOT) $(VENV_PYTHON) PropL/scripts/demo_proofs.py --num-vars $(NUM_VARS) --num-samples $(NUM_SAMPLES) --output PropL/$(OUT_DIR)/demo_proofs.txt
	@echo "Demo output written to $(OUT_DIR)/demo_proofs.txt"

# Generate Lean proofs (optional Lean REPL for verification)
generate: setup $(DATA_DIR)
	@echo "Generating Lean proofs..."
	cd $(PROJECT_ROOT) && PYTHONPATH=$(PROJECT_ROOT) $(VENV_PYTHON) PropL/scripts/generate_lean_proofs.py \
		--num-vars $(NUM_VARS) --num-proofs $(NUM_SAMPLES) --output-dir PropL/$(DATA_DIR)
	@echo "Proofs written to $(DATA_DIR)/"

# Generate with verification (requires Lean REPL)
generate-verified: setup $(DATA_DIR) check-lean
	@echo "Generating and verifying Lean proofs..."
	cd $(PROJECT_ROOT) && source ~/.elan/env && PYTHONPATH=$(PROJECT_ROOT) $(VENV_PYTHON) PropL/scripts/generate_lean_proofs.py \
		--num-vars $(NUM_VARS) --num-proofs $(NUM_SAMPLES) --output-dir PropL/$(DATA_DIR) --verify --lean-repl $(PROJECT_ROOT)/lean-repl
	@echo "Verified proofs written to $(DATA_DIR)/"

# Check Lean REPL is available
check-lean:
	@if [ ! -d "$(PROJECT_ROOT)/lean-repl" ]; then \
		echo "ERROR: lean-repl not found at $(PROJECT_ROOT)/lean-repl"; \
		echo "Run: cd $(PROJECT_ROOT) && git clone https://github.com/leanprover-community/repl.git lean-repl && cd lean-repl && lake build"; \
		exit 1; \
	fi
	@echo "Lean REPL found at $(PROJECT_ROOT)/lean-repl"

# Generate statistics
stats: setup $(OUT_DIR)
	@echo "Computing statistics..."
	cd $(PROJECT_ROOT) && PYTHONPATH=$(PROJECT_ROOT) $(VENV_PYTHON) PropL/scripts/compute_stats.py --num-vars $(NUM_VARS) --num-samples $(NUM_SAMPLES) --output PropL/$(OUT_DIR)/stats.json
	@echo "Statistics written to $(OUT_DIR)/stats.json"

# Generate figures
figures: setup $(FIG_DIR)
	@echo "Generating figures..."
	cd $(PROJECT_ROOT) && PYTHONPATH=$(PROJECT_ROOT) $(VENV_PYTHON) PropL/scripts/generate_figures.py --num-vars $(NUM_VARS) --num-samples $(NUM_SAMPLES) --output-dir PropL/$(FIG_DIR)
	@echo "Figures written to $(FIG_DIR)/"

# Create output directories
$(DATA_DIR):
	mkdir -p $(DATA_DIR)

$(FIG_DIR):
	mkdir -p $(FIG_DIR)

$(OUT_DIR):
	mkdir -p $(OUT_DIR)
