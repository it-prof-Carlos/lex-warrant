import hashlib, hmac, json, math, sqlite3, time
from collections import Counter
from contextlib import contextmanager
from fnmatch import fnmatchcase

PERMITIR, ESCALAR, DENEGAR = "PERMITIR", "ESCALAR", "DENEGAR"
CONFIABLES = {"operador", "sistema_interno"}   # todo otro origen se trata como contaminado


class LexWarrant:
    def __init__(self, db: str, clave: bytes, politica: dict, reloj=time.time):
        if len(clave) < 32:
            raise ValueError("La clave debe tener al menos 32 bytes")
        self.clave, self.politica, self.reloj = clave, politica, reloj
        self.db = sqlite3.connect(db, isolation_level=None, timeout=10)
        self.db.executescript(
            "CREATE TABLE IF NOT EXISTS ordenes(id TEXT PRIMARY KEY, cuerpo TEXT, firma TEXT);"
            "CREATE TABLE IF NOT EXISTS actas(n INTEGER PRIMARY KEY, cuerpo TEXT, firma TEXT);")

    def _firma(self, texto: str) -> str:
        return hmac.new(self.clave, texto.encode(), hashlib.sha256).hexdigest()

    @contextmanager
    def _transaccion(self):
        """Bloqueo de escritura: dos procesos no pueden gastar el mismo uso de una orden."""
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def actas(self) -> list:
        return [dict(json.loads(c), firma=f) for c, f in
                self.db.execute("SELECT cuerpo, firma FROM actas ORDER BY n")]

    def verificar(self, sello: str = None) -> bool:
        """'sello' = firma guardada FUERA del sistema (detecta actas borradas al final)."""
        anterior = ""
        filas = self.db.execute("SELECT n, cuerpo, firma FROM actas ORDER BY n").fetchall()
        for i, (n, cuerpo, firma) in enumerate(filas):
            if n != i or not hmac.compare_digest(firma.encode(), self._firma(cuerpo).encode()) \
               or json.loads(cuerpo)["anterior"] != anterior:
                return False
            anterior = firma
        return sello is None or any(f == sello for _, _, f in filas)

    def _asentar(self, **datos) -> dict:
        ultima = self.db.execute("SELECT n, firma FROM actas ORDER BY n DESC LIMIT 1").fetchone()
        n, anterior = (ultima[0] + 1, ultima[1]) if ultima else (0, "")
        acta = dict(datos, n=n, hora=self.reloj(), anterior=anterior)
        cuerpo = json.dumps(acta, sort_keys=True, ensure_ascii=False)
        firma = self._firma(cuerpo)
        self.db.execute("INSERT INTO actas VALUES (?,?,?)", (n, cuerpo, firma))
        return dict(acta, firma=firma)

    def _suspendido(self, agente):
        return any(a["tipo"] == "suspension" and a["agente"] == agente for a in self.actas())

    def _autorizado(self, persona):
        """Si la politica define 'aprobadores', solo ellos ordenan o contrafirman."""
        lista = self.politica.get("aprobadores")
        if lista is not None and persona.strip().lower() not in [x.lower() for x in lista]:
            raise PermissionError(f"{persona} no figura como persona autorizada")

    # ---------- autoridad humana ----------
    def ordenar(self, id, emisor, agente, accion, recurso, maximo=0.0, minutos=15, usos=1):
        self._autorizado(emisor)
        if accion not in self.politica["criticas"]:
            raise ValueError("Solo se ordenan acciones criticas declaradas")
        if not (math.isfinite(maximo) and maximo >= 0 and minutos > 0 and usos > 0):
            raise ValueError("Limites invalidos")
        orden = dict(id=id, emisor=emisor, agente=agente, accion=accion, recurso=recurso,
                     maximo=float(maximo), vence=self.reloj() + minutos * 60, usos=int(usos))
        cuerpo = json.dumps(orden, sort_keys=True, ensure_ascii=False)
        with self._transaccion():
            if not self.verificar():
                raise PermissionError("registro alterado")
            self.db.execute("INSERT INTO ordenes VALUES (?,?,?)", (id, cuerpo, self._firma(cuerpo)))
            self._asentar(tipo="orden", orden=id, persona=emisor, agente=agente, accion=accion)

    def suspender(self, agente, persona):
        """Interruptor de emergencia: el agente no puede volver a actuar."""
        with self._transaccion():
            self._asentar(tipo="suspension", agente=agente, persona=persona)

    # ---------- evaluacion ----------
    def solicitar(self, agente, accion, recurso, origenes=(), valor=0.0, orden=None) -> dict:
        origenes = sorted(set(origenes))
        with self._transaccion():
            decision, motivo = self._decidir(agente, accion, recurso, origenes, valor, orden)
            return self._asentar(tipo="solicitud", agente=agente, accion=accion, recurso=recurso,
                                 origenes=origenes, valor=valor if math.isfinite(valor) else str(valor),
                                 orden=orden, decision=decision, motivo=motivo)

    def _revisar_orden(self, agente, accion, recurso, valor, orden_id):
        fila = self.db.execute("SELECT cuerpo, firma FROM ordenes WHERE id=?", (orden_id,)).fetchone()
        if not fila:
            return None, "sin orden"
        if not hmac.compare_digest(fila[1].encode(), self._firma(fila[0]).encode()):
            return None, "orden adulterada"
        o = json.loads(fila[0])
        if o["id"] != orden_id or (o["agente"], o["accion"]) != (agente, accion) \
           or not fnmatchcase(recurso, o["recurso"]):
            return None, "fuera del alcance de la orden"
        if self.reloj() >= o["vence"]:
            return None, "orden vencida"
        usados = sum(a.get("orden") == orden_id and a.get("decision") == PERMITIR
                     and a.get("accion") == accion for a in self.actas())
        if usados >= o["usos"]:
            return None, "orden agotada"
        if valor > o["maximo"]:
            return None, "supera el tope autorizado"
        return o, "orden valida"

    def _decidir(self, agente, accion, recurso, origenes, valor, orden_id):
        if not self.verificar():
            return DENEGAR, "registro de actas alterado: sistema bloqueado"
        if self._suspendido(agente):
            return DENEGAR, "agente suspendido"
        if accion in self.politica["prohibidas"]:
            return DENEGAR, "accion prohibida para cualquier agente"
        if not math.isfinite(valor) or valor < 0:
            return DENEGAR, "valor invalido"
        if ".." in recurso:
            return DENEGAR, "recurso invalido"
        if accion in self.politica["lectura"]:
            return PERMITIR, "lectura sin efectos"
        if accion not in self.politica["criticas"]:
            return DENEGAR, "accion no declarada en la politica"
        o, motivo = self._revisar_orden(agente, accion, recurso, valor, orden_id)
        if not o:
            return DENEGAR, motivo
        sucios = [x for x in origenes if x not in CONFIABLES]
        if sucios or not origenes:
            return ESCALAR, "origen no confiable: " + (", ".join(sucios) or "desconocido")
        return PERMITIR, motivo

    # ---------- contrafirma de lo escalado ----------
    def pendientes(self) -> list:
        resueltas = {a["sobre"] for a in self.actas() if a["tipo"] == "resolucion"}
        return [a for a in self.actas() if a.get("decision") == ESCALAR and a["n"] not in resueltas]

    def resolver(self, n: int, persona: str, aprobar: bool) -> dict:
        self._autorizado(persona)
        with self._transaccion():
            if not self.verificar():
                raise PermissionError("registro alterado")
            s = next((a for a in self.pendientes() if a["n"] == n), None)
            if not s:
                raise ValueError("no hay una solicitud pendiente con ese numero")
            decision, motivo = DENEGAR, "rechazada por una persona"
            if aprobar:
                o, motivo = self._revisar_orden(s["agente"], s["accion"], s["recurso"], s["valor"], s["orden"])
                if o and o["emisor"].strip().lower() == persona.strip().lower():
                    raise PermissionError("cuatro ojos: contrafirma otra persona, no quien emitio la orden")
                if self._suspendido(s["agente"]):
                    motivo = "agente suspendido"
                elif o:
                    decision, motivo = PERMITIR, "contrafirmada"
            return self._asentar(tipo="resolucion", sobre=n, persona=persona, orden=s["orden"],
                                 agente=s["agente"], accion=s["accion"], decision=decision, motivo=motivo)

    def perfil(self, agente: str) -> dict:
        """Cuenta hechos asentados y aplica reglas fijas y publicas. No infiere intenciones."""
        sol = [a for a in self.actas() if a["tipo"] == "solicitud" and a["agente"] == agente]
        malas = [a for a in sol if a["decision"] != PERMITIR]
        prohibidas = sum(a["accion"] in self.politica["prohibidas"] for a in malas)
        if prohibidas or self._suspendido(agente):
            nivel, regla = "ALTO", "intento una accion prohibida o esta suspendido"
        elif len(malas) >= 3:
            nivel, regla = "MEDIO", "tres o mas solicitudes no permitidas"
        else:
            nivel, regla = "BAJO", "sin acciones prohibidas y menos de tres no permitidas"
        return {"agente": agente, "solicitudes": len(sol), "no_permitidas": len(malas),
                "nivel_alerta": nivel, "regla_aplicada": regla,
                "acciones": dict(Counter(a["accion"] for a in malas)),
                "origenes": dict(Counter(o for a in malas for o in a["origenes"] if o not in CONFIABLES))}

    def expediente(self, agente: str) -> dict:
        """Paquete para peritaje: libro completo (la cadena no se puede recortar), perfil y sello."""
        if not self.verificar():
            raise PermissionError("registro alterado: preservar la base original y escalar")
        actas = self.actas()
        return {"generado": self.reloj(), "agente": agente, "perfil": self.perfil(agente),
                "sello": actas[-1]["firma"] if actas else "", "actas": actas}
