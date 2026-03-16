#!/bin/bash

source .env

nohup bash -c ./scripts/ollama_start.sh &
sleep 5 && bash -c ./scripts/model_start.sh

echo "Success! Model modelname has been launched"
