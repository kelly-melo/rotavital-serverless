# Atividade Individual 2 — Mensageria
Infraestrutura de Software · ADS · CESAR School · 2026.2

- **Estudante:** Kelly Priscilla de Siqueira Melo
- **Caminho escolhido:** A — ElasticMQ local (Docker), executado no GitHub Codespaces, porque é o único ambiente que consigo usar.
- **Vídeo:** não gravado. O Codespaces fechou de repente várias vezes e demorou para voltar, e não houve tempo de refazer o experimento para gravar.

## Como rodar

```bash
# Terminal 1: fila no ar
docker run --rm -p 9324:9324 softwaremill/elasticmq-native

# Terminal 2: instalar boto3 e criar a fila (visibility timeout = 15 s)
pip install boto3
python criar_fila.py dlq      # "dlq" é opcional: cria a DLQ com maxReceiveCount=3
# alternativa com a AWS CLI instalada: ./criar_filas.sh

# Outro terminal: consumidor
python consumidor.py

# Outro terminal: produtor (20 pedidos válidos + 1 inválido)
python produtor.py
```

Usei o `criar_fila.py` (boto3) no lugar do `aws sqs create-queue` porque a AWS CLI não está instalada no meu Codespaces. O resultado é o mesmo: fila `guias` com `VisibilityTimeout=15`.

## Arquivos

- `produtor.py` — publica 20 pedidos válidos e 1 inválido (sem `requisicaoId`).
- `consumidor.py` — recebe, processa e só então apaga a mensagem. Tem também uma checagem simples de idempotência (ignora `requisicaoId` já processado).
- `criar_fila.py` / `criar_filas.sh` — criam a fila `guias` e, opcionalmente, a `guias-dlq`.

## Evidências (pasta `evidencias/`)

- `01-fila-no-ar.png` — ElasticMQ rodando.
- `02-create-queue.png` — fila `guias` e DLQ criadas.
- `03-um-consumidor.png` — consumidor com as 20 guias e a mensagem inválida voltando.
- `05-dlq.png` — mensagem inválida dentro da `guias-dlq`.

## O que observei

**Um consumidor (executado).** Rodei o consumidor e depois o produtor. As 20 guias foram geradas (`G-R-001` a `G-R-020`). A mensagem inválida falhou e voltou à fila a cada 15 s, com `ApproximateReceiveCount` 1, 2 e 3. Como configurei a DLQ com `maxReceiveCount=3`, depois da 3ª tentativa ela deixou de voltar e foi para a `guias-dlq`, onde a encontrei (print 05).

**Dois consumidores (não executado).** Não consegui rodar nem registrar essa etapa: o Codespaces, único ambiente que posso usar, fechou de repente e demorou para voltar. Por isso não há o print `04-dois-consumidores.png`. A resposta 2 abaixo se baseia na documentação do SQS e no funcionamento da fila, não em uma medição minha.

## Respostas

**1. Por que o consumidor só apaga a mensagem depois de processar? O que aconteceria se apagasse antes?**
Receber uma mensagem não a tira da fila: ela só fica invisível durante o visibility timeout. O `delete_message` é a confirmação de que o trabalho terminou. Se eu apagasse antes e o consumidor falhasse no meio (como acontece com a mensagem inválida), a mensagem estaria perdida e a guia nunca seria gerada, sem ninguém perceber. Apagando só depois, uma falha faz a mensagem reaparecer para uma nova tentativa.

**2. Com dois consumidores, como as mensagens se dividiram? A ordem foi mantida? O que a documentação do SQS diz sobre ordem nas filas padrão?**
Não executei esse experimento (explicado acima). Pelo funcionamento da fila, os dois consumidores competem pela mesma fila e cada mensagem é entregue a um só deles, então o trabalho se divide entre os dois, sem regra fixa. A ordem global não é garantida: cada consumidor processa no seu ritmo, e as guias podem terminar fora de sequência entre os terminais. A documentação do SQS diz que as filas padrão oferecem ordenação apenas "best effort", ou seja, a ordem de entrega pode diferir da de envio. Para ordem estrita seria preciso uma fila FIFO.

**3. A fila padrão garante entrega pelo menos uma vez, e a mesma mensagem pode chegar duas vezes. O que isso exige do consumidor? Como o tornariam idempotente?**
Exige que processar a mesma mensagem duas vezes tenha o mesmo efeito de processar uma. Isso pode acontecer, por exemplo, se o processamento demorar mais que o visibility timeout ou se o `delete` falhar. No `consumidor.py` guardo os `requisicaoId` já processados num `set` e ignoro duplicatas. Em produção isso teria de ficar num banco compartilhado entre os consumidores (uma tabela com chave única no `requisicaoId`, por exemplo), porque um `set` em memória não é visto pelo outro consumidor. Ajuda que o ID da guia (`G-<requisicaoId>`) é determinístico: gerar a mesma guia duas vezes dá o mesmo resultado.

**4. Expliquem o visibility timeout com o que viram na mensagem inválida. Para que serve uma DLQ?**
Quando o consumidor recebe uma mensagem, ela fica invisível para os outros por 15 s. A mensagem inválida lançou exceção, não foi apagada e, passados os 15 s, voltou a ficar visível. No log vi isso acontecer três vezes, com `ApproximateReceiveCount` 1, 2 e 3. Sem um limite, ela ficaria nesse ciclo para sempre, ocupando o consumidor (é uma mensagem "venenosa"). A DLQ é uma fila separada para onde a mensagem vai depois de `maxReceiveCount` tentativas (3 no meu caso). Ela tira a mensagem problemática do fluxo principal e a guarda para análise e reprocessamento, como a que encontrei na `guias-dlq`.

**5. No Rota Vital, qual a diferença entre o hospital chamar a emissão de guia diretamente (síncrono) e passar por uma fila (assíncrono)? O que se ganha e o que se perde?**
No modo síncrono, o hospital chama a emissão e espera a resposta. É simples e a resposta é imediata, mas os serviços ficam acoplados: se a emissão estiver fora do ar ou lenta, o hospital também falha ou trava. Com a fila, o hospital só publica o pedido e segue, e a emissão consome no seu ritmo. Ganha-se desacoplamento, tolerância a falhas (a mensagem volta e pode ir para a DLQ), absorção de picos de demanda e possibilidade de escalar consumidores. Perde-se a resposta imediata (a guia só fica pronta depois, consistência eventual), e aparece mais complexidade: tratar duplicatas (idempotência), monitorar a DLQ e lidar com a falta de ordem garantida.

## Uso de IA

- **Ferramenta:** Claude (Anthropic).
- **Finalidade:** apoio na estruturação do projeto (código do produtor e do consumidor, scripts de criação da fila), na resolução de erros durante a execução e na redação deste README, incluindo o rascunho das respostas às cinco perguntas.
- **Como validei:** executei eu mesma, no GitHub Codespaces, o ElasticMQ, a criação da fila com DLQ, o consumidor e o produtor, e conferi na saída as 20 guias, a mensagem inválida voltando com `ApproximateReceiveCount` 1, 2 e 3 e a mensagem indo para a DLQ (prints em `evidencias/`). Corrigi um erro de caminho ao rodar o script e um travamento do ElasticMQ (timeout) reiniciando o container. As respostas 1, 3, 4 e 5 foram redigidas com apoio da IA e conferidas com o que vi na execução e com a documentação do SQS. A resposta 2 não foi validada por experimento, pelo motivo descrito acima.
