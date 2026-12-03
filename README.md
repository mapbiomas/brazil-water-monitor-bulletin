# Boletim do Monitor da Água — MapBiomas Água

**Página:** https://mapbiomas.github.io/brazil-water-monitor-bulletin/
**Repositório:** https://github.com/mapbiomas/brazil-water-monitor-bulletin

> Este é o repositório oficial do boletim no MapBiomas. A versão de teste em `pedrogalve00/boletim-monitor-agua` deixa de ser atualizada.

Página única (`index.html`), no mesmo modelo do boletim do Monitor do Fogo: não tem build nem servidor.
Ao abrir, ela baixa as planilhas mensais do Monitor e os contornos (série considerada **a partir de 2019**, `ANO_INICIO` no código), acha sozinha o último mês com dados, faz as
contas no navegador e monta o boletim em slides 16:9, no visual do factsheet do MapBiomas Água
(Montserrat, logo no cabeçalho, número da página, barra azul). **Exportar PDF** usa a impressão do navegador.


## Estrutura

```
index.html                          página do boletim
img/logo_mapbiomas_agua.png         logo do cabeçalho (troque pelo arquivo oficial, se quiser)
dados/                              estatísticas mensais do Monitor (trocar todo mês)
  stats_bioma_v6.csv
  stats_estado_v6.csv
  stats_bacia_n1_v6.csv            bacias hidrográficas nível 1 (DHN250 nível 1)
  stats_bacia_n2_v6.csv            bacias hidrográficas nível 2 (DHN250 nível 2)
  stats_municipio_v6.csv           municípios (opcional; com colunas uf e bioma, se houver)
geo/                                contornos simplificados (gerar uma vez)
  bioma.geojson  estado.geojson  bacia_n1.geojson  bacia_n2.geojson
gee/exportar_contornos_boletim.js   script do Earth Engine que exporta os contornos
```

## Uma vez: gerar os contornos

Os contornos vêm dos **mesmos assets usados nas estatísticas** do Monitor:

| Arquivo | Asset | Código / nome |
|---|---|---|
| `bioma.geojson` | `projects/mapbiomas-territories/assets/TERRITORIES/BRAZIL/WORKSPACE/BIOMES/BIOMES_v4` | `FEATURE_ID` / `NAME` |
| `estado.geojson` | `projects/mapbiomas-territories/assets/PLATFORM/demo/mapbiomas/brazil/territories/ESTADOS_IBGE_2025_F7EAF953/3f95fd9d-4b26-4243-8612-37b9d5b12a55` | `FEATURE_ID` / `NM_UF` |
| `bacia_n1.geojson` | `projects/mapbiomas-territories/assets/TERRITORIES-STAGING/BRAZIL/WORKSPACE/DHN250_LEVEL_1/DHN250_LEVEL_1_v2` | `FEATURE_ID` / `NAME` |
| `bacia_n2.geojson` | `projects/mapbiomas-territories/assets/TERRITORIES-STAGING/BRAZIL/WORKSPACE/DHN250_LEVEL_2/DHN250_LEVEL_2_v3` | `FEATURE_ID` / `NAME` |

1. Rode `gee/exportar_contornos_boletim.js` no Code Editor e as 4 tarefas (Drive → `boletim_contornos`).
2. Limpe os arquivos (só polígonos, simplificação 0,005°, 4 casas decimais) e confira se `code` e `name` batem com as planilhas.
3. Coloque os 4 arquivos em `geo/`.

## Todo mês

1. Substitua os 4 CSVs `stats_*_v6.csv` em `dados/` (mesmos nomes; colunas `nivel, feature_id, nome, ano, mes, ha_agua_obs, ha_agua_est, ha_agua, n_cartas` — a página usa `ha_agua`, tira os colchetes dos nomes e ignora `feature_id` 0 "sem feição" nas bacias; nos estados, o `feature_id` 0 é o Rio Grande do Sul), **só com os anos de 2019 em diante** — a página ignora anos anteriores, mas o que está no repositório fica público.
   **Municípios:** a planilha do Monitor vem sem UF e com acentos quebrados; antes de subir, passe-a pelo `scripts/casar_municipios.py`
   (ele liga cada `feature_id` à lista do IBGE, resolve nomes repetidos pela soma dos estados e grava a versão enxuta, ~20 MB):
   ```
   python3 scripts/casar_municipios.py stats_municipio_v6.csv dados/stats_estado_v6.csv municipios.csv estados.csv ligacao.csv dados/stats_municipio_v6.csv
   ```
   `municipios.csv` e `estados.csv` vêm de github.com/kelvins/municipios-brasileiros (pasta `csv/`). Sem a planilha, o slide 9 mostra um aviso.
   Se a versão das planilhas mudar (ex.: `_v7`), troque `VERSAO_DADOS` no início do `index.html` e os nomes dos arquivos em `dados/`.
2. Publique: commit na branch `main`. O GitHub Pages atualiza a página em alguns minutos (se aparecer a versão antiga, Ctrl+Shift+R).
3. Abra a página → **Exportar PDF**.

> Se o último mês da planilha só repetir o mês anterior (ex.: dezembro = novembro na maioria dos biomas), a página abre no mês anterior e mostra um aviso no topo. O mês repetido continua disponível no seletor.

## Slides

| | Conteúdo |
|---|---|
| 1 | Capa: Monitor da Água · Superfície de água no Brasil · período da série |
| 2 | Brasil (soma dos biomas): água do mês, triângulos vs média do mês, vs mês anterior e vs ano anterior, linhas mensais por ano (ano do boletim em azul-escuro, média em laranja), barras do mesmo mês em cada ano, posição do mês na série e variação sazonal média do mês anterior para o mês do boletim |
| 3 | Biomas: mapa do desvio, ranking da variação absoluta, anel com quantos ficaram abaixo da média (vermelho) e acima (azul), caixas do maior ganho e da maior perda (com posição no mês e no ranking histórico) |
| 4 | Superfície de água mensal nos 6 biomas + destaques do bioma com maior perda e maior ganho relativos + legenda |
| 5 | UFs: mapa com siglas, ranking das 27 UFs, anel e caixas |
| 6 | Bacias hidrográficas nível 1 (DHN250): mapa, ranking de ganhos e perdas, anel e caixas |
| 7 | Bacias hidrográficas nível 2 (DHN250): mapa, 10 maiores ganhos e 10 maiores perdas, anel e caixas |
| 8 | Ranking histórico do Brasil: posição do mês entre todos os meses da série e os 10 meses de maior perda e de maior ganho relativos |
| 9 | Municípios: 10 maiores perdas e 10 maiores ganhos em relação à média histórica do mês e maior perda e maior ganho de cada região, tudo em hectares (precisa de `stats_municipio_v6.csv`) |

Nos slides de Biomas, UFs e Bacias hidrográficas nível 1 e 2, as caixas da direita destacam o **maior ganho e a maior perda absolutos (ha)** e o maior aumento/redução em relação ao mês anterior; ao lado do mapa ficam os destaques **relativos (%)**. Há também uma mensagem sob o mapa (onde estão as maiores perdas e ganhos) e sob o gráfico (quantos ficaram acima/abaixo da média, saldo e comparação com o mês anterior); as caixas de destaque também mostram a variação em relação ao mês anterior.

Cada gráfico e mapa tem botões **PNG** (fundo transparente, 4× a tela) e **CSV**. **Baixar dados (CSV)** traz
todos os territórios. As contas são as mesmas do Colab `boletim_agua_mensal.ipynb`.

## Endereços úteis

- `index.html?mes=2025-06` → um mês específico (também no seletor do topo)
- `index.html?dados=https://.../&geo=https://.../` → ler de outras pastas públicas

## Formato das planilhas e contornos

- O `code` de cada contorno é o `FEATURE_ID` do asset, igual ao `feature_id` das planilhas (nos estados não é o código IBGE).
- O mapa liga contorno e planilha pelo nome e, se não achar, pelo código.
- No asset de estados o Rio Grande do Sul tem `FEATURE_ID` 0, e a planilha o chama de "sem feição"; a página o renomeia para Rio Grande do Sul.
  Nas planilhas de bacias, "sem feição" (água fora dos polígonos do DHN250, ~1,8 Mha, quase constante) continua de fora.
- Nomes com acento quebrado na planilha (ex.: `Amap\ufffd`) são corrigidos pelo nome do contorno.

## Publicação (GitHub Pages)

Configurado uma vez em **Settings → Pages → Build and deployment**: *Deploy from a branch*, branch `main`, pasta `/ (root)`.
O arquivo `.nojekyll` na raiz faz o GitHub publicar os arquivos como estão.

## Convenções de texto

- O território de cada slide aparece destacado no título (Brasil, biomas, UFs, bacias, municípios), para facilitar a navegação.
- A posição no mês segue o lado do desvio: abaixo da média conta de baixo ("5º menor outubro"), acima conta de cima ("3º maior outubro").
- Tudo o que compara com o mês anterior fica junto, na caixa tracejada "Em relação a … (mês anterior)".
