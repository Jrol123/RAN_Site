#!/bin/bash
source .env

./scripts/ollama_start.sh &
OLLAMA_PID=$!

sleep 5
./scripts/model_start.sh &

wait $OLLAMA_PID
