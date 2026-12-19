# Radical Chik Cosméticos — site catálogo

Site estático (HTML + JS, sem servidor) para captar contatos: Clube Radical Chik, encomendas, cadastro de profissionais e pedido pelo WhatsApp, com catálogo completo.
Configuração da loja (WhatsApp, Instagram, horário, benefício de aniversário, planilha de leads): bloco `CONFIG` no início do script do `index.html`.
Pode ser publicado no GitHub Pages: a página inicial é `index.html`.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `index.html` | Site |
| `produtos/produtos.csv` | **Lista mestra de produtos e preços de venda** (abre no Excel) |
| `produtos/` | Atualizações, histórico, pendências e modelo de planilha — ver `produtos/LEIA-ME.md` |
| `ATUALIZAR_SITE.bat` | Dois cliques: aplica as atualizações e refaz o catálogo do site |
| `catalogo_radical.js` | Catálogo usado pelo site — **gerado**, não editar à mão |
| `assets/` | Fotos dos produtos (`.jpg`); `assets/_CONFERIR/` = fotos em revisão |
| `assets/_indice_imagens.csv` | Índice código → arquivo de imagem (usado para achar a foto de produto novo) |
| `assets/marca/` | Logotipo oficial (`Logo Glamouroso de Cosméticos Rosa e Dourado.png`) e versões do site: `logo.png`, `emblema.png`, `favicon.png`, `og.jpg` |
| `ferramentas/atualizar_catalogo.py` | Script de atualização (chamado pelo `.bat`) |
| `ferramentas/gerar_imagens_marca.py` | Refaz as versões do logo a partir do logotipo oficial |
| `docs/CAPTACAO_DE_LEADS.md` | Como o site capta contatos, origem dos links e como ligar a planilha de leads |
| `docs/ANALISE_SITE_LEADS.md` | Análise e decisões do site (uso interno, fora do GitHub) |
| `MODELO_SITE_RADICAL_V7.html` | Modelo anterior, mantido como referência (aponta para caminhos antigos) |

## Atualizar preços e produtos

1. Coloque o relatório do sistema ("produtos com preço alterados", em CSV) ou uma planilha
   no formato de `produtos/MODELO_ATUALIZACAO.csv` dentro de `produtos/atualizacoes/`.
2. Dê dois cliques em `ATUALIZAR_SITE.bat` → **1** para simular, **2** para aplicar.
3. Confira `produtos/PENDENCIAS.csv`.
4. Envie ao GitHub.

Detalhes e regras: `produtos/LEIA-ME.md`.

O saldo de estoque não é publicado — só a marca "últimas unidades" (SIM/NAO).
Ficam fora do GitHub (ver `.gitignore`): os arquivos de entrada em `produtos/atualizacoes/` e os backups.

## Testar localmente

```
python -m http.server 8000
```
Abra `http://localhost:8000/`.
