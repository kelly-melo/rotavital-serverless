"""Cria a fila 'guias' no ElasticMQ (visibility timeout = 15 s).
Alternativa ao criar_filas.sh, sem precisar instalar a AWS CLI.

Uso: python criar_fila.py         (fila simples)
     python criar_fila.py dlq     (opcional: com DLQ, maxReceiveCount=3)
"""
import json, sys, boto3

sqs = boto3.client(
    "sqs", endpoint_url="http://localhost:9324", region_name="us-east-1",
    aws_access_key_id="x", aws_secret_access_key="x")

url = sqs.create_queue(QueueName="guias",
                       Attributes={"VisibilityTimeout": "15"})["QueueUrl"]
print("fila criada:", url)

if len(sys.argv) > 1 and sys.argv[1] == "dlq":
    dlq_url = sqs.create_queue(QueueName="guias-dlq")["QueueUrl"]
    dlq_arn = sqs.get_queue_attributes(
        QueueUrl=dlq_url, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]
    sqs.set_queue_attributes(QueueUrl=url, Attributes={
        "RedrivePolicy": json.dumps(
            {"deadLetterTargetArn": dlq_arn, "maxReceiveCount": "3"})})
    print("DLQ configurada:", dlq_url)
