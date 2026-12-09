# Prova Real

> **O governo diz. Os dados confirmam?**

Projeto pessoal para conferir, com dados públicos e fontes independentes, se a vida do brasileiro está melhorando ou não: renda, comida, emprego e pobreza.

A regra do projeto: **cruzar fontes que não dependem umas das outras** (IBGE, DIEESE, Banco Central, Banco Mundial, CAGED, CadÚnico) e fazer a conta por conta própria. Se todas contam a mesma história, ela se sustenta. Se um número destoa, aí tem assunto.

## 🌐 Site

**[jmarcelogomesparreira-ship-it.github.io/prova-real](https://jmarcelogomesparreira-ship-it.github.io/prova-real/)**: tudo em gráficos interativos, explicado para qualquer pessoa.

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
src/            scripts em Python
dados/brutos/   o que veio da fonte, sem mexer
dados/          dados tratados
.github/        robôs que baixam e atualizam
```

## Cuidados com os números

- Valor em reais de anos diferentes só se compara **descontando a inflação** (valor real).
- **Mediana** diz mais sobre o "brasileiro comum" que a média, que é puxada pelos mais ricos.
- Pesquisa domiciliar costuma subestimar a renda do topo.
- PIB per capita alto não quer dizer que o dinheiro fica no bolso da população (cidade de usina, por exemplo).
