# The JSON of each report

Inside a value, `**bold**`, `` `code` `` and `[text](https://…)` are the only markup; the rest is
escaped.

## card

| Field | Required | What |
|---|---|---|
| `eyebrow` | yes | Where we are, in one line: the project, what we are after |
| `question` | yes | The decision, as a question |
| `context` | no | A list of blocks, drawn in order (below) |
| `options` | yes | Two or three `{key, title, means, recommended}`; exactly one `recommended: true`. Doing nothing or dropping the work is one of them when it is viable |
| `why` | no | Why the recommended one, drawn as "Por qué la A:" |
| `if_no_answer` | yes | What happens if the user does not answer |
| `quiz` | no | One to three test questions on consequences ("¿qué pasa si…?"): `{q, choices, right, why}`, three or four `choices`, `right` the index of the right one from 0, `why` shown once the user picks |

Context blocks, one key each:

| Block | Shape |
|---|---|
| `{"text": …}` | A paragraph. Optional `lead` (bold, before the text) and `muted: true` |
| `{"heading": …}` | A section title |
| `{"figures": [...]}` | Big numbers: `{value, label, counts, excludes}`, optional `tone`: `good`, `info`, `warn`, `bad` |
| `{"before_after": {...}}` | Two columns of steps: `before`, `after` (each a list of strings or `{text, mark: "bad"\|"ok"}`), optional `before_title` (default "Antes") and `after_title` (default "Después") |
| `{"table": {"head": [...], "rows": [[...]]}}` | A table; a cell is a string or `{text, mark}`, and every row has as many cells as `head` |
| `{"html": …}` | Raw HTML |

```json
{
  "eyebrow": "Tienda de discos · correos a clientes",
  "question": "¿Avisamos por correo cuando un disco agotado vuelve?",
  "context": [
    {"text": "Marta quiso un vinilo agotado y no volvió a mirar. Llegaron tres copias y siguen en el almacén."},
    {"figures": [
      {"value": "41", "label": "discos repuestos que nadie ha comprado", "tone": "warn",
       "counts": "discos repuestos en noviembre sin ninguna venta después",
       "excludes": "los de segunda mano"}
    ]}
  ],
  "options": [
    {"key": "A", "title": "Avisar", "recommended": true, "means": "Quien lo pidió recibe un correo ese día."},
    {"key": "B", "title": "Dejarlo", "means": "El cliente se entera si vuelve a mirar."}
  ],
  "why": "ya sabemos quién los quería.",
  "if_no_answer": "la B."
}
```

## retro

| Field | Required | What |
|---|---|---|
| `eyebrow`, `title` | yes | Where we are; the headline |
| `lead` | no | One line under the title, e.g. "De más a menos grave." |
| `items` | yes | The improvements, most severe first: `{title, kind, happened, remedy, why_not_stronger, where}`. `kind` is the remedy type, strongest first: `architecture`, `guardrail`, `tooling`, `steering` (the ladder of the `retro` skill). `why_not_stronger` says why no stronger type works; only `architecture` may leave it out |
| `open_first` | no | How many items start open (default 3); the counts per kind are computed |
| `decision` | yes | `{question, options, why, if_no_answer}`, as on the card |
| `quiz` | no | As on the card |

```json
{
  "eyebrow": "Retrospectiva · sesión de hoy en la tienda de discos",
  "title": "Una mejora para la próxima vez",
  "items": [
    {"title": "Las capturas se subieron a mano", "kind": "tooling",
     "happened": "Cada captura costó cinco comandos, y una acabó en la rama equivocada.",
     "remedy": "Un script que las publica y devuelve los enlaces.",
     "why_not_stronger": "Arquitectura y barrera: es coste, no un error que impedir.",
     "where": "scripts/"}
  ],
  "decision": {
    "question": "¿la pongo en marcha?",
    "options": [
      {"key": "A", "title": "Sí", "recommended": true, "means": "Lo hago hoy."},
      {"key": "B", "title": "No", "means": "Seguimos a mano."}
    ],
    "if_no_answer": "la B."
  }
}
```

## board

| Field | Required | What |
|---|---|---|
| `eyebrow`, `title` | yes | Where we are; the headline |
| `lead` | no | One line under the title |
| `waiting` | yes | What waits for the user, the first to decide first: `{title, lost, since}`; `since` is optional. `[]` when nothing does |
| `columns` | yes | One to five `{name, cards}`, left to right. A card is `{title, waits_on, note}`: with `waits_on` (a person, never "someone") it is stuck and stays in sight; without it, it advances alone and is folded |
| `quiz` | no | As on the card |

```json
{
  "eyebrow": "Tienda de discos · lo que ha pasado esta tarde",
  "title": "Dos cambios publicados y una decisión tuya",
  "waiting": [{"title": "¿Avisamos por correo cuando un disco vuelve?", "lost": "Ese aviso está parado.", "since": "hoy, 17:40"}],
  "columns": [
    {"name": "En marcha", "cards": [{"title": "El aviso de disco repuesto", "waits_on": "ti"}, {"title": "El buscador entiende acentos"}]},
    {"name": "Publicado", "cards": [{"title": "El carrito cobra todas las copias", "note": "Comprobado en producción"}]}
  ]
}
```
