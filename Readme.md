# DevOps-Angel_Ev1

Proyecto académico DevOps que integra un microservicio **FastAPI** con pruebas, seguridad, contenedores, Kubernetes y observabilidad. El trabajo se desarrolló progresivamente: control de versiones (evaluación 1), CI/CD con Docker (evaluación 2) y monitoreo en Docker y AWS EKS (evaluación 3).

**[Ver la documentación completa de la Evaluación Parcial 3](docs/evaluacion-parcial-3.md)**, organizada según sus seis indicadores y con capturas de evidencia.

## Arquitectura

| Entorno                  | Componentes y función                                                                                                                      |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------ |
| **Docker Compose local** | Dos réplicas FastAPI, Nginx como balanceador, Prometheus para métricas, Grafana para visualizarlas y Alloy + Loki para los logs.           |
| **AWS EKS**              | Dos pods FastAPI distribuidos en Kubernetes, un Network Load Balancer público y Prometheus dentro del clúster que consulta ambas réplicas. |
| **Grafana para EKS**     | Grafana se ejecuta en la PC y consulta Prometheus de EKS mediante `kubectl port-forward`.                                                  |
| **CI/CD**                | GitHub Actions ejecuta Pytest, Bandit, Trivy, SonarCloud y un despliegue simulado con Docker Compose.                                      |

## Estructura principal

```text
.
├── .github/workflows/ci.yml           # Pipeline CI/CD
├── src/                               # Microservicio FastAPI
├── tests/                             # Pruebas automatizadas
├── Dockerfile                         # Imagen del microservicio
├── docker-compose.yml                 # Entorno Docker y observabilidad local
├── docker-compose.eks.yml             # Grafana con datasource de EKS
├── prometheus.yml                     # Monitoreo local
├── infra/cloudformation/eks.yaml      # Infraestructura de EKS
├── k8s/overlays/aws-personal/         # Aplicación y Prometheus en EKS
├── observabilidad/
│   ├── alloy/                          # Recolección de logs
│   ├── loki/                           # Almacenamiento de logs
│   └── grafana/                        # Dashboards JSON y datasources
└── docs/
    ├── evaluacion-parcial-3.md        # Informe técnico
    └── evidencias/                    # Capturas de validación
```

## Ejecutar el entorno local

Requisito: Docker Desktop con Docker Compose.

Desde PowerShell, en la raíz del repositorio:

```powershell
docker compose config --quiet
docker compose up -d --build
docker compose ps

# Verificar el endpoint de salud.
Invoke-RestMethod http://127.0.0.1:8000/health
```

| Servicio                | Dirección              |
| ----------------------- | ---------------------- |
| FastAPI, mediante Nginx | http://127.0.0.1:8000  |
| Prometheus local        | http://127.0.0.1:9090  |
| Grafana                 | http://127.0.0.1:3000  |
| Loki                    | http://127.0.0.1:3100  |
| Alloy                   | http://127.0.0.1:12345 |

FastAPI expone `/` (respuesta de bienvenida), `/health` (estado) y `/metrics` (métricas Prometheus).

Para detener los servicios sin borrar sus volúmenes:

```powershell
docker compose down
```

## Consultar las métricas de AWS EKS

Se requiere un clúster ya desplegado y acceso a Kubernetes mediante `kubectl`. Comprobar primero el contexto:

```powershell
kubectl config current-context
kubectl get nodes
kubectl get pods -n devops-prueba3
```

En una terminal, mantener el acceso a Prometheus de EKS:

```powershell
kubectl port-forward -n devops-prueba3 svc/prometheus-eks 9091:9090
```

En otra terminal, iniciar Grafana con el datasource adicional:

```powershell
docker compose -f docker-compose.yml -f docker-compose.eks.yml up -d grafana
```

Abrir Grafana en http://127.0.0.1:3000 y seleccionar **DevOps - Observabilidad FastAPI EKS**. La conexión a Prometheus de EKS depende de mantener activo el `port-forward`.

## Pipeline y controles de calidad

El workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) incluye:

1. **Build and Test:** Pytest, cobertura mínima del **80 %**, imagen Docker y verificación de dos réplicas.
2. **Security Scan:** análisis estático con Bandit.
3. **Docker Image Scan (Trivy):** revisión de vulnerabilidades HIGH/CRITICAL según los filtros configurados.
4. **SonarCloud Analysis:** análisis del código y Quality Gate.
5. **Deploy Simulation:** al actualizar `main`, despliegue de prueba con Docker Compose y registro de su duración.

Las ejecuciones correctas registraron **100 % de cobertura**. Un PR de prueba con cobertura insuficiente mostró el fallo automático del control del 80 %. Las métricas de cobertura y duración se publican en los resúmenes de GitHub Actions.

- [Ejecuciones de GitHub Actions](https://github.com/AngeLDurand/DevOps-Angel_Ev1/actions)
- [PR #26 — Logs con Loki y Alloy](https://github.com/AngeLDurand/DevOps-Angel_Ev1/pull/26)
- [PR #28 — Métricas del pipeline](https://github.com/AngeLDurand/DevOps-Angel_Ev1/pull/28)
- [PR #29 — Observabilidad en EKS](https://github.com/AngeLDurand/DevOps-Angel_Ev1/pull/29)

## Alcance y documentación

- El logging con **Loki y Alloy** está implementado para Docker Compose local, no para los logs de pods de EKS.
- **Grafana para EKS** se ejecuta localmente; **Prometheus** se ejecuta dentro del clúster.
- GitHub Actions realiza una **simulación de despliegue local**, no un despliegue automático hacia EKS.
- EKS, EC2 y el balanceador AWS pueden generar costos mientras estén activos.

Los detalles técnicos, las consultas, las verificaciones y las **10 capturas de evidencia** están disponibles en [la documentación de la Evaluación Parcial 3](docs/evaluacion-parcial-3.md).

## API pública desplegada en AWS EKS

El microservicio FastAPI está desplegado en Amazon EKS y se expone públicamente mediante un Network Load Balancer (NLB).

### URL pública

[Acceder a FastAPI en AWS](http://a231ec496565b4d7bbe466adb7ebab18-77b410d844862323.elb.us-east-2.amazonaws.com/)

### Endpoints disponibles

| Endpoint                                                                                                 | Descripción              | Resultado esperado    |
| -------------------------------------------------------------------------------------------------------- | ------------------------ | --------------------- |
| [/] (http://a231ec496565b4d7bbe466adb7ebab18-77b410d844862323.elb.us-east-2.amazonaws.com/)              | Página principal         | Mensaje de bienvenida |
| [/health](http://a231ec496565b4d7bbe466adb7ebab18-77b410d844862323.elb.us-east-2.amazonaws.com/health)   | Estado del microservicio | `{"status":"ok"}`     |
| [/metrics](http://a231ec496565b4d7bbe466adb7ebab18-77b410d844862323.elb.us-east-2.amazonaws.com/metrics) | Métricas de Prometheus   | HTTP 200              |

### Consideraciones

- Región AWS: `us-east-2`.
- Clúster EKS: `devops-prueba3-eks`.
- Namespace: `devops-prueba3`.
- Réplicas FastAPI configuradas: 2.
- Balanceador: Network Load Balancer público.
- Protocolo: HTTP, puerto 80.
