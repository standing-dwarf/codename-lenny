.PHONY: build

build:
	mkdir -p $(HOME)/.local/bin
	go build -o $(HOME)/.local/bin/lenny .
