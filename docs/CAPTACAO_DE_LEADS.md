# Captação de contatos (leads) — como funciona e como ligar a planilha

## 1. Onde o site capta contatos

| Formulário | Onde fica | Tipo registrado |
|---|---|---|
| Clube Radical Chik | Seção "Clube" e botões "Entrar para o clube" | `clube` ou `clube-profissional` |
| Não achou o que procura? | Abaixo do clube; também no catálogo sem resultado | `encomenda` |
| Pedido da sacola | Catálogo → sacola → Continuar | `pedido` ou `pedido+clube` |

Todos abrem o WhatsApp da loja com a mensagem pronta. O contato só chega quando a pessoa toca em **Enviar**.

## 2. Configuração (topo do script em `index.html`)

```js
var CONFIG = {
  whatsapp: '5567981101515',
  instagram: 'radical_cosmeticos',
  horario: 'Segunda a sexta, das 8h às 18h; sábado, das 8h às 13h (horário de Brasília)',
  mostrarAniversario: true,
  aniversarioTitulo: 'Mimo no mês do aniversário',
  aniversarioTexto: 'Comprou no mês do seu aniversário, ganha um mimo da loja.',
  leadEndpoint: ''
};
```

## 3. Origem do visitante

Acrescente `?origem=` ao link divulgado. O valor aparece no fim da mensagem ("Origem: instagram") e na planilha:

- Bio do Instagram: `https://SEU-SITE/?origem=instagram`
- QR Code no balcão: `https://SEU-SITE/?origem=balcao`
- Panfleto: `https://SEU-SITE/?origem=panfleto`

Links com `?utm_source=` também funcionam.

## 4. Medição (opcional)

O site envia eventos para `window.dataLayer` (Google Tag Manager) e, se o Meta Pixel estiver instalado, dispara `Lead` a cada cadastro:
`lead`, `clique_whatsapp`, `abrir_clube`, `ver_catalogo`, `busca`, `ver_produto`, `add_sacola`.
Para usar, cole o código do Google Tag Manager ou do Pixel no `<head>` do `index.html`.

## 5. Por que ligar uma planilha

Pelo WhatsApp, o cadastro se perde se a pessoa desistir antes de enviar. Com a planilha ligada, cada cadastro é gravado **no momento em que a pessoa toca no botão do site**, mesmo que ela não envie a mensagem.

## 6. Como ligar a planilha Google (gratuito, uns 10 minutos)

1. Crie uma planilha no Google Drive da loja, com o nome "Leads site Radical Chik".
2. Menu **Extensões → Apps Script**. Apague o que estiver lá e cole:

```js
const ABA = 'Leads';
function doPost(e) {
  const d = JSON.parse(e.postData.contents);
  const pl = SpreadsheetApp.getActiveSpreadsheet();
  const sh = pl.getSheetByName(ABA) || pl.insertSheet(ABA);
  if (sh.getLastRow() === 0) {
    sh.appendRow(['Recebido em','Tipo','Nome','WhatsApp','Aniversário','Interesses','Perfil','Produto','Total pedido','Origem','Página']);
  }
  sh.appendRow([new Date(), d.tipo, d.nome, d.whatsapp, d.aniversario || '', d.interesses || '',
                d.perfil || '', d.produto || '', d.total || '', d.origem, d.pagina]);
  return ContentService.createTextOutput('ok');
}
```

3. **Implantar → Nova implantação → Tipo: App da Web**. Em "Executar como", escolha **Eu**. Em "Quem pode acessar", escolha **Qualquer pessoa**. Clique em Implantar e autorize.
4. Copie a URL que termina em `/exec`.
5. No `index.html`, cole a URL em `leadEndpoint: '...'` e publique.
6. Teste: faça um cadastro no site e confira a nova linha na planilha.

**Cuidados**
- A planilha guarda dados pessoais. Compartilhe só com quem atende e registre quem é o responsável (LGPD).
- A URL `/exec` aceita envios de qualquer origem; se aparecer spam, troque a implantação e a URL.
- Quem pedir para sair do clube deve ser apagado da planilha e da lista de transmissão.
