#!/bin/bash
source .env

./scripts/ollama_start.sh &
OLLAMA_PID=$!
./scripts/model_start.sh &

wait $OLLAMA_PID
