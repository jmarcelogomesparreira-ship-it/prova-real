# Prova Real

> **O governo diz. Os dados confirmam?**

Projeto pessoal para conferir, com dados públicos e fontes independentes, se a vida do brasileiro está melhorando ou não: renda, comida, emprego e pobreza.

A regra do projeto: **cruzar fontes que não dependem umas das outras** (IBGE, DIEESE, Banco Central, Banco Mundial, CAGED, CadÚnico) e fazer a conta por conta própria. Se todas contam a mesma história, ela se sustenta. Se um número destoa, aí tem assunto.

## 🌐 Site

**[jmarcelogomesparreira-ship-it.github.io/prova-real](https://jmarcelogomesparreira-ship-it.github.io/prova-real/)**: tudo em gráficos interativos, explicado para qualquer pessoa, no PC ou no celular.

![Página inicial](docs/prints/inicio.jpg)

| 🛒 Cesta básica | 🏙️ Qualquer cidade do Brasil |
|---|---|
| ![Cesta básica](docs/prints/cesta.jpg) | ![Cidade](docs/prints/cidade_iturama.jpg) |

| 🧮 Em qual faixa de renda a sua casa está? | 📱 No celular |
|---|---|
| ![Faixa de renda](docs/prints/faixa_renda.jpg) ![Réguas de pobreza](docs/prints/reguas_pobreza.jpg) | ![Celular](docs/prints/celular_tour.jpg) |

**O que tem no site:**
- 9 abas: início, cesta básica, renda, cidades, benefícios, comida, pobreza, quem paga e glossário
- Busca dos 5.570 municípios (PIB, renda, empregos, benefícios)
- Calculadoras: inflação ("quanto valeria hoje"), "em qual faixa você está", "crie sua própria linha de pobreza"
- Caixas 📚 *Aprenda* (conceitos explicados), 🔍 *Prova real* (onde as fontes batem ou não) e ⚠️ *Cuidado*
- Veredito geral em 6 frases, tour de boas-vindas e botão de compartilhar
- Atualiza sozinho: os robôs regeneram `dados/site/` todo mês

## 🧾 O veredito

| | Pergunta | Resposta curta |
|---|---|---|
| ⚠️ | O salário compra mais comida? | Mais que em 1995 (1,02 → 1,78 cestas), menos que no pico de 2018 (2,14). Comida sobe mais que a inflação. |
| ✅ | A renda está subindo? | Mediana +41% real (2012-2025), mas quase tudo depois de 2022. Pobres cresceram mais que ricos. |
| ⚠️ | O PIB fica na cidade? | Só ~39% vira renda das famílias. Em Iturama, ~34% ("efeito usina" moderado). |
| ℹ️ | Quem depende de benefício? | 18,8 milhões de famílias no Bolsa Família; benefícios = 6,4% da renda do país. |
| ✅ | O povo come mais e melhor? | Fome no menor nível já medido (3,1% em 2024), mas ultraprocessados em alta. |
| ⚠️ | Quantos são pobres? | De 3,6% a 62%, dependendo da régua. Pobreza caiu nas réguas fixas; desigualdade quase parada. |

| ⚖️ | Quem trabalha × quem recebe? | 51,7 milhões de formais no setor privado × 46,4 milhões de pessoas em casas com Bolsa Família; 13,2 milhões no setor público. |

**E o governo fala a verdade?** Nas contas, sim: IBGE e Banco Central bateram com fontes independentes (DIEESE, Banco Mundial, Rede PENSSAN, Portal da Transparência) em todas as conferências. O que dá para discutir é **qual número se escolhe mostrar**.

## Perguntas

1. **O salário compra mais ou menos comida?** Cesta básica × salário mínimo × inflação
2. **A renda real está subindo?** Média e mediana, por cor/raça, região e escolaridade (PNAD)
3. **Quanto cada cidade movimenta?** PIB municipal × renda das famílias × empregos formais
4. **Quem depende de benefício?** Bolsa Família / CadÚnico por município
5. **O povo está comendo mais e melhor?** Insegurança alimentar (EBIA) e qualidade da dieta (POF)
6. **Linha de pobreza:** como o Brasil fica nas réguas do Banco Mundial, da União Europeia e dos EUA

## Roteiro

| Passo | O quê | Situação |
|---|---|---|
| 1 | Estrutura + sonda das fontes (o que dá pra baixar) | feito |
| 2 | [Cesta básica × salário mínimo × IPCA](relatorios/passo2.md) | feito |
| 3 | [Renda real (PNAD)](relatorios/passo3.md) | feito |
| 4 | [Cidades: PIB, renda, empregos](relatorios/passo4.md) | feito |
| 5 | [Benefícios sociais](relatorios/passo5.md) | feito |
| 6 | [Comida: quantidade e qualidade](relatorios/passo6.md) | feito |
| 7 | [Linhas de pobreza internacionais](relatorios/passo7.md) | feito |
| 8 | [Quem trabalha, quem paga, quem recebe](relatorios/passo8.md) | feito |

## Resultados

- **[Passo 2 · O salário compra mais ou menos comida?](relatorios/passo2.md)**

![Cestas por salário](graficos/passo2_cestas_por_salario.png)

- **[Passo 3 · A renda real do brasileiro está subindo?](relatorios/passo3.md)**

![Quem ganhou mais](graficos/passo3_crescimento_faixas.png)

- **[Passo 4 · Quanto cada cidade movimenta, e quanto fica no bolso do povo?](relatorios/passo4.md)**

![Iturama e vizinhos](graficos/passo4_iturama_vizinhos.png)

- **[Passo 5 · Quem depende de benefício?](relatorios/passo5.md)**

![Benefícios por estado](graficos/passo5_estados.png)

- **[Passo 6 · O povo está comendo mais e melhor?](relatorios/passo6.md)**

![Insegurança alimentar](graficos/passo6_inseguranca_serie.png)

- **[Passo 7 · Quantos brasileiros são pobres? Depende da régua](relatorios/passo7.md)**

![Réguas de pobreza](graficos/passo7_reguas.png)

## Como funciona

Os dados são baixados por robôs no **GitHub Actions** (aba *Actions* do repositório), direto das fontes oficiais. Nada é digitado à mão.

```
index.html      o site (uma página só, lê dados/site/)
src/            scripts em Python (passoNa = baixa, passoNb = analisa, site_dados = prepara o site)
dados/brutos/   o que veio da fonte, sem mexer
dados/passoN/   dados tratados de cada passo
dados/site/     arquivos leves que o site lê
relatorios/     relatórios em texto de cada passo
graficos/       gráficos dos relatórios
.github/        robôs que baixam e atualizam
```

## Cuidados com os números

- Valor em reais de anos diferentes só se compara **descontando a inflação** (valor real).
- **Mediana** diz mais sobre o "brasileiro comum" que a média, que é puxada pelos mais ricos.
- Pesquisa domiciliar costuma subestimar a renda do topo.
- PIB per capita alto não quer dizer que o dinheiro fica no bolso da população (cidade de usina, por exemplo).
