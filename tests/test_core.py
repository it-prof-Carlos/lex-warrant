import os, unittest
from lexwarrant import LexWarrant, PERMITIR, ESCALAR, DENEGAR
from lexwarrant.mcp_server import atender

POL = {"lectura": ["leer"], "criticas": ["pagar"], "prohibidas": ["borrar"]}


class Pruebas(unittest.TestCase):
    def setUp(self):
        self.t = 1000.0
        self.c = LexWarrant(":memory:", b"k" * 32, POL, reloj=lambda: self.t)
        self.c.ordenar("1", "ana", "bot", "pagar", "cta/*", maximo=100)

    def pedir(self, valor=10, origenes=("operador",), agente="bot"):
        return self.c.solicitar(agente, "pagar", "cta/1", origenes, valor, "1")

    def test_un_solo_uso(self):
        self.assertEqual([self.pedir()["decision"] for _ in range(2)], [PERMITIR, DENEGAR])

    def test_limites_y_vencimiento(self):
        for v in (101, -1, float("nan")):
            self.assertEqual(self.pedir(v)["decision"], DENEGAR)
        self.assertEqual(self.pedir(agente="otro")["decision"], DENEGAR)
        self.t += 3600
        self.assertEqual(self.pedir()["decision"], DENEGAR)

    def test_escala_y_cuatro_ojos(self):
        a = self.pedir(origenes=())
        self.assertEqual(a["decision"], ESCALAR)
        with self.assertRaises(PermissionError):
            self.c.resolver(a["n"], "Ana", True)
        self.assertEqual(self.c.resolver(a["n"], "luis", True)["decision"], PERMITIR)
        with self.assertRaises(ValueError):
            self.c.resolver(a["n"], "luis", True)

    def test_solo_personas_autorizadas(self):
        self.c.politica = dict(POL, aprobadores=["ana", "luis"])
        a = self.pedir(origenes=("correo",))
        with self.assertRaises(PermissionError):
            self.c.resolver(a["n"], "intruso", True)

    def test_nivel_alerta_y_expediente(self):
        self.c.solicitar("bot", "borrar", "x", ("correo",))
        e = self.c.expediente("bot")
        self.assertEqual(e["perfil"]["nivel_alerta"], "ALTO")
        self.assertEqual(e["sello"], e["actas"][-1]["firma"])

    def test_suspension(self):
        self.c.suspender("bot", "ana")
        self.assertEqual(self.pedir()["decision"], DENEGAR)

    def test_adulteracion_bloquea(self):
        self.c.db.execute("UPDATE actas SET cuerpo = replace(cuerpo, 'ana', 'eva') WHERE n=0")
        self.assertFalse(self.c.verificar())
        self.assertEqual(self.pedir()["decision"], DENEGAR)

    def test_mcp_no_acepta_origen_del_modelo(self):
        os.environ.pop("LEXWARRANT_ORIGENES", None)
        os.environ["LEXWARRANT_AGENTE"] = "bot"
        r = atender({"method": "tools/call", "params": {"name": "pagar", "arguments": {
            "recurso": "cta/1", "valor": 5, "orden": "1", "origenes": ["operador"]}}}, self.c)
        self.assertTrue(r["isError"])
        self.assertIn("ESCALAR", r["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
