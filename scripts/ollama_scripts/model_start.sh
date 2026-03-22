#!/bin/bash

source .env

until ollama list &> /dev/null; do
    echo "Waiting for Ollama server..."
    sleep 1
done
echo "Launching ${OLLAMA_MODEL} model"
ollama run ${OLLAMA_MODEL}

echo "Success! Model ${OLLAMA_MODEL} has been launched"
