from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator
from typing import List, Literal
import uvicorn
import json

# ==========================================
# 1. DEFINICIÓN DE CONTRATOS (PYDANTIC)
# ==========================================

class Entity(BaseModel):
    name: str
    type: Literal["PERSON", "ORG", "DATE", "LOCATION", "OTHER"]

class ExtractRequest(BaseModel):
    text: str = Field(..., description="Texto a analizar")
    domain: str = Field(..., description="Contexto del texto (ej. universidad, ventas)")

class ExtractResponse(BaseModel):
    summary: str = Field(..., description="Resumen en máximo 60 palabras")
    entities: List[Entity]
    actions: List[str]
    confidence: float = Field(..., ge=0, le=1, description="Nivel de confianza de 0 a 1")
    needs_clarification: bool
    clarifying_questions: List[str]

    @field_validator('clarifying_questions')
    @classmethod
    def check_questions_if_clarification_needed(cls, v, info):
        needs_clarif = info.data.get('needs_clarification')
        if needs_clarif and len(v) < 2:
            raise ValueError('Debe incluir al menos 2 preguntas si needs_clarification es true')
        if not needs_clarif and len(v) > 0:
            raise ValueError('clarifying_questions debe estar vacío si needs_clarification es false')
        return v

# ==========================================
# 2. CONFIGURACIÓN DE FASTAPI
# ==========================================

app = FastAPI(
    title="API de Extracción Estructurada",
    description="Microservicio que extrae información validada usando modelos de lenguaje.",
    version="1.0.0"
)

# ==========================================
# 3. ENDPOINTS Y LÓGICA
# ==========================================

@app.post("/extract", response_model=ExtractResponse)
async def extract_information(request: ExtractRequest):
    try:
        # Aquí es donde harías la llamada real a OpenAI, Gemini, etc.
        # Para este ejemplo, usamos una función simulada.
        raw_llm_response = call_mock_llm(request.text, request.domain)
        
        # Convertimos el string JSON del LLM a un diccionario de Python
        parsed_response = json.loads(raw_llm_response)
        
        # FastAPI y Pydantic se encargarán de validar que `parsed_response`
        # cumpla estrictamente con la forma de `ExtractResponse`.
        return parsed_response

    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="El modelo no devolvió un JSON válido.")
    except Exception as e:
        # Captura errores de validación de Pydantic y otros
        raise HTTPException(status_code=400, detail=str(e))

# ==========================================
# 4. SIMULADOR DEL LLM (PARA PRUEBAS)
# ==========================================

def call_mock_llm(text: str, domain: str) -> str:
    """
    Simula la respuesta en formato JSON de un LLM.
    Si el texto es muy corto, simula que necesita aclaración.
    """
    if len(text) < 30:
        return json.dumps({
            "summary": "Texto insuficiente para generar un resumen detallado.",
            "entities": [],
            "actions": [],
            "confidence": 0.2,
            "needs_clarification": True,
            "clarifying_questions": [
                "¿Podría proporcionar más detalles sobre el evento o la situación?",
                "¿Quiénes están involucrados en este contexto?"
            ]
        })
    
    return json.dumps({
        "summary": "Se programó una reunión universitaria en el auditorio principal. María López coordina y se debe confirmar asistencia.",
        "entities": [
            { "name": "Universidad", "type": "ORG" },
            { "name": "María López", "type": "PERSON" }
        ],
        "actions": [
            "Confirmar asistencia",
            "Coordinar logística"
        ],
        "confidence": 0.95,
        "needs_clarification": False,
        "clarifying_questions": []
    })

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)