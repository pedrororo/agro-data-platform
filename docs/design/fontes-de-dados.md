# Fontes de dados da Fase 1

Consultas feitas em 2026-12-06, sem credenciais. O recorte inicial da ingestão local cobre
BCB SGS e IBGE SIDRA. A Conab fica como fonte explorada e o Cepea como snapshot privado.

## Banco Central do Brasil — SGS

**Endpoint e formato.** `GET https://api.bcb.gov.br/dados/serie/bcdata.sgs.{código}/dados`
aceita `formato=json` ou `formato=csv` e filtros `dataInicial` e `dataFinal` em `dd/mm/aaaa`.
O JSON retorna uma lista de objetos com data e valor em texto, com ponto decimal. Desde
26/03/2025, consultas de séries diárias exigem filtro e têm janela máxima de 10 anos.
A consulta de PTAX de 01/01/2010 a 01/01/2021 retornou HTTP 406.
[Catálogo e aviso do BCB](https://dadosabertos.bcb.gov.br/dataset/1-taxa-de-cambio---livre---dolar-americano-venda---diario)

| SGS | Série e unidade | Frequência | Início do histórico | Anos até dez/2026, aprox. |
| --- | --- | --- | --- | ---: |
| 1 | Dólar comercial venda, denominado PTAX desde mar/1992. Unidade monetária corrente por US$ (hoje R$/US$) | Diária | [28/11/1984](https://dadosabertos.bcb.gov.br/dataset/1-taxa-de-cambio---livre---dolar-americano-venda---diario) | 42 |
| 11 | Selic efetiva, % ao dia | Diária | [04/06/1986](https://dadosabertos.bcb.gov.br/dataset/11-taxa-de-juros---selic) | 40 |
| 189 | IGP-M (FGV), variação % no mês | Mensal | [jun/1989](https://www3.bcb.gov.br/sgspub/consultarvalores/consultarValoresSeries.do?hdOidSeriesSelecionadas=189&method=consultarGraficoPorId) | 37 |
| 432 | Meta Selic do Copom, % ao ano | Diária | [05/03/1999](https://dadosabertos.bcb.gov.br/dataset/432-taxa-de-juros---meta-selic-definida-pelo-copom) | 28 |
| 433 | IPCA (IBGE), variação % no mês | Mensal | [jan/1980](https://www3.bcb.gov.br/sgspub/consultarvalores/consultarValoresSeries.do?hdOidSeriesSelecionadas=433&method=consultarGraficoPorId) | 47 |
| 1178 | Selic efetiva anualizada, base 252 dias úteis, % ao ano | Diária | [04/06/1986](https://dadosabertos.bcb.gov.br/dataset/1178-taxa-de-juros---selic-anualizada-base-252) | 40 |

**Licença e termos.** O catálogo aplica [ODbL](https://opendatacommons.org/licenses/odbl/1-0/)
às séries 1, 11, 432 e 1178. A consulta pública confirmou as séries 189 e 433. A licença
individual dessas duas séries no BCB ficou sem confirmação. Creditar o IBGE no IPCA. Para
o IGP-M, os termos do portal FGV IBRE exigem autorização para reproduzir seu conteúdo.
Confirmar direitos antes de redistribuir a série histórica do IGP-M.
[FAQ do BCB](https://dadosabertos.bcb.gov.br/pages/perguntas-frequentes), [termos da FGV IBRE](https://portalibre.fgv.br/termos-de-uso)

**Amostras de consultas bem-sucedidas.** São as duas primeiras observações de cada resposta,
com datas e valores do JSON. A série 432 tem observações no Carnaval. A PTAX e as duas séries
de Selic efetiva começam em 05/03 na janela consultada.

| Consulta | Primeiras observações (`data`, `valor`) |
| --- | --- |
| [1 · 03 a 07/03/2025](https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados?formato=json&dataInicial=03%2F03%2F2025&dataFinal=07%2F03%2F2025) | `05/03/2025, 5.7914` · `06/03/2025, 5.7489` |
| [11 · 03 a 07/03/2025](https://api.bcb.gov.br/dados/serie/bcdata.sgs.11/dados?formato=json&dataInicial=03%2F03%2F2025&dataFinal=07%2F03%2F2025) | `05/03/2025, 0.049037` · `06/03/2025, 0.049037` |
| [189 · jan a mar/2025](https://api.bcb.gov.br/dados/serie/bcdata.sgs.189/dados?formato=json&dataInicial=01%2F01%2F2025&dataFinal=31%2F03%2F2025) | `01/01/2025, 0.27` · `01/02/2025, 1.06` |
| [432 · 03 a 07/03/2025](https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados?formato=json&dataInicial=03%2F03%2F2025&dataFinal=07%2F03%2F2025) | `03/03/2025, 13.25` · `04/03/2025, 13.25` |
| [433 · jan a mar/2025](https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01%2F01%2F2025&dataFinal=31%2F03%2F2025) | `01/01/2025, 0.16` · `01/02/2025, 1.31` |
| [1178 · 03 a 07/03/2025](https://api.bcb.gov.br/dados/serie/bcdata.sgs.1178/dados?formato=json&dataInicial=03%2F03%2F2025&dataFinal=07%2F03%2F2025) | `05/03/2025, 13.15` · `06/03/2025, 13.15` |

## IBGE — SIDRA

**Endpoint e formato.** `GET https://apisidra.ibge.gov.br/values/t/{tabela}/n{nível}/{localidades}/v/{variável}/p/{período}/c{classificação}/{categorias}`.
Nas consultas abaixo, a resposta JSON traz o cabeçalho como primeiro objeto, `V` como
valor textual, `MN` como unidade e `D1C` a `D4C` como códigos de território, variável,
período e categoria, na ordem pedida. `-` representa zero absoluto. `X`, `..` e `...`
representam respectivamente sigilo, valor inaplicável e valor indisponível.
[Convenções do IBGE para a PAM](https://www.ibge.gov.br/explica/producao-agropecuaria/pr)

| Tabela e recorte | Frequência | Períodos disponíveis na consulta de metadados |
| --- | --- | --- |
| [7060](https://sidra.ibge.gov.br/tabela/7060) — IPCA, variação mensal (63), Brasil (nível 1), classificação por grupo (315) | Mensal | [jan/2020 a out/2026, 82 meses](https://servicodados.ibge.gov.br/api/v3/agregados/7060/periodos) |
| [5457](https://sidra.ibge.gov.br/tabela/5457) — PAM, quantidade produzida (214), Paraná (41, nível 3), soja em grão (classificação 782, categoria 40124) | Anual | [1974 a 2025, 52 anos](https://servicodados.ibge.gov.br/api/v3/agregados/5457/periodos) |

**Licença e termos.** São tabelas públicas agregadas do IBGE. O Plano de Dados Abertos
descreve o SIDRA como canal de disseminação e prevê reutilização de dados abertos. As
respostas consultadas não identificam uma licença nominal por tabela. Creditar o IBGE,
a pesquisa e o número da tabela nas amostras e nos indicadores derivados.
[Plano de Dados Abertos do IBGE](https://www.ibge.gov.br/np_download/novoportal/documentos_institucionais/Plano_de_Dados_Abertos_IBGE_2024_2025.pdf), [termos do portal](https://www.ibge.gov.br/acesso-informacao/acoes-e-programas/politica-de-privacidade.html)

| Consulta | Primeiras observações (período, valor) |
| --- | --- |
| [7060 · IPCA, Alimentação e bebidas (7170), Brasil](https://apisidra.ibge.gov.br/values/t/7060/n1/all/v/63/p/202501-202503/c315/7170) | `202501, 0.96%` · `202502, 0.70%` |
| [7060 · IPCA, índice geral (7169), Brasil](https://apisidra.ibge.gov.br/values/t/7060/n1/all/v/63/p/202501-202503/c315/7169) | `202501, 0.16%` · `202502, 1.31%` |
| [5457 · PAM, soja em grão, Paraná](https://apisidra.ibge.gov.br/values/t/5457/n3/41/v/214/p/2022-2024/c782/40124) | `2022, 13454457 toneladas` · `2023, 21553541 toneladas` |

## Conab — série histórica de safra de milho

A série de milho total soma a primeira, a segunda e a terceira safra. A Conab oferece um
download público em `.xls` com as abas `Área`, `Produtividade` e `Produção`. As colunas
representam safras e as linhas representam regiões, UFs e agregados. Há também um portal de
preços ao produtor, no atacado e no varejo. O recorte verificado aqui é o de safra.
[Série oficial de milho](https://www.gov.br/conab/pt-br/atuacao/informacoes-agropecuarias/safras/series-historicas/graos/milho) ·
[Preços agropecuários](https://www.gov.br/conab/pt-br/atuacao/informacoes-agropecuarias/precos-agropecuarios/precos-agropecuarios)

Os dados têm granularidade anual por safra e o levantamento de grãos é atualizado mensalmente.
A planilha consultada cobre 51 safras, de 1976/77 a 2026/27, com a última marcada como previsão
de novembro de 2026. A ingestão deve guardar a versão da planilha para distinguir revisões
de uma mesma safra. [Acompanhamento da safra de grãos](https://www.gov.br/conab/pt-br/atuacao/informacoes-agropecuarias/safras/safra-de-graos) ·
[Ficha da planilha](https://www.gov.br/conab/pt-br/atuacao/informacoes-agropecuarias/safras/series-historicas/graos/milho/milhototalseriehist.xls/view)

O portal declara **CC BY-ND 3.0 Não Adaptada** para seu conteúdo e informa que a Conab está
fora do escopo da Política de Dados Abertos do Executivo Federal. A exploração usa o download
com atribuição. A publicação de uma base transformada depende da confirmação dos termos aplicáveis
ao arquivo. [Dados abertos da Conab](https://www.gov.br/conab/pt-br/acesso-a-informacao/dados-abertos)

O `GET` abaixo devolveu HTTP 200 e `application/vnd.ms-excel`. O recorte traz as duas primeiras
linhas de dados da aba `Produção` da Conab e as duas primeiras safras, em mil toneladas.

```bash
curl --fail --silent --show-error --output MilhoTotalSerieHist.xls \
  'https://www.gov.br/conab/pt-br/atuacao/informacoes-agropecuarias/safras/series-historicas/graos/milho/milhototalseriehist.xls/@@download/file'
```

| Região/UF | 1976/77 | 1977/78 |
| --- | ---: | ---: |
| NORTE | 118,328 | 138,163 |
| RR | 4,9 | 3 |

## Cepea/Esalq-USP — snapshot de preços

O formulário público oferece seleção de produto, período, periodicidade e exportação em
planilha. A consulta da página retornou o formulário HTML com a lista inicial de downloads
vazia. O projeto usa os arquivos já depositados, com sete planilhas `.xls`, uma `.xlsx` e
oito CSVs processados separados por `;`. [Consulta ao banco de dados](https://cepea.org.br/br/consultas-ao-banco-de-dados-do-site.aspx)

O recorte local reúne oito séries com observações diárias em dias úteis de **02/01/2015 a
28/02/2025**. Inclui dólar, milho, suíno vivo em PR, RS, SC, SP e MG e carcaça suína
especial. O Cepea divulga o indicador do milho em dias úteis. O snapshot da fase 1 é fixo e
fica identificado pelo recorte e pelo hash de cada arquivo.
[Metodologia do indicador de milho](https://www.cepea.org.br/upload/kceditor/files/Metodologia%20Milho%281%29.pdf#page=9)

A licença geral declara CC BY-NC 4.0 e prevê uso não comercial com atribuição. A política
de direitos autorais pede autorização formal para retransmitir conteúdo e, na regra sobre
séries de preços, inclui o trecho “nem a transmissão de séries de preços.” O projeto mantém
a cópia privada para estudo e condiciona a republicação de séries à autorização específica
do Cepea. [Licença de uso de dados](https://cepea.org.br/br/licenca-de-uso-de-dados.aspx) ·
[Política de direitos autorais](https://cepea.org.br/br/politica-de-direitos-autorais-1.aspx)

A leitura real do CSV de milho verificou o cabeçalho `Data;À vista R$;À vista US$` e as
duas primeiras observações. A saída a seguir mostra as datas. Os valores ficam no arquivo
privado.

```bash
head -n 3 data/cepea_snapshot/processed/milho/milho_2015_2025_processed.csv | cut -d ';' -f 1
```

```text
Data
02/01/2015
05/01/2015
```
