# API de Extracción Estructurada

Microservicio que extrae información estructurada de texto usando modelos de lenguaje. Soporta entidades nombradas, acciones sugeridas y detección de casos ambiguos que requieren aclaración del usuario.

---

## Requisitos previos

- Python 3.8+
- pip

---

## Instalación

```bash
pip install -r requirements.txt
```

---

## Cómo ejecutar el proyecto

### Opción 1: Directo con Python

```bash
python main.py
```

### Opción 2: Con Uvicorn

```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

La API estará disponible en: **http://127.0.0.1:8000**

- Documentación interactiva (Swagger): http://127.0.0.1:8000/docs  
- Documentación ReDoc: http://127.0.0.1:8000/redoc  

---

## Pruebas a realizar

### 1. Levantar la API

```bash
python main.py
```

### 2. Ejecutar pruebas al endpoint `POST /extract`

#### Caso A: Texto claro — `needs_clarification = false`

El texto tiene suficiente contexto (≥ 30 caracteres). La API devuelve extracción completa sin pedir aclaraciones.

**Request:**

```bash
curl -X POST "http://127.0.0.1:8000/extract" \
  -H "Content-Type: application/json" \
  -d "{\"text\": \"Mañana hay reunión en la universidad con María López para coordinar el evento del auditorio principal. Confirmar asistencia.\", \"domain\": \"universidad\"}"
```

**Resultado esperado:**

- `needs_clarification`: `false`
- `clarifying_questions`: `[]`
- `confidence`: valor alto (ej. 0.95)
- `summary`, `entities` y `actions` con contenido extraído

---

#### Caso B: Texto ambiguo — `needs_clarification = true` y ≥ 2 preguntas

El texto es muy corto (< 30 caracteres). La API detecta ambigüedad y devuelve al menos 2 preguntas de aclaración.

**Request:**

```bash
curl -X POST "http://127.0.0.1:8000/extract" \
  -H "Content-Type: application/json" \
  -d "{\"text\": \"Reunión mañana.\", \"domain\": \"universidad\"}"
```

**Resultado esperado:**

- `needs_clarification`: `true`
- `clarifying_questions`: array con **al menos 2 preguntas**
- `confidence`: valor bajo (ej. 0.2)

---

## Explicación técnica breve

### 1. Cómo definieron el modelo/contrato

El contrato se define con **Pydantic** en `main.py`:

- **`ExtractRequest`**: `text` (string) y `domain` (string), ambos obligatorios.
- **`ExtractResponse`**: `summary`, `entities`, `actions`, `confidence`, `needs_clarification`, `clarifying_questions`.
- **`Entity`**: `name` (string) y `type` (`PERSON`, `ORG`, `DATE`, `LOCATION`, `OTHER`).
- **`confidence`**: valor entre 0 y 1 (`ge=0`, `le=1`).

Pydantic garantiza tipos y restricciones en la entrada y en la salida antes de devolverla al cliente.

### 2. Cómo validan la salida

La validación ocurre en dos capas:

1. **Modelo `ExtractResponse`**: todos los campos deben cumplir sus tipos y restricciones.
2. **`field_validator` en `clarifying_questions`**:
   - Si `needs_clarification == true` → debe haber **al menos 2 preguntas**.
   - Si `needs_clarification == false` → `clarifying_questions` debe estar **vacío**.

Si la salida no cumple estas reglas, Pydantic lanza `ValidationError` y la API responde con `400 Bad Request` y el detalle del error.

### 3. Cómo decidieron cuándo pedir aclaración

La decisión se toma en el simulador `call_mock_llm()`:

- **Texto corto** (`len(text) < 30`):
  - `needs_clarification = true`
  - Devuelve ≥ 2 preguntas en `clarifying_questions`
  - `confidence` bajo (~0.2)

- **Texto suficiente** (`len(text) >= 30`):
  - `needs_clarification = false`
  - `clarifying_questions = []`
  - `confidence` alto (~0.95)

En un flujo real, esta lógica vendría del LLM (p. ej. reglas, umbrales de confianza o prompts que expliciten cuándo pedir aclaración).
