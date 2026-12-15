import json
import os
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ponte_vendas import core  # noqa: E402
from ponte_vendas.cli import main  # noqa: E402
from ponte_vendas.server import fazer_handler  # noqa: E402


class TestDemo(unittest.TestCase):
    def test_valores_conferidos(self):
        d = core.demo()
        self.assertEqual(d["total_registros"], 13)
        self.assertEqual(d["duplicados_removidos"], 1)
        self.assertEqual(d["vendas_confirmadas"], 7)
        self.assertEqual(d["receita"], "R$ 871,20")
        self.assertEqual(d["ticket_medio"], "R$ 124,45")
        self.assertEqual(d["conversao_pct"], 58.3)
        self.assertEqual(d["cancelados"], 1)
        self.assertTrue(d["simulacao_local"])

    def test_funil_cumulativo_e_conversoes(self):
        funil = {f["etapa"]: f for f in core.demo()["funil"]}
        self.assertEqual([funil[e]["chegaram"] for e in core.ETAPAS],
                         [12, 10, 8, 7, 2])
        self.assertEqual(funil["carrinho"]["conversao_da_anterior_pct"], 83.3)
        self.assertEqual(funil["pago"]["conversao_da_anterior_pct"], 87.5)
        self.assertEqual(funil["pago"]["na_etapa"], 5)

    def test_rankings(self):
        d = core.demo()
        self.assertEqual(d["ranking_canais"],
                         ["marketplace", "loja", "site", "whatsapp"])
        self.assertEqual(d["ranking_produtos"][0]["produto"],
                         "Café especial 500g")
        self.assertEqual(d["ranking_produtos"][0]["unidades"], 6)
        self.assertEqual(d["ranking_produtos"][0]["receita"], "R$ 329,40")

    def test_por_canal(self):
        canais = {c["canal"]: c for c in core.demo()["por_canal"]}
        self.assertEqual(canais["marketplace"]["receita"], "R$ 323,90")
        self.assertEqual(canais["marketplace"]["conversao_pct"], 100.0)
        self.assertEqual(canais["whatsapp"]["registros"], 2)
        self.assertEqual(canais["loja"]["por_etapa"]["enviado"], 1)

    def test_segredos_mascarados(self):
        bruto = json.dumps(core.demo(), ensure_ascii=False)
        self.assertNotIn("joao@exemplo.com", bruto)
        self.assertIn("j•••@exemplo.com", bruto)
        self.assertNotIn("98765-4321", bruto)
        self.assertIn("••••4321", bruto)
        self.assertEqual(core.mascarar_url("https://x.com/v?token=abc123"),
                         "https://x.com/v?token=••••")


class TestParse(unittest.TestCase):
    def test_valor_formatos(self):
        self.assertEqual(core.parse_valor(54.9), 5490)
        self.assertEqual(core.parse_valor("54,90"), 5490)
        self.assertEqual(core.parse_valor("R$ 1.234,56"), 123456)
        self.assertEqual(core.formatar_brl(123456), "R$ 1.234,56")
        with self.assertRaises(core.ErroVendas):
            core.parse_valor("grátis")

    def test_csv_e_jsonl_equivalentes(self):
        csv_texto = ("id,canal,cliente,produto,etapa,valor,data\n"
                     "L1,loja,Ana,Café,pago,\"54,90\",2026-12-15\n")
        jsonl = ('{"id":"L1","canal":"loja","cliente":"Ana","produto":"Café",'
                 '"etapa":"pago","valor":54.90,"data":"2026-12-15"}')
        self.assertEqual(core.analisar(csv_texto)["receita"],
                         core.analisar(jsonl)["receita"])

    def test_erros_descritivos(self):
        with self.assertRaises(core.ErroVendas):
            core.analisar('{"canal":"feira","cliente":"A","produto":"X"}')
        with self.assertRaises(core.ErroVendas):
            core.analisar('{"canal":"loja","cliente":"A","produto":"X",'
                          '"etapa":"voando"}')
        with self.assertRaises(core.ErroVendas):
            core.analisar("")
        with self.assertRaises(core.ErroVendas):
            core.analisar("{json quebrado")

    def test_dedup_sem_id(self):
        texto = "\n".join([
            '{"canal":"site","cliente":"Ana","produto":"Café","etapa":"pago",'
            '"valor":10,"data":"2026-12-15T09:00"}',
            '{"canal":"whatsapp","cliente":"Ana","produto":"Café",'
            '"etapa":"pago","valor":10,"data":"2026-12-15T09:05"}'])
        d = core.analisar(texto)
        self.assertEqual(d["total_registros"], 1)
        self.assertEqual(d["duplicados_removidos"], 1)

    def test_exportar_csv(self):
        csv_saida = core.exportar_csv(core.DEMO_JSONL)
        linhas = csv_saida.strip().split("\n")
        self.assertEqual(linhas[0],
                         "data,canal,cliente,produto,etapa,quantidade,valor")
        self.assertEqual(len(linhas), 14)  # cabeçalho + 13 registros


class TestGraficoECli(unittest.TestCase):
    def test_grafico_deterministico(self):
        g = core.grafico_svg()
        self.assertEqual(g, core.grafico_svg())
        self.assertIn("13 registros", g)
        self.assertIn("R$ 871,20", g)
        self.assertIn("visita · 12", g)

    def test_cli_demo_e_versao(self):
        self.assertEqual(main(["--version"]), 0)
        self.assertEqual(main(["demo"]), 0)
        self.assertEqual(main(["comando-que-nao-existe"]), 2)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = ThreadingHTTPServer(("127.0.0.1", 0), fazer_handler())
        cls.porta = cls.servidor.server_address[1]
        cls.fio = threading.Thread(target=cls.servidor.serve_forever,
                                   daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def _get(self, caminho):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.porta}{caminho}", timeout=5) as r:
            return r.status, r.read().decode("utf-8")

    def test_health_demo_e_pagina(self):
        status, corpo = self._get("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(corpo),
                         {"ok": True, "agente": "ara634", "porta": 6340})
        _, corpo = self._get("/api/demo")
        self.assertEqual(json.loads(corpo)["receita"], "R$ 871,20")
        _, pagina = self._get("/")
        self.assertIn("Ponte de Vendas", pagina)
        self.assertIn("funil", pagina.lower())

    def test_post_analisar_e_erro(self):
        pedido = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/analisar",
            data=json.dumps({"texto": core.DEMO_JSONL}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(pedido, timeout=5) as r:
            self.assertEqual(json.loads(r.read())["total_registros"], 13)
        pedido = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/analisar",
            data=b'{"texto":""}',
            headers={"Content-Type": "application/json"}, method="POST")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(pedido, timeout=5)
        self.assertEqual(ctx.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
