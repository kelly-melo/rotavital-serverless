import json, os, boto3

sqs = boto3.client(
    "sqs", endpoint_url="http://localhost:9324", region_name="us-east-1",
    aws_access_key_id="x", aws_secret_access_key="x")
url = sqs.get_queue_url(QueueName="guias")["QueueUrl"]

# Idempotencia (simples, em memoria): ignora requisicaoId ja processado.
# Em producao seria uma tabela/banco compartilhado entre consumidores.
ja_processados = set()

def processar(pedido):
    if "requisicaoId" not in pedido:
        raise ValueError("mensagem sem requisicaoId")
    rid = pedido["requisicaoId"]
    if rid in ja_processados:
        print(os.getpid(), "duplicada, ignorando", rid)
        return
    print(os.getpid(), "guia G-" + rid, pedido.get("hospital"))
    ja_processados.add(rid)

while True:
    resp = sqs.receive_message(
        QueueUrl=url, MaxNumberOfMessages=10, WaitTimeSeconds=10,
        MessageSystemAttributeNames=["ApproximateReceiveCount"])
    for m in resp.get("Messages", []):
        try:
            processar(json.loads(m["Body"]))
            # so apaga DEPOIS de processar com sucesso
            sqs.delete_message(QueueUrl=url, ReceiptHandle=m["ReceiptHandle"])
        except Exception as e:
            print("falhou; volta para a fila:", e, m.get("Attributes"))
