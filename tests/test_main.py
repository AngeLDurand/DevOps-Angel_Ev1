from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"mensaje": "¡Hola, pipeline CI/CD!"}

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_metrics_endpoint():
    # Generar una petición HTTP que pueda registrar Prometheus.
    client.get("/health")

    # Consultar las métricas expuestas por FastAPI.
    response = client.get("/metrics")

    # Verificar que el endpoint responde correctamente.
    assert response.status_code == 200

    # Comprobar que se publica la métrica de peticiones HTTP.
    assert "http_requests_total" in response.text