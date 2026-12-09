. Passo 4 · Quanto cada cidade movimenta, e quanto fica no bolso do povo?

*Gerado automaticamente. PIB dos Municípios (IBGE, 2002–2023), Censos 2010 e 2022, Cadastro Central de Empresas (2006–2021). A tabela completa dos 5.570 municípios está em [`dados/passo4/municipios.csv`](../dados/passo4/municipios.csv).*

.. Resposta curta

- No Brasil todo, a renda que as famílias declararam no Censo 2022 equivale a **39% do PIB**. O resto é lucro de empresas, impostos, depreciação e renda que sai da cidade.
- Entre os Censos de 2010 e 2022, a renda real por pessoa **subiu em 5.062 de 5.570 municípios**, onde moram **63%** dos brasileiros.
- Renda média por pessoa no Brasil (Censo): R$ 767 em 2010 → R$ 1.638 em 2022, ou **+4% acima da inflação**.
- Moradores com até ¼ de salário mínimo por pessoa: **12,5% em 2010 → 10,4% em 2022**. Até ½ salário mínimo: **30,9% → 28,9%**. Cuidado: o salário mínimo também subiu acima da inflação no período, então a régua ficou mais alta.

![PIB x renda](../graficos/passo4_pib_x_renda.png)

.. Iturama

- **PIB 2023: R$ 2,86 bilhões**, ou **R$ 6.234 por habitante por mês**.
- Mas a **renda das famílias por pessoa (Censo 2022) foi de R$ 1.765/mês** (mediana R$ 1.212). Cerca de **34%** do PIB vira renda de quem mora na cidade (Brasil: 39%).
- A indústria respondia por **43%** do valor adicionado em 2021. É o efeito usina: a produção é contada onde a usina está, mas parte do valor vira lucro da empresa, impostos e compras de fora. Em Iturama o efeito existe, mas é moderado: a cidade fica um pouco abaixo da média do país, bem longe dos casos extremos lá embaixo.
- Ranking em Minas (853 cidades): **75º em PIB por habitante**, mas **31º em renda das famílias por pessoa**.
- Renda real por pessoa entre 2010 e 2022: **+15%** (mediana: +16%). Moradores com até ½ salário mínimo por pessoa: **16,8% em 2010 → 14,6% em 2022**.
- PIB por habitante real: chegou a R$ 9.896/mês em 2007 e está em R$ 6.234 em 2023 (corrigido pelo IPCA; preço do açúcar e do etanol mexe muito nesse número).
- Empregos formais (assalariados): **6.037** em 2006 → **10.077** em 2021. Salário médio real: **+25%** no período.
- Pretos e pardos: **52%** da população. Renda por pessoa em 2022: brancos R$ 2.152, pardos R$ 1.410, pretos R$ 1.351.

![Iturama e vizinhos](../graficos/passo4_iturama_vizinhos.png)

| Cidade | População | PIB/hab/mês | Renda/pessoa/mês | Renda ÷ PIB | Renda real 2010→22 | Até ½ SM | Indústria no PIB |
|---|---|---|---|---|---|---|---|
| Frutal | 58.588 | R$ 4.388 | R$ 1.600 | 36% | +5% | 17,5% | 17% |
| **Iturama** | 38.295 | R$ 5.231 | R$ 1.765 | 34% | +15% | 14,6% | 43% |
| Campina Verde | 18.011 | R$ 2.729 | R$ 1.558 | 57% | +19% | 18,1% | 6% |
| Fronteira | 14.540 | R$ 4.291 | R$ 1.355 | 32% | +12% | 23,9% | 73% |
| Itapagipe | 13.690 | R$ 3.352 | R$ 1.635 | 48% | +11% | 19,4% | 18% |
| Carneirinho | 9.422 | R$ 3.984 | R$ 1.589 | 40% | +3% | 11,3% | 17% |
| Limeira do Oeste | 8.687 | R$ 3.896 | R$ 1.567 | 40% | +33% | 12,7% | 32% |
| São Francisco de Sales | 5.732 | R$ 2.812 | R$ 1.314 | 47% | +2% | 25,4% | 5% |
| União de Minas | 3.828 | R$ 3.228 | R$ 1.279 | 40% | +22% | 24,3% | 4% |

![Iturama série](../graficos/passo4_iturama_serie.png)

.. Onde o PIB menos vira renda (cidades com 10 mil habitantes ou mais)

São cidades de mineração, petróleo, hidrelétrica ou grande indústria: produzem muito, mas o dinheiro não fica nas casas.

| Cidade | UF | PIB/hab/mês | Renda/pessoa/mês | Renda ÷ PIB | Maior setor |
|---|---|---|---|---|---|
| São Francisco do Conde | BA | R$ 54.565 | R$ 794 | 1% | industria (68%) |
| Saquarema | RJ | R$ 70.167 | R$ 1.491 | 2% | industria (76%) |
| Presidente Kennedy | ES | R$ 49.770 | R$ 1.102 | 2% | industria (79%) |
| Maricá | RJ | R$ 66.909 | R$ 1.708 | 3% | industria (77%) |
| Ilhabela | SP | R$ 59.430 | R$ 1.971 | 3% | industria (70%) |
| São João da Barra | RJ | R$ 29.150 | R$ 986 | 3% | industria (51%) |
| Quissamã | RJ | R$ 31.608 | R$ 1.108 | 4% | industria (73%) |
| São Desidério | BA | R$ 24.153 | R$ 922 | 4% | agro (75%) |
| Vitória do Xingu | PA | R$ 21.821 | R$ 838 | 4% | industria (92%) |
| Santo Antônio dos Lopes | MA | R$ 18.162 | R$ 718 | 4% | industria (93%) |

.. A renda melhorou entre os Censos?

![Renda 2010-2022](../graficos/passo4_renda_2010_2022.png)

.. Cuidados

- "Renda ÷ PIB" é aproximado: o Censo pergunta a renda de um mês típico (sem 13º, por exemplo) e o PIB é anual. Serve para comparar cidades entre si, não como número exato.
- O PIB por município de 2023 já saiu, mas a divisão por setor só vai até 2021.
- O Cadastro Central de Empresas conta empregos de empresas sediadas na cidade; não inclui informal nem MEI sem empregado.

.. Fontes

IBGE/SIDRA: PIB dos Municípios (tabela 5938), Estimativas de População (6579), Censo 2010 (3578) e 2022 (10295, 10296, 9605), Cadastro Central de Empresas (1685). IPCA: tabela 1737.
