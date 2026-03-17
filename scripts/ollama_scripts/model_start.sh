#!/bin/bash

source .env

ollama run ${OLLAMA_MODEL}

echo "Success! Model ${OLLAMA_MODEL} has been launched"
