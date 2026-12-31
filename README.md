# LexWarrant (lex-warrant)

**Policy-as-Law:** las decisiones salen de reglas deterministas en código; ningún modelo de lenguaje decide.

> **Ninguna acción crítica de un agente de IA sin una orden firmada, limitada y vigente.**
> *No critical agent action without a valid warrant.*

Prototipo de autorización y cadena de custodia para agentes de IA en operaciones críticas (hotelería y centros de datos).
Aplica la lógica de la orden judicial: quién autoriza, qué acción, sobre qué, hasta cuánto y hasta cuándo.

## Enfoque
No asume que el modelo se portará bien: asume que puede ser manipulado por un correo, un ticket o un documento,
y pone el control fuera del modelo.

## Qué hace
- Deniega por defecto toda acción no declarada.
- Órdenes firmadas (HMAC-SHA256) con alcance, tope, vencimiento y número de usos.
- Origen no confiable o desconocido: decide una persona, distinta de quien emitió la orden.
- Lista de personas autorizadas, e interruptor para suspender un agente.
- Libro de actas encadenado, expediente exportable y nivel de alerta por reglas visibles.
- Servidor MCP mínimo con conectores simulados.

## Probar (Python 3.9+, sin dependencias, sin internet)
    python demo.py
    python -m unittest discover -s tests -v

## Usar
    export LEXWARRANT_CLAVE=$(python -c "import secrets;print(secrets.token_hex(32))")
    python -m lexwarrant.cli ordenar O-1 jefa.recepcion bot-reservas reembolsar "reserva/*" --maximo 100
    python -m lexwarrant.cli solicitar bot-reservas reembolsar reserva/1 --valor 50 --orden O-1 --origen correo_huesped
    python -m lexwarrant.cli pendientes
    python -m lexwarrant.cli aprobar 1 gerente.turno
    python -m lexwarrant.cli suspender bot-reservas jefa.recepcion
    python -m lexwarrant.cli verificar
    python -m lexwarrant.cli informe actas.html
    python -m lexwarrant.cli expediente bot-reservas expediente.json

PowerShell: `$env:LEXWARRANT_CLAVE = python -c "import secrets;print(secrets.token_hex(32))"`

## Conectar por MCP
    {"mcpServers": {"lexwarrant": {
      "command": "python", "args": ["-m", "lexwarrant.mcp_server"], "cwd": "/ruta/al/repo",
      "env": {"LEXWARRANT_CLAVE": "...", "LEXWARRANT_AGENTE": "bot-reservas",
              "LEXWARRANT_ORIGENES": "correo_huesped",
              "LEXWARRANT_DB": "/ruta/lexwarrant.db",
              "LEXWARRANT_POLITICA": "/ruta/al/repo/politicas/hotel.json"}}}}

No se probó todavía contra un cliente MCP real.

## Arquitectura
    Agente -> conector -> LEXWARRANT (política -> orden -> origen) -> PERMITIR / ESCALAR / DENEGAR
                                      -> libro de actas (SQLite + HMAC-SHA256 encadenado)

## Límites (leer)
- Solo protege las acciones que pasan obligatoriamente por él.
- El origen lo etiqueta el orquestador; si etiqueta mal, decide mal.
- En el ejemplo MCP la clave comparte equipo con el cliente: en un despliegue real debe estar aislada.
- Las personas se identifican por nombre escrito: falta autenticación.
- HMAC no aporta no repudio. Para detectar borrado al final, guardar el sello fuera del sistema.
- No filtra datos sensibles (no es un DLP) y no controla equipos físicos reales.

## Documentación
[Arquitectura](docs/ARQUITECTURA.md) · [Amenazas](docs/AMENAZAS.md) · [Cumplimiento](docs/CUMPLIMIENTO.md) · [Comparación](docs/COMPARACION.md)

## Hoja de ruta
Firmas Ed25519 por persona · autenticación (OIDC/MFA) · sello externo automático · adaptador a un PMS o BMS de laboratorio.

## Proyectos relacionados del autor
- [cryowarden](https://github.com/it-prof-Carlos/cryowarden): guardián para refrigeración en centros de datos.
- [gdic-ia-so-criticos](https://github.com/it-prof-Carlos/gdic-ia-so-criticos): datos abiertos en infraestructuras críticas.

## Autoría
Carlos Gallardo · Ciberseguridad en IA, Inteligencia Criminal, Auditoría ISO. Desarrollado con asistencia de IA.
