# agro-data-platform

Plataforma de dados de preços agro e indicadores econômicos, construída em fases
como projeto de aprendizado de engenharia de dados.

| Fase | Tema | Status |
|---|---|---|
| 1 | Lakehouse Databricks (Unity Catalog, Delta Lake e Lakeflow) | desenho + ingestão local |
| 2 | Modelagem com dbt | — |
| 3 | Qualidade e contratos de dados | — |
| 4 | Servir dados (portal-dashboards, Metabase) | — |
| 5 | Streaming | — |
| 6 | Escala do lakehouse | — |
| 7 | Nuvem, Terraform e governança (LGPD) | — |

## Executar os testes

Na raiz do repositório, com Python 3.10 ou superior:

```bash
python3 -B -m unittest discover -s tests -v
```

Os testes usam a biblioteca padrão e fixtures reais pequenas do BCB SGS e do IBGE SIDRA.
As chamadas HTTP dos testes são simuladas. Nos módulos em `src/ingest/`, `fetch_payload`
busca a resposta original da API pública e `parse_payload` a converte em observações.

## Usar o Databricks

O volume do Unity Catalog, as tabelas Delta, o pipeline Lakeflow serverless e a validação
autenticada do bundle exigem um workspace [Databricks Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition).
Para validar o esqueleto, use uma CLI Databricks autenticada e informe o catálogo gravável
e o esquema do workspace. Os valores padrão são `workspace` e `fase1`.

```bash
databricks bundle validate -t dev
```

Para outro catálogo ou esquema, passe `--var 'catalog=meu_catalogo,schema=meu_esquema'`.

O deploy exige credenciais, permissões no Unity Catalog e a implementação das definições
de datasets e tarefas descritas no desenho. No GitHub Actions, os testes rodam em
push e pull request. A validação do bundle usa disparo manual na branch padrão e
credenciais configuradas no ambiente `databricks-dev`.

O snapshot Cepea em `data/cepea_snapshot/` é uma cópia local para estudo. Uma publicação
ou transferência para o workspace exige autorização específica do Cepea.

- [Desenho da Fase 1](docs/design/fase-1-ingestao.md)
- [Fontes de dados e termos de uso](docs/design/fontes-de-dados.md)
- [Decisões de arquitetura](docs/adr/)
