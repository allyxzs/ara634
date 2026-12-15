import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import core
from .web import PAGINA


def fazer_handler():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _enviar(self, codigo, corpo, tipo="application/json; charset=utf-8"):
            dados = corpo.encode("utf-8") if isinstance(corpo, str) else corpo
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def do_GET(self):
            if self.path == "/":
                self._enviar(200, PAGINA, "text/html; charset=utf-8")
            elif self.path == "/api/health":
                self._enviar(200, json.dumps(
                    {"ok": True, "agente": "ara634", "porta": 6340},
                    ensure_ascii=False))
            elif self.path == "/api/demo":
                self._enviar(200, json.dumps(core.demo(), ensure_ascii=False))
            else:
                self._enviar(404, json.dumps({"erro": "rota não encontrada"},
                                             ensure_ascii=False))

        def do_POST(self):
            if self.path != "/api/analisar":
                self._enviar(404, json.dumps({"erro": "rota não encontrada"},
                                             ensure_ascii=False))
                return
            try:
                tamanho = int(self.headers.get("Content-Length", 0))
                bruto = self.rfile.read(tamanho) or b"{}"
                try:
                    corpo = json.loads(bruto)
                    texto = corpo.get("texto", "") if isinstance(corpo, dict) else ""
                    if not texto and isinstance(corpo, dict) and corpo.get("registros"):
                        texto = "\n".join(json.dumps(r) for r in corpo["registros"])
                except ValueError:
                    texto = bruto.decode("utf-8", errors="replace")
                if not str(texto).strip():
                    raise core.ErroVendas("cole registros de vendas primeiro")
                resultado = core.analisar(texto)
                self._enviar(200, json.dumps(resultado, ensure_ascii=False))
            except (ValueError, core.ErroVendas) as e:
                self._enviar(400, json.dumps({"erro": str(e)}, ensure_ascii=False))

    return Handler


def servir(porta=6340):
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), fazer_handler())
    print(f"ARA 634 Ponte de Vendas em http://127.0.0.1:{porta} (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
