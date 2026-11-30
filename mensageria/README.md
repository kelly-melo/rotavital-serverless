# Atividade Individual 2 — Mensageria (Infraestrutura de Software, CESAR School 2026.2)

**Estudante:** Kelly Priscilla de Siqueira Melo
**Caminho escolhido:** A — ElasticMQ local (Docker), executado no GitHub Codespaces
**Vídeo (até 3 min):** _colar o link aqui_

## Como rodar

```bash
# Terminal 1: fila no ar
docker run --rm -p 9324:9324 softwaremill/elasticmq-native

# Terminal 2: instalar boto3 e criar a fila (visibility timeout = 15 s)
pip install boto3
python criar_fila.py      # ou: python criar_fila.py dlq  (opcional, com DLQ)
# alternativa com a AWS CLI instalada: ./criar_filas.sh

# Terminais 3 e 4: consumidores
python consumidor.py

# Terminal 5: produtor (20 pedidos validos + 1 invalido)
python produtor.py
```

No Windows, usar Git Bash ou WSL.

## Evidências (pasta `evidencias/`)

- `01-fila-no-ar.png` — ElasticMQ rodando
- `02-create-queue.png` — fila `guias` criada com VisibilityTimeout=15
- `03-um-consumidor.png` — 20 guias + invalida reaparecendo a cada 15 s (ApproximateReceiveCount subindo)
- `04-dois-consumidores.png` — PIDs diferentes dividindo as mensagens
- (opcional) `05-dlq.png`

## Observações do experimento (preencher com o que VOCÊ viu)

- Um consumidor: _ex.: as 20 guias foram geradas; a invalida reapareceu em ~15 s, com ApproximateReceiveCount 1, 2, 3..._
- Dois consumidores: _ex.: PID X processou R-001, R-003...; PID Y processou R-002...; a ordem global (foi / não foi) mantida porque..._

## Respostas (rascunho — reescreva com suas palavras)

**1. Por que só apagar depois de processar?**
Receber a mensagem não a remove da fila, ela só fica invisível durante o visibility timeout. O delete é a confirmação (ack) de que o trabalho terminou. Se apagasse antes e o consumidor caísse no meio do processamento (ou levantasse exceção), a mensagem estaria perdida e a guia nunca seria gerada. Apagando depois, uma falha faz a mensagem reaparecer e ser tentada de novo.

**2. Divisão entre dois consumidores e ordem?**
Os consumidores competem pela mesma fila: cada mensagem é entregue a um só deles, então o trabalho se divide (_descreva a divisão que você observou_). A ordem global não é garantida: como cada consumidor processa no seu ritmo, as guias podem sair fora de sequência entre os terminais. A documentação do SQS diz que filas padrão oferecem ordenação "best-effort", ou seja, a ordem pode ser diferente da de envio; para ordem estrita seria preciso uma fila FIFO.

**3. Entrega pelo menos uma vez: o que exige do consumidor?**
A mesma mensagem pode chegar duas vezes (ex.: o processamento demora mais que o visibility timeout, ou o delete falha). O consumidor precisa ser idempotente: processar duas vezes deve ter o mesmo efeito que uma. Eu faria isso guardando o `requisicaoId` já processado (no código, um `set` em memória; em produção, uma tabela com chave única ou escrita condicional no banco, compartilhada entre consumidores) e ignorando duplicatas. O ID da guia `G-<requisicaoId>` já é determinístico, o que ajuda: gerar a mesma guia duas vezes dá o mesmo resultado.

**4. Visibility timeout e DLQ**
Ao receber, a mensagem fica invisível para os outros consumidores por 15 s. A inválida lança exceção, não é apagada e, passados os 15 s, volta a ficar visível; vi isso no log com ApproximateReceiveCount aumentando a cada ciclo. Sem limite, ela ficaria nesse laço para sempre (mensagem "venenosa"). A DLQ é uma fila separada para onde a mensagem vai depois de `maxReceiveCount` tentativas (aqui, 3), tirando-a do fluxo principal e permitindo analisar e reprocessar depois.

**5. Síncrono vs. assíncrono no Rota Vital**
No síncrono o hospital chama a emissão de guia e espera a resposta: é simples e dá resultado imediato, mas fica acoplado, e se o serviço de guias estiver fora ou lento, o hospital também fica travado ou falha. Com fila, o hospital só publica o pedido e segue; a fila absorve picos, desacopla os serviços, permite escalar consumidores e tolera falhas com reentrega. Em troca, perde-se a resposta imediata (consistência eventual), há mais complexidade (idempotência, duplicatas, DLQ, monitoramento) e a ordem não é garantida.

## Uso de IA

- **Ferramenta:** Claude (Anthropic).
- **Finalidade:** apoio na estruturação do README, rascunho das respostas e script de criação das filas.
- **Como validei:** _descreva: rodei o código, conferi os logs, reescrevi as respostas com base no que observei, li a documentação do SQS citada no enunciado_.
