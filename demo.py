"""python demo.py  (sin internet ni dependencias; datos ficticios)"""
import json, secrets
from lexwarrant import LexWarrant

for nombre in ("hotel", "datacenter"):
    with open(f"politicas/{nombre}.json", encoding="utf-8") as f:
        c = LexWarrant(":memory:", secrets.token_bytes(32), json.load(f))
    print(f"\n=== {nombre.upper()} ===")
    ver = lambda t, a: print(f"{t:<40} {a['decision']:<9} {a['motivo']}")
    if nombre == "hotel":
        agente = "bot-reservas"
        c.ordenar("O-1", "jefa.recepcion", agente, "reembolsar", "reserva/*", maximo=100, usos=2)
        pedir = lambda v, *o: c.solicitar(agente, "reembolsar", "reserva/8841", o, v, "O-1")
        ver("Pedido del operador", pedir(80, "operador"))
        dudosa = pedir(80, "operador", "correo_huesped"); ver("Influido por correo de huesped", dudosa)
        ver("Contrafirma del gerente", c.resolver(dudosa["n"], "gerente.turno", True))
        ver("Tercer reembolso", pedir(10, "operador"))
        ver("Exportar huespedes", c.solicitar(agente, "exportar_huespedes", "crm", ["correo_huesped"]))
    else:
        agente = "bot-clima"
        c.ordenar("O-2", "guardia.noc", agente, "cambiar_consigna", "sala/A/*", maximo=27)
        pedir = lambda r, *o: c.solicitar(agente, "cambiar_consigna", r, o, 24, "O-2")
        ver("Ajuste ordenado por la guardia", pedir("sala/A/crac1", "operador"))
        ver("Otra sala", pedir("sala/B/crac1", "operador"))
        c.suspender(agente, "guardia.noc")
        ver("Tras el interruptor de emergencia", pedir("sala/A/crac1", "operador"))
    print("Perfil:", json.dumps(c.perfil(agente), ensure_ascii=False))
    print("Cadena de custodia integra:", c.verificar())
