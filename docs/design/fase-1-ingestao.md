# Fase 1 — Lakehouse Databricks para preços agro e indicadores econômicos

| | |
|---|---|
| **Status** | Desenho + ingestão local |
| **Data da revisão** | 2026-12-06 |
| **Próxima fase** | Fase 2 — modelagem com dbt |

## Escopo

A entrega inicial consulta e interpreta BCB SGS e IBGE SIDRA em Python, com testes
locais e um esqueleto de Declarative Automation Bundle (Databricks Asset Bundle).
A fase demonstra, após implementação e execução no workspace, a trilha do arquivo
original à tabela Delta, a governança com Unity Catalog e as métricas de qualidade
do Lakeflow Spark Declarative Pipelines (ex-DLT). Os endpoints, as séries e os termos
estão no [inventário de fontes](fontes-de-dados.md).

```mermaid
flowchart LR
  APIs["BCB SGS · IBGE SIDRA"] --> Local["Coleta Python local"]
  Local --> Volume["Volume gerenciado · originais e manifestos"]
  Volume --> Bronze["Lakeflow · Bronze Delta"]
  Bronze --> Stage["Lakeflow · preparo Silver e expectations"]
  Stage --> Silver["Job SQL · MERGE em Silver Delta"]
  Silver --> Gold["Gold · indicadores e preços mensais"]
  Stage --> Quarentena["Quarentena e eventos do pipeline"]
  Precos["Preços autorizados ou sintéticos"] --> Gold
```

## Coleta e bronze

1. Buscar as APIs fora do workspace, com timeout, respeito a `Retry-After` e até uma
   requisição por segundo entre as fontes. Repetir falhas transitórias com espera
   crescente. Avançar o marcador de coleta após confirmar o lote. Consultar janelas
   sobrepostas para capturar revisões e dividir o backfill do SGS em janelas anuais.
   O SGS rejeita consultas de séries diárias que excedam dez anos.
2. Salvar cada resposta JSON ou CSV byte a byte, com SHA-256 e um manifesto separado
   que registra URL, parâmetros, instante UTC da coleta, formato e caminho. Um caminho
   determinístico usa fonte, consulta e hash. Uma nova versão do conteúdo ganha outro
   caminho. Depositar os arquivos no volume pela interface do workspace ou pela CLI.
3. No workspace, usar `/Volumes/<catalogo>/fase1/landing/{bcb,ibge,conab}/` para dados
   de cada fonte, `manifests/` para metadados e `quarentena/` para erros de arquivo.
   Criar tabelas bronze Delta por formato/fonte. O Auto Loader em modo de listagem
   detecta arquivos novos em cada prefixo. No Lakeflow, `STREAM read_files(...)` fica
   em uma streaming table, com checkpoint gerenciado pelo pipeline e schema explícito.
   Tratar arrays JSON com leitura multilinha quando necessário e reconhecer a linha de
   rótulos do SIDRA. Registrar caminho, SHA-256 e coleta junto à linha de origem. Manter
   valores brutos como texto e preservar campos resgatados e registros inválidos
   para auditoria.
4. Para uma carga manual pequena, `COPY INTO` é uma alternativa para carregar o volume
   em uma tabela bronze Delta criada previamente. Usar o controle de arquivos carregados
   do comando e arquivos imutáveis. Cada tabela bronze tem um único mecanismo de carga.

Referências de [Auto Loader com Unity Catalog](https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/unity-catalog)
e [COPY INTO](https://docs.databricks.com/aws/en/sql/language-manual/delta-copy-into).

## Silver e expectativas

A tabela gerenciada `<catalogo>.fase1.silver_observacoes` tem uma linha por
`(serie_id, data)`. O BCB usa o código SGS na identidade. O SIDRA identifica a série
pela tabela, variável, nível territorial, território e categorias. `data` usa
`DATE` com o dia da observação ou o início do mês/ano. O esquema guarda
`valor DECIMAL(24,10)`, `unidade STRING`, `fonte STRING`, `status_valor STRING`,
`coletado_em TIMESTAMP`, `hash_origem STRING` e `arquivo_origem STRING`.
Marcadores oficiais de ausência/sigilo podem gerar valor nulo com status explícito.
Valores inválidos vão para quarentena. Zero e deflação são observações válidas.

O pipeline prepara a silver por uma tabela de estágio. Em bronze, usar `EXPECT`
para medir presença dos campos e preservar linhas ruins. No estágio, encaminhar
rejeitados e seus motivos a uma tabela de quarentena e aplicar
`ON VIOLATION DROP ROW` ao ramo válido. Uma chave inválida no conjunto que segue
para o `MERGE` deve disparar `ON VIOLATION FAIL UPDATE`.

```sql
CONSTRAINT chave_observacao EXPECT (serie_id IS NOT NULL AND data IS NOT NULL)
  ON VIOLATION FAIL UPDATE,
CONSTRAINT valor_interpretavel EXPECT (
  status_valor IS NOT NULL AND status_valor <> 'invalido'
)
  ON VIOLATION DROP ROW
```

Consultar a aba de qualidade e o log de eventos para registrar linhas lidas,
aceitas e descartadas por execução. Usar o erro da atualização para falhas que
interrompem um fluxo. Antes do `MERGE`, aplicar uma verificação de unicidade do
lote, pois a expectation do Lakeflow avalia cada linha. Documentação de
[expectations e ações](https://docs.databricks.com/aws/en/ldp/expectations).

O `MERGE` roda depois do pipeline, com alvo Delta gerenciado pelo Unity Catalog
fora do conjunto de tabelas do pipeline. Deduplicar por `(serie_id, data)` antes
da escrita, reter o registro válido da coleta mais recente e tratar valores
conflitantes da mesma série/data/coleta como erro. Empates entre duplicatas
equivalentes usam o hash de origem. Inserir chaves novas e atualizar apenas
quando o par (instante da primeira coleta do arquivo, hash) da candidata é
posterior ao armazenado. Um reenvio conserva o manifesto e o timestamp originais.
Executar com uma única tarefa escritora e sem sobreposição de execuções.
A tarefa de gold roda após a confirmação do `MERGE`.

## Gold mensal

Produzir duas relações mensais e juntá-las por mês. A primeira contém uma linha por
mês nacional, com PTAX médio diário, IPCA do mês e meta Selic de fim de mês.
A segunda contém uma linha por mês, produto, praça/UF e unidade de preço, com média
das observações diárias e contagem de dias observados. No resultado, uma linha tem
a granularidade da relação de preços. Fazer `LEFT JOIN` dos preços aos indicadores
nacionais, mantendo nulos se faltar um indicador no mês. Guardar fonte de preço e
unidade para não misturar índices, preços, regiões ou frequências. O recorte anual
da PAM serve de contexto em uma relação anual à parte.

A especificação abrange uma gold com preços Cepea no uso privado local. Uma execução
que use o snapshot no workspace depende de autorização do Cepea. Para demonstrar a
mesma junção na Free Edition, usar preços sintéticos marcados ou uma série aberta com
termos verificados. A [ADR 0006](../adr/0006-cepea-como-snapshot.md) registra os critérios
de uso.

## Execução com as cotas da Free Edition

Usar um workspace, um metastore, um catálogo gravável com esquema de desenvolvimento,
um volume gerenciado e um SQL warehouse de até `2X-Small`. O caminho previsto usa um
pipeline serverless por disparo, sem clusters próprios, e um Job com uma execução
concorrente. Sequenciar pipeline, `MERGE` e gold reduz a pressão sobre o limite de
cinco tarefas de Jobs concorrentes por conta e um pipeline ativo por tipo. A coleta
local contorna a restrição de saída de rede por desenho. Um lote curto serve para
validar o fluxo antes de expandir o histórico. A cota de uso justo pode deixar o
compute indisponível até o fim do dia ou, em casos extremos, do mês. Os originais
e os marcadores permitem continuar após o restabelecimento.

Limites detalhados na [ADR 0005](../adr/0005-databricks-free-edition.md) e na
[documentação da Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations).

## Bundle e CI

| Caminho | Conteúdo |
|---|---|
| `databricks.yml` | Bundle, alvo `dev`, catálogo/esquema e exclusões de sincronização. |
| `resources/pipeline.yml` | Declaração inicial de um pipeline serverless. |
| `src/ingest/` | Clientes HTTP e parsers Python. Em etapa futura, o código Lakeflow e as tarefas SQL terão entradas próprias no bundle. |
| `tests/` | Testes unitários e fixtures de respostas reais do BCB e IBGE. |
| `.github/workflows/ci.yml` | `unittest` em push e pull request, com validação autenticada do bundle por disparo manual. |

`databricks bundle validate -t dev` usa a identidade autenticada no workspace.
No CI essa validação é opt-in via `workflow_dispatch`, com o ambiente GitHub
`databricks-dev` na branch padrão, a variável `DATABRICKS_HOST` e o segredo
`DATABRICKS_TOKEN` quando o workspace permite token de acesso. As variáveis
`DATABRICKS_CATALOG` e `DATABRICKS_SCHEMA` podem ajustar os nomes no CI. A validação local autenticada também
pode usar um perfil OAuth interativo. O esqueleto precisa das definições de datasets
e tarefas e das permissões no workspace para deploy e execução. A validação do
bundle, por si só, não executa o pipeline. Referências de
[comandos do bundle](https://docs.databricks.com/aws/en/dev-tools/cli/bundle-commands)
e [autenticação da CLI](https://docs.databricks.com/aws/en/dev-tools/cli/authentication).

## Verificação

- **Local agora:** Python 3.10+, biblioteca padrão, amostras pequenas e
  `python -B -m unittest discover -s tests -v`. Os parsers são funções puras.
  Os testes não dependem das APIs ao vivo nem de Spark.
- **Workspace, após implementar:** guardar os originais no volume, processar um
  lote, inspecionar esquema e chaves no Unity Catalog, repetir o lote e confirmar
  que a contagem e os valores da silver permanecem iguais. Inserir um registro
  inválido em um lote de teste para observar a expectation e a quarentena.
  Consultar a gold e registrar os resultados reais das atualizações.
