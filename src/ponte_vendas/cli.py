import argparse
import json
import sys
from pathlib import Path

from . import core
from .server import servir

AJUDA = """ARA 634 Ponte de Vendas — vendas de todos os canais num funil só.

Uso: ara634 <comando> [opções]

Comandos:
  demo                          demonstração offline (simulação local rotulada)
  analisar ARQ [ARQ ...]        unifica JSONL/CSV locais: funil, ticket, conversão
  ranking ARQ [ARQ ...]         só os rankings de canais e produtos
  exportar ARQ [ARQ ...]        registros unificados em CSV (stdout)
  importar-url URL              baixa registros da URL QUE VOCÊ indicar
                                (único comando com rede; token mascarado)
  grafico [ARQUIVO]             gera assets/grafico.svg (ou o caminho dado)
  serve [--porta N]             interface web em 127.0.0.1:6340
  --version / --help

Cada registro: canal (loja/site/marketplace/whatsapp), cliente, produto,
etapa (visita/carrinho/pedido/pago/enviado/cancelado), valor, data, id.
Nada sai da máquina fora do importar-url com a sua URL.
"""


def _ler_registros(caminhos):
    registros = []
    for caminho in caminhos:
        texto = Path(caminho).read_text(encoding="utf-8", errors="replace")
        registros.extend(core.parse_registros(texto))
    return registros


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(AJUDA)
        return 0
    if argv[0] in ("--version", "version"):
        print(f"ara634 {core.VERSAO}")
        return 0
    comando, resto = argv[0], argv[1:]
    p = argparse.ArgumentParser(prog=f"ara634 {comando}")
    try:
        if comando == "demo":
            print(json.dumps(core.demo(), ensure_ascii=False, indent=2))
        elif comando in ("analisar", "ranking", "exportar"):
            p.add_argument("arquivos", nargs="+")
            a = p.parse_args(resto)
            registros = _ler_registros(a.arquivos)
            if comando == "exportar":
                resultado = core.analisar_registros(registros)
                linhas = ["data,canal,cliente,produto,etapa,quantidade,valor"]
                for r in resultado["registros"]:
                    linhas.append(",".join(
                        [r["data"], r["canal"],
                         r["cliente"].replace(",", ";"),
                         r["produto"].replace(",", ";"), r["etapa"],
                         str(r["quantidade"]),
                         f"{r['valor_centavos'] / 100:.2f}"]))
                sys.stdout.write("\n".join(linhas) + "\n")
            else:
                resultado = core.analisar_registros(registros)
                if comando == "ranking":
                    resultado = {"ranking_canais": resultado["ranking_canais"],
                                 "por_canal": resultado["por_canal"],
                                 "ranking_produtos": resultado["ranking_produtos"]}
                print(json.dumps(resultado, ensure_ascii=False, indent=2))
        elif comando == "importar-url":
            p.add_argument("url")
            a = p.parse_args(resto)
            print(f"Baixando de {core.mascarar_url(a.url)} …", file=sys.stderr)
            resultado = core.analisar(core.baixar_registros(a.url))
            print(json.dumps(resultado, ensure_ascii=False, indent=2))
        elif comando == "grafico":
            p.add_argument("arquivo", nargs="?", default="assets/grafico.svg")
            a = p.parse_args(resto)
            destino = Path(a.arquivo)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(core.grafico_svg(), encoding="utf-8")
            print(f"gráfico em {destino}")
        elif comando == "serve":
            p.add_argument("--porta", type=int, default=6340)
            a = p.parse_args(resto)
            servir(a.porta)
        else:
            print(f"comando desconhecido: {comando}\n\n{AJUDA}", file=sys.stderr)
            return 2
    except (core.ErroVendas, OSError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0
