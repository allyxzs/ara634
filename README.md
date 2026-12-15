# ARA 634 — Ponte de Vendas

![Demonstração do ARA 634](assets/demo.gif)

<img src="assets/logo.svg" width="96" alt="Logo: funil de cobre com moedas caindo">

**Vendas de todos os canais caindo num funil só — loja, site, marketplace
e WhatsApp unificados sem sair da sua máquina.**

O ARA 634 lê os registros de venda que você já tem em arquivos locais
(JSONL ou CSV), despeja tudo no mesmo funil de cobre e devolve a foto
completa: duplicados removidos, funil por etapa com a conversão de cada
anel, ticket médio, conversão por canal e os rankings de canais e
produtos. É uma ferramenta local e determinística em Python (só
biblioteca padrão): nada é enviado para nuvem nenhuma.

## O que ele faz

- **Quatro bocas, um funil** — registros de `loja`, `site`,
  `marketplace` e `whatsapp` normalizados para o mesmo formato
  (valor em centavos; aceita `54.90`, `"54,90"` e `"R$ 1.234,56"`).
- **Deduplicação** — a mesma venda exportada por dois canais (mesmo
  `id`, ou mesmo cliente+produto+valor+dia) entra uma vez só.
- **Funil cumulativo por etapa** — `visita → carrinho → pedido → pago →
  enviado`, com quantos chegaram a cada anel, quantos ficaram parados
  nele e a conversão em relação à etapa anterior. `cancelado` fica fora
  do funil e da conversão.
- **Ticket médio e conversão** — receita das vendas confirmadas
  (`pago`/`enviado`), ticket médio e conversão geral e por canal.
- **Rankings** — canais por receita e produtos por receita/unidades.
- **Exportação CSV** — a base unificada e deduplicada, pronta para a
  planilha.
- **Importação por URL (opcional)** — só baixa a URL que *você* indicar
  no comando `importar-url`; token/senha da URL aparecem mascarados
  (`••••`) em qualquer saída, assim como e-mails e telefones de
  clientes. Demo, testes e CI são 100% offline, com simulação local
  rotulada como tal.

## Demonstração (valores conferidos)

A demo embutida unifica 14 registros fictícios de 2026-12-15
(`exemplo/vendas.jsonl`; a parte da loja também está em
`exemplo/loja.csv`):

```console
$ ./bin/ara634 demo
```

Resultado: **13 registros** após remover **1 duplicado** (a venda `S4`
veio duas vezes), **7 vendas confirmadas**, receita de **R$ 871,20**,
ticket médio de **R$ 124,45** e conversão geral de **58,3%** (1
cancelado fora da conta). O funil estreita assim: visita 12 →
carrinho 10 (83,3%) → pedido 8 (80,0%) → pago 7 (87,5%) → enviado 2
(28,6%). No ranking de canais, **marketplace** lidera com R$ 323,90
(conversão de 100%), seguido de loja (R$ 232,90), site (R$ 204,60) e
WhatsApp (R$ 109,80). O produto campeão é o **Café especial 500g**:
6 unidades e R$ 329,40.

![Interface: funil de cobre com bocas por canal despejando moedas](assets/print.png)

![Gráfico da demo](assets/grafico.svg)

## Como rodar

Pré-requisito: Python 3.10+. Sem dependências externas.

```bash
./bin/ara634 demo                                   # simulação local offline
./bin/ara634 analisar exemplo/vendas.jsonl          # funil, ticket, conversão
./bin/ara634 analisar exemplo/vendas.jsonl exemplo/loja.csv   # deduplica entre arquivos
./bin/ara634 ranking exemplo/vendas.jsonl           # só os rankings
./bin/ara634 exportar exemplo/vendas.jsonl > unificado.csv
./bin/ara634 importar-url "https://exemplo.com/vendas.jsonl?token=SEU_TOKEN"
./bin/ara634 grafico                                # regenera assets/grafico.svg
./bin/ara634 serve                                  # http://127.0.0.1:6340
./bin/ara634 --version
```

Cada registro é um objeto JSON por linha (ou uma linha de CSV com
cabeçalho): `canal`, `cliente`, `produto`, `etapa`, `valor`, `data` e,
opcionalmente, `id` e `quantidade`.

## Interface web

`./bin/ara634 serve` sobe a funilaria em **http://127.0.0.1:6340**
(somente localhost): quatro bocas por canal despejando moedas num funil
de cobre vertical, anéis por etapa estreitando até a gaveta de caixa,
livro-caixa com os rankings e um formulário para colar JSONL/CSV e
analisar na hora, sem sair da máquina.

API JSON local:

| Rota | O que devolve |
|---|---|
| `GET /api/health` | `{"ok": true, "agente": "ara634", "porta": 6340}` |
| `GET /api/demo` | a análise completa da demo (simulação local) |
| `POST /api/analisar` | corpo `{"texto": "..."}` (JSONL/CSV) → funil, ticket, rankings |

## Testes

```bash
make test    # unittest: núcleo, funil, deduplicação, CLI e servidor
make check   # testes + grafico byte a byte
```

## Privacidade

Local e privado por construção: os arquivos de vendas são lidos do seu
disco, a interface escuta só em `127.0.0.1`, e-mails/telefones de
clientes saem mascarados e o único comando com rede é o
`importar-url`, restrito à URL que você mesmo passar (com segredos
mascarados na saída). Sem contas, sem telemetria, sem nuvem. Os números
são um retrato dos registros que você fornecer — não substituem a
contabilidade nem recomendam investimento.

## Licença

MIT — Copyright (c) 2026 allyxzs. Veja [LICENSE](LICENSE).
