from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="Microservicio API DevOps")

@app.get("/")
def read_root():
    return {"mensaje": "¡Hola, pipeline CI/CD!"}

@app.get("/health")
def health_check():
    # Ruta básica para monitorear que el servicio está vivo
    return {"status": "ok"}

# Endpoint temporal para demostrar el control de calidad del CI.
# No se agregan pruebas intencionalmente en esta rama.

@app.get("/quality-demo")
def quality_demo():
    numeros = [10, 20, 30]
    total = sum(numeros)
    cantidad = len(numeros)
    promedio = total / cantidad

    return {
        "total": total,
        "promedio": promedio,
    }


# Habilitar la recolección de métricas HTTP para Prometheus.
Instrumentator(
    excluded_handlers=["/metrics"]
).instrument(app).expose(
    app,
    endpoint="/metrics",
    include_in_schema=False,
)