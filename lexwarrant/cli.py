import argparse, hashlib, html, json
from .config import abrir


def informe(c, ruta):
    campos = ("n", "tipo", "agente", "accion", "decision", "motivo", "persona")
    filas = "".join("<tr>" + "".join(f"<td>{html.escape(str(a.get(k, '')))}</td>" for k in campos) + "</tr>"
                    for a in c.actas())
    estado = "íntegra" if c.verificar() else "ALTERADA"
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("<!doctype html><meta charset='utf-8'><title>LexWarrant</title>"
                "<style>body{background:#0b1f3a;color:#fff;font-family:sans-serif}"
                "td,th{border:1px solid #456;padding:6px}table{border-collapse:collapse}</style>"
                f"<h1>Libro de actas</h1><p>Cadena {estado}</p><table><tr><th>N</th><th>Tipo</th>"
                f"<th>Agente</th><th>Acción</th><th>Decisión</th><th>Motivo</th><th>Persona</th></tr>{filas}</table>")


def main():
    p = argparse.ArgumentParser(prog="lexwarrant")
    s = p.add_subparsers(dest="cmd", required=True)
    o = s.add_parser("ordenar")
    for campo in ("id", "emisor", "agente", "accion", "recurso"):
        o.add_argument(campo)
    o.add_argument("--maximo", type=float, default=0)
    o.add_argument("--minutos", type=int, default=15)
    o.add_argument("--usos", type=int, default=1)
    r = s.add_parser("solicitar")
    for campo in ("agente", "accion", "recurso"):
        r.add_argument(campo)
    r.add_argument("--valor", type=float, default=0)
    r.add_argument("--orden")
    r.add_argument("--origen", action="append", default=[], dest="origenes")
    s.add_parser("pendientes")
    for nombre in ("aprobar", "rechazar"):
        r = s.add_parser(nombre)
        r.add_argument("n", type=int)
        r.add_argument("persona")
    q = s.add_parser("suspender")
    q.add_argument("agente")
    q.add_argument("persona")
    s.add_parser("verificar")
    s.add_parser("perfil").add_argument("agente")
    s.add_parser("informe").add_argument("ruta")
    e = s.add_parser("expediente")
    e.add_argument("agente")
    e.add_argument("ruta")
    a = vars(p.parse_args())
    cmd, c = a.pop("cmd"), abrir()
    ver = lambda x: print(json.dumps(x, indent=2, ensure_ascii=False))
    if cmd == "ordenar":
        c.ordenar(**a)
        print("Orden firmada:", a["id"])
    elif cmd == "solicitar":
        ver(c.solicitar(**a))
    elif cmd == "pendientes":
        ver(c.pendientes())
    elif cmd in ("aprobar", "rechazar"):
        ver(c.resolver(a["n"], a["persona"], cmd == "aprobar"))
    elif cmd == "suspender":
        c.suspender(**a)
        print("Agente suspendido")
    elif cmd == "verificar":
        actas = c.actas()
        print("Integra:", c.verificar(), "| sello:", actas[-1]["firma"] if actas else "-")
    elif cmd == "perfil":
        ver(c.perfil(a["agente"]))
    elif cmd == "expediente":
        datos = json.dumps(c.expediente(a["agente"]), indent=2, ensure_ascii=False).encode()
        with open(a["ruta"], "wb") as f:
            f.write(datos)
        print("Expediente:", a["ruta"], "| SHA-256:", hashlib.sha256(datos).hexdigest())
    else:
        informe(c, a["ruta"])
        print("Informe:", a["ruta"])


if __name__ == "__main__":
    try:
        main()
    except (PermissionError, ValueError) as error:
        raise SystemExit(f"No permitido: {error}")
