VENV_PATH := venv
# use python3.12 if available, otherwise use python3
PYTHON := $(shell command -v python3.12 2> /dev/null || echo python3)
SCHEMA_PATH := db/schema.prisma
DB_PATH := db/dev.db

.PHONY: all
all: run

# Run the application
.PHONY: run
run:
	@echo "Running the application..."
	@if [ ! -d $(VENV_PATH) ]; then \
		$(MAKE) install; \
	fi
	@$(VENV_PATH)/bin/python3 main.py

.PHONY: init
init: install
	@echo "Initializing the application..."
	@$(VENV_PATH)/bin/python3 -m prisma db push --schema $(SCHEMA_PATH) --force-reset
	@$(VENV_PATH)/bin/python3 -m prisma generate --schema $(SCHEMA_PATH)

# Create a virtual environment and install dependencies
.PHONY: install
install:
	@echo "Installing dependencies..."
	@if [ ! -d $(VENV_PATH) ]; then \
		echo "Creating virtual environment..."; \
		$(PYTHON) -m venv $(VENV_PATH); \
	fi
	@$(VENV_PATH)/bin/pip3 install -r requirements.txt

.PHONY: clean
clean:
	@echo "Cleaning up..."
	@rm -rf $(VENV_PATH) $(DB_PATH)
