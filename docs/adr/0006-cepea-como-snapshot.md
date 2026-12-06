# ADR 0006 — Cepea como snapshot local

**Status:** aceita (2026-12-06)

## Contexto

O projeto `big_data` reúne o histórico coletado manualmente de dólar, milho, suíno vivo e
carcaça suína entre 2015 e 2025. O Cepea publica uma licença geral CC BY-NC 4.0 e uma
política específica que restringe a transmissão de séries de preços. O projeto segue
a interpretação conservadora enquanto a aplicação dessas regras ao snapshot
permanecer sem esclarecimento.
[Licença de uso de dados](https://cepea.org.br/br/licenca-de-uso-de-dados.aspx) ·
[Política de Direitos Autorais do Cepea](https://cepea.org.br/br/politica-de-direitos-autorais-1.aspx).

## Decisão

Preservar uma cópia estática em `data/cepea_snapshot/` para uso local, com as planilhas e
os CSVs originais. Versionar o código legado e manter o snapshot fora do Git, de artefatos
de CI, do bundle e do workspace. Qualquer transmissão ou republicação de séries do
Cepea, incluindo uma gold que permita recuperar seus valores, exige autorização específica.
A referência ao Cepea acompanha o trabalho privado com o snapshot.

A [ADR 0003](0003-cepea-deposito-manual.md) registra a origem manual. Qualquer atualização do
snapshot depende de revisão dos termos e, quando aplicável, de permissão do Cepea.
A [ADR 0004](0004-sem-libreoffice.md) continua como referência para a leitura de planilhas
numa futura revisão autorizada. A cópia preserva os scripts de origem, incluindo suas
dependências históricas.

## Consequências

- A transformação mensal prevê a junção com o snapshot Cepea em uso local. A execução no
  Databricks com esses preços fica condicionada à autorização para transferi-los e usá-los
  no workspace.
- A demonstração no Databricks usa uma série de preços com redistribuição permitida ou
  uma amostra sintética identificada como tal. A [pesquisa das fontes](../design/fontes-de-dados.md)
  reúne os termos e as limitações encontrados.
