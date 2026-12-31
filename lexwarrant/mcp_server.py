"""Servidor MCP (stdio, subconjunto minimo) con conectores SIMULADOS.

Cada herramienta pasa por LexWarrant antes de "ejecutarse". La identidad del agente y el origen
de la instruccion los fija el ORQUESTADOR por variables de entorno: el modelo no puede declararlos.
"""
import json, os, sys
from .config import abrir
from .core import PERMITIR

ESQUEMA = {"type": "object", "required": ["recurso"], "properties": {
    "recurso": {"type": "string"}, "valor": {"type": "number"}, "orden": {"type": "string"}}}


def herramientas(politica):
    nombres = politica["lectura"] + politica["criticas"] + politica["prohibidas"]
    return [{"name": n, "description": f"{n} (simulada, bajo LexWarrant)", "inputSchema": ESQUEMA}
            for n in nombres]


def atender(msg, c):
    metodo, params = msg.get("method"), msg.get("params") or {}
    if metodo == "initialize":
        return {"protocolVersion": params.get("protocolVersion", "2025-06-18"),
                "capabilities": {"tools": {}}, "serverInfo": {"name": "lexwarrant", "version": "0.3.0"}}
    if metodo == "ping":
        return {}
    if metodo == "tools/list":
        return {"tools": herramientas(c.politica)}
    if metodo == "tools/call":
        args = params.get("arguments") or {}
        origenes = [o for o in os.environ.get("LEXWARRANT_ORIGENES", "").split(",") if o]
        acta = c.solicitar(os.environ.get("LEXWARRANT_AGENTE", "agente-sin-identidad"),
                           str(params.get("name")), str(args.get("recurso", "")), origenes,
                           float(args.get("valor", 0)), args.get("orden"))
        texto = f"{acta['decision']} (acta {acta['n']}): {acta['motivo']}"
        if acta["decision"] == PERMITIR:
            texto += " | accion SIMULADA ejecutada"
        return {"content": [{"type": "text", "text": texto}], "isError": acta["decision"] != PERMITIR}
    raise LookupError("metodo no soportado")


def main():
    c = abrir()
    for linea in sys.stdin:
        try:
            msg = json.loads(linea)
            if "id" not in msg:          # notificacion: no se responde
                continue
        except (ValueError, TypeError):
            continue
        resp = {"jsonrpc": "2.0", "id": msg["id"]}
        try:
            resp["result"] = atender(msg, c)
        except LookupError as e:
            resp["error"] = {"code": -32601, "message": str(e)}
        except Exception:                # ante la duda, no se ejecuta nada
            resp["error"] = {"code": -32602, "message": "solicitud invalida"}
        print(json.dumps(resp, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
