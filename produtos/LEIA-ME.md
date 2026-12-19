# Pasta `produtos` — lista de produtos e preços de venda do site

| Arquivo | Para que serve |
|---|---|
| `produtos.csv` | **Lista mestra.** Um produto por linha, com preço de venda. É dela que o site é gerado. |
| `atualizacoes/` | Onde você coloca o arquivo novo (relatório do sistema ou planilha). |
| `atualizacoes/processados/` | Para onde o arquivo vai depois de aplicado (não é aplicado de novo). Fica fora do GitHub. |
| `historico/alteracoes.csv` | Registro de cada mudança: data, arquivo, código, campo, antes e depois. |
| `historico/backup/` | Cópia da lista mestra antes de cada atualização. Fica fora do GitHub. |
| `PENDENCIAS.csv` | O que o script barrou ou que falta completar. Confira sempre. |
| `MODELO_ATUALIZACAO.csv` | Modelo da planilha manual (copie para `atualizacoes/` e edite). |

## Colunas de `produtos.csv`

| Coluna | Conteúdo |
|---|---|
| CODIGO | Código do sistema, 6 dígitos (o script repõe zeros que o Excel apagar: 934 → 000934) |
| DESCRICAO | Nome do produto como aparece no site |
| PRECO_VENDA | Preço de venda em R$, com vírgula (ex.: 29,90) |
| GRUPO | Cabelo · Unhas · Maquiagem · Acessórios · Pele e corpo · Perfumaria e higiene · Outros |
| SUBCATEGORIA | Texto livre (ex.: Esmaltes, Tinturas) — vira filtro no site |
| IMAGEM | Nome do arquivo em `assets/` (ex.: `ESMALTE X.jpg` ou `_CONFERIR/ESMALTE X.jpg`) |
| FOTO | CONFERIDA ou APROXIMADA (aproximada mostra aviso ao cliente) |
| ULTIMAS_UNIDADES | SIM mostra o selo "Últimas unidades" |
| ATIVO | SIM aparece no site · NAO fica guardado mas não aparece |

O saldo de estoque **não** vai para o site nem para o GitHub — só a marca SIM/NAO de últimas unidades.

## Como atualizar

1. Coloque o arquivo em `produtos/atualizacoes/`:
   - **Relatório do sistema** "Produtos com preço alterados" exportado em CSV — use do jeito que sai do sistema; ou
   - **Planilha manual** no formato do `MODELO_ATUALIZACAO.csv` — só `CODIGO` é obrigatório; colunas vazias não mudam nada.
2. Dê dois cliques em `ATUALIZAR_SITE.bat` (na pasta SITE-CLAUDE):
   - opção **1 – Simular**: mostra o que vai mudar, sem gravar;
   - opção **2 – Aplicar**: grava.
3. Abra `PENDENCIAS.csv` e resolva o que estiver listado.
4. Envie ao GitHub.

## Regras que o script aplica

- **Código existente** → substitui o preço (e, na planilha manual, os outros campos preenchidos).
- **Código novo** →
  - pela planilha manual com descrição, preço e grupo válido: entra **ativo**;
  - pelo relatório do sistema (que não traz grupo nem foto): entra **inativo** e vai para as pendências; complete GRUPO, IMAGEM e ATIVO=SIM numa planilha manual.
- **No relatório do sistema** vale a alteração de data mais recente de cada código. Descrições com ";" são corrigidas.
- **Preço vazio, zero ou ilegível** → barrado.
- **Variação acima de 50%** → barrada, para pegar erro de digitação. Para aplicar mesmo assim, use a planilha manual com `CONFIRMAR=SIM` na linha.
- **Código repetido** em `produtos.csv` → o script para e não grava nada.
- **Foto que não existe** em `assets/` → o produto aparece sem foto e vai para as pendências.

## Editar no Excel

- Abra `produtos.csv` direto no Excel. Para salvar, use "CSV (separado por vírgulas)" — no Excel em português ele já grava com ";".
- O script aceita o arquivo salvo pelo Excel (ANSI) ou em UTF-8.
- Não edite `catalogo_radical.js` à mão: ele é refeito a cada atualização.
