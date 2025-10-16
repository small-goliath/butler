SHELL := /bin/bash
.SHELLFLAGS := -ec

PROJECT := "mcp-google-drive" # overloads as binary name, too
PACKAGE := "mcp_google_drive"
VERSION := $(shell date +%Y.%m.%d.%H%M%S)

version-bump:
	sed -i "s/mcp-google-drive==[0-9.]*\"/mcp-google-drive==$(VERSION)\"/g" README.md
	sed -i "s/version = \"[^\"]*\"/version = \"$(VERSION)\"/" pyproject.toml
	sed -i "s/VERSION = \"[^\"]*\"/VERSION = \"$(VERSION)\"/" $(PACKAGE)/server.py

version-bump-claude-desktop:
	sed -i "s/mcp-google-drive==[0-9.]*\"/mcp-google-drive==$(VERSION)\"/g" ~/.config/Claude/claude_desktop_config.json

docker-build:
	docker build -t $(PROJECT) .

docker-run:
	docker run -it --rm \
		-e GOOGLE_API_KEY="$$GOOGLE_API_KEY" \
		-e GOOGLE_CREDENTIALS_FILE="/app/credentials.json" \
		-e GOOGLE_TOKEN_FILE="/app/token.json" \
		-v "$$PWD/credentials.json:/app/credentials.json:ro" \
		-v "$$PWD/token.json:/app/token.json" \
		$(PROJECT)

publish-test:
	rm -rf dist/*
	$(MAKE) version-bump
	uv build
	uv publish --token "$$PYPI_TOKEN_TEST" --publish-url https://test.pypi.org/legacy/
	git checkout README.md pyproject.toml $(PACKAGE)/server.py

publish-prod:
	rm -rf dist/*
	$(MAKE) version-bump
	$(MAKE) version-bump-claude-desktop
	uv build
	uv lock
	uv publish --token "$$PYPI_TOKEN_PROD"
	git commit -am "Published version $(VERSION) to PyPI"
	git push

package-inspect-test:
	rm -rf /tmp/test-mcp-google-drive
	uv venv /tmp/test-mcp-google-drive --python 3.12
	source /tmp/test-mcp-google-drive/bin/activate && uv pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ mcp-google-drive
	tree /tmp/test-mcp-google-drive/lib/python3.12/site-packages/$(PACKAGE)
	source /tmp/test-mcp-google-drive/bin/activate && which $(PROJECT)

package-inspect-prod:
	rm -rf /tmp/test-mcp-google-drive
	uv venv /tmp/test-mcp-google-drive --python 3.12
	source /tmp/test-mcp-google-drive/bin/activate && uv pip install mcp-google-drive
	tree /tmp/test-mcp-google-drive/lib/python3.12/site-packages/$(PACKAGE)
	source /tmp/test-mcp-google-drive/bin/activate && which $(PROJECT)

package-run-test:
	uvx --default-index https://test.pypi.org/simple/ --index https://pypi.org/simple/ --from mcp-google-drive mcp-google-drive

package-run-prod:
	uvx --from mcp-google-drive mcp-google-drive