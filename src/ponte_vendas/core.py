"""Núcleo do ARA 634 — Ponte de Vendas.

Unifica vendas de loja, site, marketplace e WhatsApp a partir de
arquivos locais (JSONL ou CSV), deduplica, monta o funil por etapa e
por canal, calcula ticket médio, conversão e rankings. Tudo local e
determinístico; rede só em `baixar_registros`, chamada apenas com a
URL que o próprio usuário indicar. Valores em centavos (inteiros).
"""
import csv
import io
import json
import re
import unicodedata
import urllib.request
from collections import Counter, defaultdict

VERSAO = "1.0.0"
CANAIS = ("loja", "site", "marketplace", "whatsapp")
ETAPAS = ("visita", "carrinho", "pedido", "pago", "enviado")
ETAPAS_TODAS = ETAPAS + ("cancelado",)
CONFIRMADAS = ("pago", "enviado")  # etapas que viram receita


class ErroVendas(ValueError):
    pass


def _sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto))
                   if not unicodedata.combining(c)).lower().strip()


def mascarar(texto):
    """Mascara e-mails, telefones longos e segredos em qualquer saída."""
    texto = re.sub(r"\+?\d[\d ().\-]{8,}\d",
                   lambda m: "••••" + re.sub(r"\D", "", m.group())[-4:],
                   str(texto))
    saida = []
    for palavra in texto.split(" "):
        baixa = palavra.lower()
        if any(k in baixa for k in ("token=", "senha=", "password=", "apikey=")):
            saida.append(palavra.split("=", 1)[0] + "=••••")
        elif "@" in palavra and "." in palavra.split("@")[-1]:
            antes, depois = palavra.split("@", 1)
            saida.append((antes[:1] or "•") + "•••@" + depois)
        else:
            digitos = re.sub(r"\D", "", palavra)
            if len(digitos) >= 10 and re.fullmatch(r"[\d().+\-]+", palavra):
                saida.append("••••" + digitos[-4:])
            else:
                saida.append(palavra)
    return " ".join(saida)


def mascarar_url(url):
    return re.sub(r"([?&](?:token|senha|password|apikey|key)=)[^&#]*",
                  r"\1••••", str(url), flags=re.I)


def parse_valor(valor):
    """Aceita 199.9, '199,90' e 'R$ 1.234,56' → centavos (int)."""
    if isinstance(valor, (int, float)):
        return int(round(float(valor) * 100))
    texto = str(valor).strip().replace("R$", "").replace(" ", "")
    if not texto:
        return 0
    if "," in texto:  # formato brasileiro: ponto é milhar, vírgula é decimal
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return int(round(float(texto) * 100))
    except ValueError:
        raise ErroVendas(f"valor inválido: {valor!r}")


def formatar_brl(centavos):
    sinal = "-" if centavos < 0 else ""
    reais, cent = divmod(abs(int(centavos)), 100)
    inteiro = f"{reais:,}".replace(",", ".")
    return f"{sinal}R$ {inteiro},{cent:02d}"


def _normalizar(bruto, origem="arquivo"):
    canal = _sem_acento(bruto.get("canal", ""))
    if canal not in CANAIS:
        raise ErroVendas(f"{origem}: canal desconhecido {canal!r} "
                         f"(use {', '.join(CANAIS)})")
    etapa = _sem_acento(bruto.get("etapa", "pago")) or "pago"
    if etapa not in ETAPAS_TODAS:
        raise ErroVendas(f"{origem}: etapa desconhecida {etapa!r} "
                         f"(use {', '.join(ETAPAS_TODAS)})")
    cliente = str(bruto.get("cliente", "")).strip()
    produto = str(bruto.get("produto", "")).strip()
    data = str(bruto.get("data", bruto.get("quando", ""))).strip()
    if not cliente or not produto:
        raise ErroVendas(f"{origem}: cliente e produto são obrigatórios")
    quantidade = bruto.get("quantidade", 1)
    try:
        quantidade = max(1, int(quantidade))
    except (TypeError, ValueError):
        raise ErroVendas(f"{origem}: quantidade inválida {quantidade!r}")
    return {
        "id": str(bruto.get("id", "")).strip(),
        "canal": canal,
        "cliente": mascarar(cliente),
        "produto": produto,
        "etapa": etapa,
        "data": data,
        "quantidade": quantidade,
        "valor_centavos": parse_valor(bruto.get("valor", 0)),
    }


def parse_jsonl(texto):
    registros = []
    for n, linha in enumerate(str(texto).splitlines(), 1):
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        try:
            bruto = json.loads(linha)
        except json.JSONDecodeError as e:
            raise ErroVendas(f"linha {n}: JSON inválido ({e.msg})")
        if not isinstance(bruto, dict):
            raise ErroVendas(f"linha {n}: esperado um objeto JSON")
        registros.append(_normalizar(bruto, f"linha {n}"))
    return registros


def parse_csv(texto):
    leitor = csv.DictReader(io.StringIO(str(texto)))
    if not leitor.fieldnames or "canal" not in leitor.fieldnames:
        raise ErroVendas("CSV sem cabeçalho com a coluna 'canal'")
    return [_normalizar(linha, f"linha {n}")
            for n, linha in enumerate(leitor, 2) if any(linha.values())]


def parse_registros(texto):
    """Detecta JSONL (começa com '{') ou CSV (cabeçalho) automaticamente."""
    limpo = str(texto).lstrip()
    if not limpo:
        raise ErroVendas("nenhum registro: o conteúdo está vazio")
    return parse_jsonl(texto) if limpo.startswith("{") else parse_csv(texto)


def deduplicar(registros):
    """Mesma venda em dois canais entra uma vez: chave = id, ou
    cliente+produto+valor+data quando não há id. Primeira vence."""
    vistos, unicos, duplicados = set(), [], 0
    for r in registros:
        chave = ("id", r["id"]) if r["id"] else (
            "auto", _sem_acento(r["cliente"]), _sem_acento(r["produto"]),
            r["valor_centavos"], r["data"][:10])
        if chave in vistos:
            duplicados += 1
        else:
            vistos.add(chave)
            unicos.append(r)
    return unicos, duplicados


def _resumo(registros):
    confirmadas = [r for r in registros if r["etapa"] in CONFIRMADAS]
    receita = sum(r["valor_centavos"] * r["quantidade"] for r in confirmadas)
    validos = [r for r in registros if r["etapa"] != "cancelado"]
    return {
        "registros": len(registros),
        "vendas_confirmadas": len(confirmadas),
        "receita_centavos": receita,
        "receita": formatar_brl(receita),
        "ticket_medio_centavos": (receita // len(confirmadas)) if confirmadas else 0,
        "ticket_medio": formatar_brl(receita // len(confirmadas)) if confirmadas else formatar_brl(0),
        "conversao_pct": round(100 * len(confirmadas) / len(validos), 1) if validos else 0.0,
        "cancelados": len(registros) - len(validos),
    }


def analisar_registros(registros):
    unicos, duplicados = deduplicar(registros)
    por_etapa = Counter(r["etapa"] for r in unicos)
    # Funil cumulativo: quem chegou à etapa (ela e as seguintes).
    funil, anterior = [], None
    for i, etapa in enumerate(ETAPAS):
        chegaram = sum(por_etapa[e] for e in ETAPAS[i:])
        funil.append({
            "etapa": etapa,
            "na_etapa": por_etapa[etapa],
            "chegaram": chegaram,
            "conversao_da_anterior_pct": (
                round(100 * chegaram / anterior, 1) if anterior else 100.0),
        })
        anterior = chegaram or anterior
    canais = []
    for canal in CANAIS:
        do_canal = [r for r in unicos if r["canal"] == canal]
        if do_canal:
            canais.append({"canal": canal, **_resumo(do_canal),
                           "por_etapa": {e: sum(1 for r in do_canal
                                                if r["etapa"] == e)
                                         for e in ETAPAS_TODAS}})
    ranking_canais = sorted(canais, key=lambda c: (-c["receita_centavos"],
                                                   c["canal"]))
    produtos = defaultdict(lambda: {"unidades": 0, "receita_centavos": 0})
    for r in unicos:
        if r["etapa"] in CONFIRMADAS:
            p = produtos[r["produto"]]
            p["unidades"] += r["quantidade"]
            p["receita_centavos"] += r["valor_centavos"] * r["quantidade"]
    ranking_produtos = [
        {"produto": nome, **dados, "receita": formatar_brl(dados["receita_centavos"])}
        for nome, dados in sorted(produtos.items(),
                                  key=lambda kv: (-kv[1]["receita_centavos"], kv[0]))]
    return {
        "simulacao_local": True,
        "total_registros": len(unicos),
        "duplicados_removidos": duplicados,
        **_resumo(unicos),
        "funil": funil,
        "por_canal": canais,
        "ranking_canais": [c["canal"] for c in ranking_canais],
        "ranking_produtos": ranking_produtos,
        "registros": sorted(unicos, key=lambda r: (r["data"], r["canal"], r["id"])),
    }


def analisar(texto):
    return analisar_registros(parse_registros(texto))


def exportar_csv(texto):
    resultado = analisar(texto)
    linhas = ["data,canal,cliente,produto,etapa,quantidade,valor"]
    for r in resultado["registros"]:
        limpo = lambda s: str(s).replace(",", ";").replace("\n", " ")
        linhas.append(",".join([r["data"], r["canal"], limpo(r["cliente"]),
                                limpo(r["produto"]), r["etapa"],
                                str(r["quantidade"]),
                                f"{r['valor_centavos'] / 100:.2f}"]))
    return "\n".join(linhas) + "\n"


def baixar_registros(url):
    """Único caminho com rede: a URL http(s) que o usuário indicar."""
    if not str(url).startswith(("http://", "https://")):
        raise ErroVendas("a URL precisa começar com http:// ou https://")
    pedido = urllib.request.Request(url, headers={"User-Agent": "ara634/1.0"})
    with urllib.request.urlopen(pedido, timeout=20) as resposta:  # noqa: S310
        return resposta.read().decode("utf-8", errors="replace")


DEMO_JSONL = """\
{"id":"L1","canal":"loja","cliente":"Marina Souza","produto":"Café especial 500g","etapa":"pago","valor":54.90,"data":"2026-12-15T09:12"}
{"id":"L2","canal":"loja","cliente":"Paulo Mendes","produto":"Caneca de cerâmica","etapa":"enviado","valor":89.00,"quantidade":2,"data":"2026-12-15T09:40"}
{"id":"L3","canal":"loja","cliente":"Rita Alves","produto":"Café especial 500g","etapa":"carrinho","valor":54.90,"data":"2026-12-15T10:05"}
{"id":"S1","canal":"site","cliente":"joao@exemplo.com","produto":"Assinatura mensal","etapa":"pago","valor":"R$ 39,90","data":"2026-12-15T08:31"}
{"id":"S2","canal":"site","cliente":"Beatriz Lima","produto":"Caneca de cerâmica","etapa":"visita","valor":89.00,"data":"2026-12-15T08:47"}
{"id":"S3","canal":"site","cliente":"Caio Prado","produto":"Moedor manual","etapa":"pedido","valor":219.00,"data":"2026-12-15T09:02"}
{"id":"S4","canal":"site","cliente":"Duda Ferreira","produto":"Café especial 500g","etapa":"pago","valor":54.90,"quantidade":3,"data":"2026-12-15T10:20"}
{"id":"M1","canal":"marketplace","cliente":"Eduardo Reis","produto":"Moedor manual","etapa":"enviado","valor":229.00,"data":"2026-12-15T07:58"}
{"id":"M2","canal":"marketplace","cliente":"Fernanda Gil","produto":"Assinatura mensal","etapa":"cancelado","valor":39.90,"data":"2026-12-15T08:15"}
{"id":"M3","canal":"marketplace","cliente":"Gustavo Melo","produto":"Caneca de cerâmica","etapa":"pago","valor":94.90,"data":"2026-12-15T09:33"}
{"id":"W1","canal":"whatsapp","cliente":"+55 11 98765-4321","produto":"Café especial 500g","etapa":"pago","valor":54.90,"quantidade":2,"data":"2026-12-15T10:41"}
{"id":"W2","canal":"whatsapp","cliente":"Helena Prado","produto":"Assinatura mensal","etapa":"carrinho","valor":39.90,"data":"2026-12-15T11:03"}
{"id":"S4","canal":"site","cliente":"Duda Ferreira","produto":"Café especial 500g","etapa":"pago","valor":54.90,"quantidade":3,"data":"2026-12-15T10:20"}
{"id":"L4","canal":"loja","cliente":"Igor Santos","produto":"Moedor manual","etapa":"visita","valor":219.00,"data":"2026-12-15T11:15"}
"""


def demo():
    resultado = analisar(DEMO_JSONL)
    resultado["data_referencia"] = "2026-12-15"
    return resultado


def grafico_svg():
    """Funil de cobre em SVG, determinístico byte a byte (dados da demo)."""
    d = demo()
    cores = ["#c97b4a", "#b4652f", "#9c5226", "#7e3f1c", "#5f2d12"]
    maior = max(f["chegaram"] for f in d["funil"]) or 1
    partes, y = [], 118
    for f, cor in zip(d["funil"], cores):
        largura = 120 + int(440 * f["chegaram"] / maior)
        x = 360 - largura // 2
        partes.append(
            f'<polygon points="{x},{y} {x + largura},{y} '
            f'{x + largura - 34},{y + 44} {x + 34},{y + 44}" fill="{cor}"/>'
            f'<text x="360" y="{y + 28}" font-size="16" fill="#fff4e0" '
            f'text-anchor="middle">{f["etapa"]} · {f["chegaram"]} '
            f'({f["conversao_da_anterior_pct"]}%)</text>')
        y += 50
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="720" height="430" '
        'viewBox="0 0 720 430" font-family="Georgia, serif">\n'
        '<rect width="720" height="430" fill="#f3e7d3"/>\n'
        '<text x="40" y="44" font-size="24" fill="#4a2c14">'
        'ARA 634 — Ponte de Vendas</text>\n'
        f'<text x="40" y="72" font-size="15" fill="#7a5a3a">demo local '
        f'2026-12-15: {d["total_registros"]} registros · '
        f'{d["vendas_confirmadas"]} vendas confirmadas · receita '
        f'{d["receita"]} · ticket médio {d["ticket_medio"]}</text>\n'
        + "\n".join(partes) + "\n"
        '<rect x="330" y="372" width="60" height="30" fill="#5f2d12"/>\n'
        f'<text x="360" y="424" font-size="14" fill="#7a5a3a" '
        f'text-anchor="middle">conversão geral {d["conversao_pct"]}% · '
        f'{d["duplicados_removidos"]} duplicado removido</text>\n</svg>\n')
