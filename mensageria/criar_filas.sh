#!/usr/bin/env bash
# Uso: ./criar_filas.sh        (fila simples, obrigatorio)
#      ./criar_filas.sh dlq    (opcional: com DLQ, maxReceiveCount=3)
export AWS_ACCESS_KEY_ID=x AWS_SECRET_ACCESS_KEY=x AWS_DEFAULT_REGION=us-east-1
EP="--endpoint-url http://localhost:9324"

aws sqs create-queue --queue-name guias --attributes VisibilityTimeout=15 $EP

if [ "$1" = "dlq" ]; then
  aws sqs create-queue --queue-name guias-dlq $EP
  aws sqs set-queue-attributes $EP \
    --queue-url http://localhost:9324/000000000000/guias \
    --attributes '{"RedrivePolicy":"{\"deadLetterTargetArn\":\"arn:aws:sqs:us-east-1:000000000000:guias-dlq\",\"maxReceiveCount\":\"3\"}"}'
fi
