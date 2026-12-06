# Relatório da execução

**Data:** 2026-12-06

**Branch:** `feat/databricks-lakehouse`

A Fase 1 foi redesenhada para a Databricks Free Edition. A entrega implementa a coleta
e o parsing local do BCB SGS e do IBGE SIDRA. O bundle define a configuração inicial
de um pipeline Lakeflow serverless. A execução das camadas Delta no workspace continua
como etapa do [desenho](../design/fase-1-ingestao.md).

## Arquivos

| Alteração | Arquivos |
|---|---|
| Documentos criados | `docs/design/fontes-de-dados.md`, `docs/adr/0005-databricks-free-edition.md`, `docs/adr/0006-cepea-como-snapshot.md`, `docs/worker/REPORT.md` |
| Documentos atualizados | `README.md`, `docs/design/fase-1-ingestao.md`, `docs/adr/0001-airflow.md`, `docs/adr/0002-minio-parquet.md` |
| Ingestão e dependências | `src/ingest/bcb_sgs.py`, `src/ingest/ibge_sidra.py`, `requirements.txt` |
| Testes e fixtures | `tests/test_bcb_sgs.py`, `tests/test_ibge_sidra.py`, `tests/fixtures/bcb_sgs_ptax.json`, `tests/fixtures/bcb_sgs_ipca.json`, `tests/fixtures/ibge_sidra_ipca.json`, `tests/fixtures/ibge_sidra_pam.json` |
| Bundle e CI | `databricks.yml`, `resources/pipeline.yml`, `.github/workflows/ci.yml` |
| Legado | `legacy/big_data/README.md`, `legacy/big_data/src/convert.py`, `legacy/big_data/src/plot.py` |
| Snapshot local | 16 arquivos preservados em `data/cepea_snapshot/`, detalhados abaixo. |

Snapshot Cepea em `data/cepea_snapshot/`:

```text
processed/dolar/dolar_2015_2025_processed.csv
processed/milho/milho_2015_2025_processed.csv
processed/suinos/suino_carcaca_suina_especial_2015_2025_processed.csv
processed/suinos/suino_parana_2015_2025_processed.csv
processed/suinos/suino_rio_grande_sul_2015_2025_processed.csv
processed/suinos/suino_santa_catarina_2015_2025_processed.csv
processed/suinos/suino_sao_paulo_2015_2025_processed.csv
processed/suinos/suinos_minas_gerais_2015_2025_processed.csv
raw/dolar/dolar_2015_2025.xls
raw/milho/milho_2015_2025.xls
raw/suinos/suino_carcaca_suina_especial_2015_2025.xls
raw/suinos/suino_parana_2015_2025.xls
raw/suinos/suino_rio_grande_sul_2015_2025.xls
raw/suinos/suino_santa_catarina_2015_2025.xls
raw/suinos/suino_sao_paulo_2015_2025.xls
raw/suinos/suinos_minas_gerais_2015_2025.xlsx
```

## Comandos e verificações

- `git status --short --branch` confirmou o worktree. `cp -a` copiou os diretórios de
  origem. `diff -qr` confirmou cópias idênticas de `src/` e `data/`. `git check-ignore -v`
  confirmou que os dados Cepea continuam cobertos pelo `.gitignore`.
- Consultas `curl -fsS --max-time 25` às seis séries SGS, a `/values` do SIDRA e às
  rotas `/periodos` e `/metadados` da API Agregados verificaram amostras e metadados.
  A consulta SGS diária de 11 anos retornou HTTP 406. As consultas públicas foram
  espaçadas com `flock` e pausa entre requisições.
- `curl` baixou a planilha oficial de milho da Conab com HTTP 200. `file` confirmou
  o formato e a instalação local existente de `libreoffice --headless --convert-to csv`
  permitiu inspecionar as primeiras linhas da aba de produção numa área temporária
  do worktree. O código novo usa apenas a biblioteca padrão. Para o Cepea, a página
  pública foi conferida e `head -n 3 | cut -d ';' -f 1` mostrou as duas primeiras
  datas do CSV local de milho.
- `cmp` confirmou que as quatro fixtures preservam os bytes das respostas capturadas.
  Duas execuções com `python -B` chamaram `fetch_payload` e `parse_payload` contra as
  APIs públicas usando as janelas documentadas. PTAX e IPCA Alimentação e bebidas
  retornaram três observações cada.
- `databricks --version` retornou v1.22.1. `databricks bundle schema`, PyYAML e
  `jsonschema.Draft202012Validator` validaram a estrutura unificada do bundle e do
  recurso. PyYAML e `bash -n` conferiram a estrutura do workflow e o bloco shell.
- `databricks bundle validate -t dev` foi chamado com ambiente limpo, arquivo de
  configuração `/dev/null`, telemetria desabilitada e chamadas de rede bloqueadas
  por `strace`. A CLI carregou o bundle e o alvo `dev`, e encerrou com código 1 e
  `default auth: cannot configure default credentials`.
- `git diff --check` passou. Nenhum pacote foi instalado e não houve commit nem push.

## Testes unitários

```bash
/home/pedro-300/Documents/personal_data/remote-jobs-base-main/.venv/bin/python \
  -B -m unittest discover -s tests -v
```

**17 testes passaram** com Python 3.10.12. Sete do BCB SGS e dez do IBGE SIDRA.
A suíte cobre respostas reais, números decimais, períodos mensais e anuais,
marcadores de ausência, payloads inválidos e montagem das requisições com HTTP simulado.

## Limites da verificação

- A validação autenticada do bundle, a execução no GitHub Actions e o deploy e
  processamento no workspace dependem de uma conta Free Edition, permissões e
  credenciais. O workspace não foi acessado. As cotas do plano foram verificadas na
  [documentação oficial](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations).
- A ajuda geral do SIDRA ficou indisponível nas tentativas de leitura web e HTTP
  direto. A segunda retornou 403. Os metadados, as consultas das tabelas e a página
  oficial da PAM forneceram o contrato usado.
- A licença por tabela do SIDRA, a licença individual das séries SGS 189 e 433 e os
  termos de redistribuição da planilha derivada da Conab ficaram sem confirmação.
  A licença geral CC BY-NC 4.0 do Cepea e sua regra específica para transmissão de
  séries estão registradas no [inventário](../design/fontes-de-dados.md). O projeto
  preserva o snapshot local e condiciona a republicação a autorização específica.
  A consulta Cepea ficou no formulário público e no recorte local já disponível.
