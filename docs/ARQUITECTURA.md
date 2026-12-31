# Arquitectura

```mermaid
flowchart LR
    P[Persona autorizada] -->|orden firmada| L[LexWarrant]
    O[Orquestador] -->|identidad y origen| L
    A[Agente de IA] -->|solicitud| L
    L --> D{Reglas}
    D -->|PERMITIR| E[Conector simulado]
    D -->|ESCALAR| H[Segunda persona]
    D -->|DENEGAR| X[Sin ejecucion]
    L --> B[(Libro de actas)]
    B --> R[Informe y expediente]
```

## Orden de decisión
1. Cadena de actas íntegra; si no, se bloquea todo.
2. Agente no suspendido.
3. Acción no prohibida; valor y recurso válidos.
4. Lectura: se permite. Acción no declarada: se deniega.
5. Orden vigente: firma, agente, acción, recurso, vencimiento, usos y tope.
6. Origen confiable; si no, escala.

## Módulos
| Archivo | Función |
|---|---|
| `lexwarrant/core.py` | Reglas, órdenes, actas, perfil y expediente |
| `lexwarrant/cli.py` | Operación por consola |
| `lexwarrant/mcp_server.py` | Servidor MCP mínimo (stdio) |
| `lexwarrant/config.py` | Configuración por variables de entorno |
| `politicas/` | Acciones y personas autorizadas por escenario |
