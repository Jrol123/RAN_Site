#!/bin/bash

(
    until ollama list &>/dev/null; do
        sleep 1
    done
    echo "Launching ${OLLAMA_MODEL} model"
    exec ollama run "$OLLAMA_MODEL"
) &

exec ollama serve
