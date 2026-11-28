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


# Habilitar la recolección de métricas HTTP para Prometheus.
Instrumentator(
    excluded_handlers=["/metrics"]
).instrument(app).expose(
    app,
    endpoint="/metrics",
    include_in_schema=False,
)