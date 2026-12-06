# ADR 0005 — Databricks Free Edition para o lakehouse

**Status:** aceita (2026-12-06)

## Contexto

A Fase 1 precisa demonstrar uso de Delta Lake, Unity Catalog, Lakeflow Spark Declarative Pipelines
(anteriormente DLT) com expectations e Databricks Asset Bundles, hoje chamados de
Declarative Automation Bundles. A Free Edition permite exercitar esse fluxo em um workspace
pessoal. A ingestão e os testes devem continuar executáveis em Python numa máquina local.

## Opções

- **Airflow + MinIO + Parquet** (ADRs 0001 e 0002): caminho local com orquestração e armazenamento
  próprios. Exigiria uma segunda implementação para exercitar os recursos do Databricks.
- **Databricks Free Edition + coleta local**: armazenamento e processamento no Unity Catalog
  com Delta e Lakeflow. A coleta externa e os testes rodam na máquina local.

## Decisão

Usar a segunda opção como caminho principal. Esta decisão substitui as ADRs
[0001](0001-airflow.md) e [0002](0002-minio-parquet.md). Depositar os originais de BCB e IBGE em
um volume gerenciado do Unity Catalog. Executar um pipeline serverless por disparo para bronze
e preparação da silver. Fazer o `MERGE` numa tabela Delta gerenciada do Unity Catalog em uma
tarefa subsequente e calcular a gold no mesmo fluxo. Controlar a configuração no bundle.
O tratamento do snapshot Cepea segue a [ADR 0006](0006-cepea-como-snapshot.md).

## Limites da Free Edition e consequências

| Limite oficial consultado em 2026-12-06 | Decisão de desenho |
|---|---|
| Compute exclusivamente serverless, sem configuração de clusters próprios | Um pipeline Lakeflow serverless, em modo disparado, com armazenamento gerenciado. |
| Internet de saída restrita a domínios de confiança | Consumir BCB e IBGE fora do workspace e subir os arquivos com a CLI autenticada ou pela interface. |
| Um pipeline ativo por tipo e até cinco tarefas de Jobs simultâneas por conta | Um único pipeline e tarefas em sequência, com uma execução concorrente do Job. |
| Um SQL warehouse de até `2X-Small` | Usar o warehouse do workspace para o SQL e processar lotes pequenos. |
| Um workspace e um metastore, sem console nem APIs de conta e sem locais próprios de armazenamento do workspace | Isolar por esquema no Unity Catalog e usar o catálogo gravável e o armazenamento disponíveis no workspace. |
| Cota de uso justo. Ao esgotá-la, o compute fica indisponível pelo restante do dia e, em casos extremos, do mês. Dados e configurações persistem. O plano é para uso não comercial e não tem SLA. | Começar com amostras, fazer backfill em janelas e retomar do último lote confirmado quando a cota voltar. A página consultada não informa um total numérico de DBUs. |

Fontes oficiais em [limites da Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations)
e [recursos disponíveis na Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition).

O bundle desta entrega é um esqueleto. O teste local verifica contratos de coleta e parsing.
A comprovação no workspace depende de uma conta Free Edition, autenticação no workspace,
permissões nos objetos do Unity Catalog e da implementação das tarefas descritas no
[desenho da Fase 1](../design/fase-1-ingestao.md).
