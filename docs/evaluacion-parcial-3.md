# Evaluación Parcial 3 — Observabilidad, métricas y cumplimiento del pipeline DevOps

Documento técnico de la Evaluación Parcial 3. Describe la arquitectura, las herramientas, las validaciones y las evidencias registradas. Las métricas y estados corresponden a las ejecuciones observadas durante las pruebas.

## 1. Identificación del proyecto

| Campo          | Información                                                         |
| -------------- | ------------------------------------------------------------------- |
| Asignatura     | DevOps — Evaluación Parcial 3                                       |
| Repositorio    | [DevOps-Angel_Ev1](https://github.com/AngeLDurand/DevOps-Angel_Ev1) |
| Microservicio  | FastAPI en Python                                                   |
| Entorno local  | Docker Compose, Nginx, Prometheus, Grafana, Loki y Alloy            |
| Entorno cloud  | AWS EKS, Amazon ECR, CloudFormation y NLB, región `us-east-2`       |
| Automatización | GitHub Actions, Pytest, Bandit, Trivy, SonarCloud                   |

### Alcance

La Evaluación Parcial 3 amplía el pipeline previamente construido con observabilidad local y monitoreo de la aplicación desplegada en Kubernetes. La integración final se realizó en `main` mediante Pull Requests, con controles automáticos de pruebas y calidad.

Es importante diferenciar los entornos: **Prometheus y Loki locales** observan contenedores Docker Compose; **Prometheus en EKS** observa las réplicas Kubernetes; **Grafana local** presenta ambos conjuntos de métricas mediante datasources distintos. El workflow de GitHub Actions simula un despliegue local, mientras que el despliegue de EKS se ejecutó usando `kubectl`.

## 2. Resumen de los seis indicadores

| Indicador                                                | Ponderación | Implementación y evidencia                                                                                                                |
| -------------------------------------------------------- | ----------: | ----------------------------------------------------------------------------------------------------------------------------------------- |
| **IE1** — Monitoreo y logging                            |        20 % | Prometheus, Grafana, Loki y Alloy en Docker Compose; métricas de disponibilidad, tráfico, errores y logs HTTP.                            |
| **IE2** — Microservicio cloud con orquestación           |        20 % | Dos pods de FastAPI en EKS y Prometheus dentro de Kubernetes, configurados con manifiestos y Kustomize.                                   |
| **IE3** — Métricas clave de desempeño y calidad          |        10 % | Dashboards local y EKS con CPU, RAM, latencia, solicitudes y errores; GitHub Actions reporta cobertura y duración de despliegue simulado. |
| **IE4** — Documentación e impacto de la integración      |        10 % | Arquitectura, configuración, verificaciones, relación con CI/CD y uso operativo de las métricas.                                          |
| **IE5** — Políticas automatizadas de seguridad y calidad |        20 % | Bandit, Trivy, SonarCloud y controles de Pull Requests hacia `main`.                                                                      |
| **IE6** — Bloqueo automático ante fallos                 |        20 % | Cobertura mínima del 80 %, trabajos dependientes y Quality Gate; PR de prueba con cobertura insuficiente no integrado.                    |

## 3. IE1 (20 %) — Monitoreo y centralización de logs

### 3.1. Entorno Docker Compose

El archivo [`docker-compose.yml`](../docker-compose.yml) orquesta dos réplicas FastAPI, el proxy Nginx y los servicios de observabilidad.

| Herramienta       | Función                                                                     | Configuración                                                                                      |
| ----------------- | --------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| **Prometheus**    | Consulta periódicamente el endpoint `/metrics` de las réplicas.             | [`prometheus.yml`](../prometheus.yml), descubrimiento DNS del servicio `api`.                      |
| **Grafana**       | Visualiza disponibilidad, tráfico, errores, latencia y consumo de recursos. | [`fastapi-observabilidad.json`](../observabilidad/grafana/dashboards/fastapi-observabilidad.json). |
| **Grafana Alloy** | Descubre los contenedores Docker y recopila los logs de FastAPI.            | [`config.alloy`](../observabilidad/alloy/config.alloy).                                            |
| **Loki**          | Almacena y permite consultar logs mediante LogQL.                           | [`loki-config.yaml`](../observabilidad/loki/loki-config.yaml).                                     |

La instrumentación de FastAPI expone `/metrics` mediante `prometheus_fastapi_instrumentator`; la ruta `/health` devuelve `{"status":"ok"}`.

### 3.2. Comprobaciones realizadas

Desde PowerShell:

```powershell
docker compose config --quiet
docker compose up -d --build
docker compose ps
Invoke-RestMethod http://127.0.0.1:8000/health
```

En Grafana Explore, el datasource de Loki permitió ejecutar:

```logql
{job="fastapi"}
```

Para localizar registros con una respuesta HTTP `404 Not Found`:

```logql
{job="fastapi"} |= "404 Not Found"
```

Se observaron registros de solicitudes HTTP y una petición a `/ruta-inexistente` que devolvió **404 Not Found**. La búsqueda aplica una coincidencia textual sobre el mensaje de log, no una clasificación estructurada de todos los códigos HTTP.

### Evidencias IE1

**Dashboard local:** disponibilidad de dos réplicas, tráfico, latencia, memoria, CPU y logs HTTP.

![Dashboard de observabilidad de FastAPI en Docker Compose](evidencias/01-grafana-local.png)

**Consulta de Loki:** búsqueda específica de `404 Not Found` que identifica un registro correspondiente a `/ruta-inexistente`.

![Consulta de logs HTTP 404 en Grafana Loki](evidencias/02-logs-loki.png)

## 4. IE2 (20 %) — Despliegue del microservicio en AWS EKS

### 4.1. Infraestructura y entrega de imagen

La plantilla [`infra/cloudformation/eks.yaml`](../infra/cloudformation/eks.yaml) crea roles IAM para EKS, el clúster `devops-prueba3-eks` y un grupo de nodos administrado. En el entorno AWS utilizado se configuró `us-east-2`, Kubernetes 1.36 y dos instancias `t3.small`.

El microservicio se empaquetó como imagen Docker `fastapi_devops:v1` y se publicó en el repositorio privado Amazon ECR `devops-angel-fastapi` de esa región. El overlay [`k8s/overlays/aws-personal/`](../k8s/overlays/aws-personal/) configura el namespace, Deployment de FastAPI, servicios y Prometheus.

### 4.2. Arquitectura de Kubernetes

```mermaid
flowchart TB
    CLIENTE["Cliente HTTP"] --> NLB["AWS Network Load Balancer"]
    NLB --> SERVICE["Service fastapi-public"]
    SERVICE --> POD1["FastAPI — pod 1"]
    SERVICE --> POD2["FastAPI — pod 2"]
    PROM["Prometheus EKS"] -->|"/metrics"| POD1
    PROM -->|"/metrics"| POD2
    GRAF["Grafana local"] -->|"kubectl port-forward"| PROM
```

- El Deployment de FastAPI mantiene **dos réplicas** y define sondas _readiness_ y _liveness_ basadas en `/health`.
- El `Service` público es de tipo `LoadBalancer`; AWS aprovisiona un NLB `internet-facing` con puerto `80/TCP`.
- Prometheus descubre los pods mediante un servicio sin IP de clúster (_headless_) llamado `fastapi-metrics` y consulta ambos endpoints individualmente.
- Grafana no se ejecuta en EKS; para visualizar Prometheus se establece un túnel local temporal.

### 4.3. Verificaciones ejecutadas

```powershell
# Confirmar el clúster correcto antes de consultar o modificar recursos.
kubectl config current-context
kubectl get nodes -o wide
kubectl get deployment fastapi -n devops-prueba3
kubectl get pods -n devops-prueba3 -o wide
kubectl get svc -n devops-prueba3
```

Resultados observados durante las pruebas:

- Dos nodos EKS en estado `Ready`.
- Deployment FastAPI `2/2` disponible y pods en estado `Running`.
- Servicio público con hostname AWS y grupo de destinos NLB saludable.
- Respuestas HTTP satisfactorias de `/`, `/health` y `/metrics` a través del balanceador.
- Eliminación de un pod seguida de su reemplazo automático, manteniendo el Deployment en `2/2`.
- Escalado manual de **2 → 3 → 2** pods con respuesta correcta del endpoint `/health`.

### Evidencias IE2

**Kubernetes:** dos nodos en estado `Ready`, Deployment FastAPI `2/2` y Prometheus `1/1`, con pods en ejecución.

![Estado de los nodos, deployments y pods en AWS EKS](evidencias/03-kubernetes-eks.png)

**Prometheus en EKS:** grupo `fastapi-eks` con los dos endpoints `/metrics` en estado `UP`.

![Prometheus EKS con dos targets UP](evidencias/04-prometheus-eks.png)

## 5. IE3 (10 %) — Métricas de desempeño y calidad

### 5.1. Indicadores visualizados en Grafana

El dashboard local [`fastapi-observabilidad.json`](../observabilidad/grafana/dashboards/fastapi-observabilidad.json) presenta siete paneles, incluido un panel de logs de Loki. El dashboard de EKS [`fastapi-eks.json`](../observabilidad/grafana/dashboards/fastapi-eks.json) presenta seis paneles de métricas.

| Métrica                  | Lectura para el operador                                                             | Fuente                           |
| ------------------------ | ------------------------------------------------------------------------------------ | -------------------------------- |
| Réplicas disponibles     | Número de instancias monitoreadas y disponibles.                                     | Prometheus (`up`).               |
| Tráfico HTTP por réplica | Solicitudes por segundo y distribución de la carga.                                  | `rate(http_requests_total[5m])`. |
| Respuestas por estado    | Diferencia entre respuestas satisfactorias `2xx` y errores `4xx`.                    | Instrumentación HTTP.            |
| Latencia p95             | Tiempo bajo el que se encuentran aproximadamente el 95 % de las solicitudes medidas. | Histograma de duración HTTP.     |
| Memoria del proceso      | Uso de RAM por instancia de FastAPI.                                                 | Métricas del proceso.            |
| CPU del proceso          | Actividad de CPU por instancia.                                                      | Métricas del proceso.            |
| Logs HTTP (solo local)   | Consultas a registros e identificación de respuestas 404.                            | Loki/Alloy.                      |

En el dashboard EKS se verificaron **dos series activas**, una por pod. Tras enviar solicitudes HTTP, se visualizaron cambios en el tráfico y series de latencia y consumo del proceso. Los valores observados son muestras de la prueba.

![Dashboard Grafana de FastAPI en AWS EKS con seis paneles](evidencias/05-grafana-eks.png)

Consultas PromQL empleadas para verificar las métricas de EKS:

```promql
up{job="fastapi-eks"}
```

```promql
sum by (instance) (
  rate(http_requests_total{job="fastapi-eks"}[5m])
)
```

### 5.2. Indicadores del pipeline de GitHub Actions

Las métricas del pipeline se publican automáticamente en el **resumen de cada ejecución** del workflow, no en el dashboard de Grafana:

- **Cobertura Pytest:** porcentaje calculado a partir de `coverage.xml`, con umbral obligatorio del **80 %**. Las ejecuciones de validación compartidas registraron **100 %**.
- **Duración del despliegue simulado:** tiempo medido hasta la comprobación del entorno Docker Compose; en una ejecución compartida se registraron **57 segundos**.
- **Resultado del job:** estado de `Deploy Simulation`.

**Cobertura:** resultado 100 % y política mínima de 80 % publicados en el resumen de GitHub Actions.

![Resumen de cobertura de pruebas en GitHub Actions](evidencias/06-cobertura-pruebas.png)

**Duración:** 57 segundos hasta la comprobación del despliegue simulado en una ejecución de `main`.

![Duración del despliegue simulado en GitHub Actions](evidencias/07-duracion-despliegue.png)

## 6. IE4 (10 %) — Integración documentada y decisiones técnicas

### 6.1. Trazabilidad entre los componentes

1. FastAPI expone endpoints de salud y métricas.
2. Prometheus consulta las réplicas de forma periódica.
3. Grafana utiliza las fuentes de Prometheus para visualizar métricas de la aplicación.
4. En el entorno local, Alloy recopila logs Docker y Loki los almacena para su consulta.
5. GitHub Actions aplica pruebas, análisis de seguridad y controles de calidad antes de la integración.
6. Los resultados de CI/CD —incluida la cobertura y la duración del despliegue simulado— quedan visibles en GitHub Actions.

### 6.2. Relación entre monitoreo y calidad continua

La observabilidad permite obtener información **después de iniciar** la aplicación (tráfico, latencia, uso de recursos y registros). Los controles CI/CD verifican requisitos **antes de integrar o desplegar** cambios (pruebas, cobertura, análisis de código e imagen). Estas herramientas cubren momentos diferentes del ciclo de vida y se complementan.

### 6.3. Uso de las métricas en la operación

Las métricas proporcionan señales para identificar problemas y decidir qué comprobar:

| Señal                                  | Comprobación técnica asociada                                                               |
| -------------------------------------- | ------------------------------------------------------------------------------------------- |
| Una réplica deja de aparecer como `UP` | Revisar el pod, las sondas `/health` y los eventos de Kubernetes.                           |
| Aumenta la latencia p95                | Comparar tráfico y uso de CPU/RAM por réplica.                                              |
| Aumentan las respuestas `4xx`          | Examinar rutas consultadas y registros HTTP en el entorno donde esté disponible el logging. |
| Falla la cobertura o el Quality Gate   | Revisar la ejecución CI/CD y corregir los cambios antes de integrarlos.                     |

La comparación de métricas y registros no sustituye el diagnóstico del código, pero permite orientar las verificaciones con datos observables.

## 7. IE5 (20 %) — Políticas de seguridad y calidad automatizadas

El workflow [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) realiza:

| Control               | Resultado esperado                                     | Comportamiento ante fallo                                                   |
| --------------------- | ------------------------------------------------------ | --------------------------------------------------------------------------- |
| Pytest + `pytest-cov` | Pruebas correctas y cobertura al menos del 80 %.       | Falla `Build and Test`.                                                     |
| Bandit                | Análisis estático del código Python.                   | Falla `Security Scan` si el comando devuelve error.                         |
| Trivy                 | Escaneo HIGH/CRITICAL de imágenes FastAPI y Nginx.     | Falla `Docker Image Scan` ante hallazgos aplicables según su configuración. |
| SonarCloud            | Análisis de código y Quality Gate.                     | Falla `SonarCloud Analysis` si no se supera el control configurado.         |
| Reglas de ramas       | Integración mediante PR y checks requeridos en `main`. | Impiden integrar cambios mientras falten verificaciones obligatorias.       |

Se utilizan archivos `requirements.lock` y `requirements-dev.lock`, con instalación de dependencias verificadas mediante `--require-hashes`. La imagen de aplicación utiliza un usuario sin privilegios.

El análisis Trivy usa `ignore-unfixed: true`: por tanto, **no se debe afirmar que bloquea todas las vulnerabilidades existentes**, sino los hallazgos que cumplen los filtros de la configuración.

### Evidencia IE5

La ejecución de `main` muestra los controles `Build and Test`, `Security Scan`, `Docker Image Scan (Trivy)` y `SonarCloud Analysis` correctos, seguidos del despliegue simulado exitoso.

![Trabajos del pipeline CI/CD exitosos en la rama main](evidencias/08-pipeline-exitoso.png)

## 8. IE6 (20 %) — Bloqueo del pipeline ante errores

El pipeline utiliza el orden de ejecución entre jobs: `Security Scan`, `Docker Image Scan` y `SonarCloud Analysis` dependen de `Build and Test`; `Deploy Simulation` depende de que todos los análisis anteriores finalicen correctamente y solamente se ejecuta en un `push` a `main`.

La validación de cobertura se configura con:

```bash
python -m pytest tests/ \
  --cov=src \
  --cov-report=term-missing \
  --cov-report=xml \
  --cov-fail-under=80
```

Durante la prueba de control de calidad del **PR #25** se incorporó temporalmente una ruta no cubierta por las pruebas, reduciendo la cobertura observada a **70,59 %**. `Build and Test` falló automáticamente al no alcanzar el umbral mínimo y el Pull Request terminó cerrado sin integrar sus commits. La captura del PR cerrado acredita la ausencia de merge; el rechazo del control de cobertura queda acreditado por el log del job fallido.

En las ejecuciones exitosas posteriores de `main` se informó cobertura del **100 %** y finalización satisfactoria de los trabajos del pipeline.

### Evidencias IE6

**Control fallido:** Pytest informa cobertura de 70,59 %, por debajo del 80 % configurado.

![Fallo automático de GitHub Actions por cobertura inferior al 80 por ciento](evidencias/09-quality-gate-bloqueo.png)

**PR sin integración:** el PR #25 figura como `Closed with unmerged commits`. Esta imagen complementa la anterior.

![Pull Request de prueba cerrado sin integrar los commits](evidencias/09b-pr-cerrado-sin-merge.png)

Enlaces:

- [PR #25 — Prueba del Quality Gate](https://github.com/AngeLDurand/DevOps-Angel_Ev1/pull/25)
- [PR #26 — Logging centralizado](https://github.com/AngeLDurand/DevOps-Angel_Ev1/pull/26)
- [PR #28 — Métricas CI/CD](https://github.com/AngeLDurand/DevOps-Angel_Ev1/pull/28)
- [PR #29 — Prometheus y Grafana EKS](https://github.com/AngeLDurand/DevOps-Angel_Ev1/pull/29)
- [GitHub Actions](https://github.com/AngeLDurand/DevOps-Angel_Ev1/actions)

## 9. Reproducción de la observabilidad de EKS

### Requisitos previos

- Un clúster EKS funcional, con permisos de acceso y recursos ya desplegados.
- `kubectl` configurado para el contexto correcto.
- Docker Desktop para ejecutar Grafana local.
- Una segunda terminal para mantener el port-forward activo.

### Comprobación del Prometheus del clúster

```powershell
kubectl config current-context
kubectl get deployment prometheus-eks -n devops-prueba3
kubectl get pods -n devops-prueba3
kubectl get svc prometheus-eks -n devops-prueba3
```

### Conexión de Grafana local al clúster

Terminal 1:

```powershell
kubectl port-forward -n devops-prueba3 svc/prometheus-eks 9091:9090
```

Terminal 2:

```powershell
docker compose -f docker-compose.yml -f docker-compose.eks.yml config --quiet
docker compose -f docker-compose.yml -f docker-compose.eks.yml up -d grafana
```

Desde Grafana en `http://127.0.0.1:3000`, abrir el dashboard **DevOps - Observabilidad FastAPI EKS**. La fuente de datos EKS se provisiona con [`prometheus-eks.yml`](../observabilidad/grafana/provisioning/datasources/prometheus-eks.yml) usando `http://host.docker.internal:9091`.

El manifiesto [`prometheus-eks.yaml`](../k8s/overlays/aws-personal/prometheus-eks.yaml) ejecuta Prometheus con retención limitada y almacenamiento efímero `emptyDir`. Los históricos pueden desaparecer si se reemplaza el pod.

## 10. Limitaciones y consideraciones de seguridad

1. **Alcance del logging:** Loki/Alloy recopilan logs Docker locales; no está implementada aquí una solución centralizada de logs de los pods en EKS.
2. **Grafana:** se ejecuta localmente; la consulta a EKS requiere mantener `kubectl port-forward` activo.
3. **Automatización de despliegue:** el pipeline realiza una **simulación con Docker Compose**; no ejecuta `kubectl apply` sobre EKS desde GitHub Actions.
4. **Retención de métricas en EKS:** Prometheus utiliza almacenamiento efímero y retención acotada.
5. **Exposición pública:** el balanceador prueba la API por **HTTP sin TLS**.

## 11. Índice de evidencias

Las diez capturas están integradas en sus respectivas secciones:

| Indicadores | Capturas                                                                       |
| ----------- | ------------------------------------------------------------------------------ |
| IE1         | `01-grafana-local.png`, `02-logs-loki.png`                                     |
| IE2         | `03-kubernetes-eks.png`, `04-prometheus-eks.png`                               |
| IE3         | `05-grafana-eks.png`, `06-cobertura-pruebas.png`, `07-duracion-despliegue.png` |
| IE5         | `08-pipeline-exitoso.png`                                                      |
| IE6         | `09-quality-gate-bloqueo.png`, `09b-pr-cerrado-sin-merge.png`                  |

IE4 se documenta mediante la arquitectura, las configuraciones, las comprobaciones y la relación entre monitoreo y controles CI/CD.

## 12. Uso de inteligencia artificial

Se utilizó asistencia de IA conversacional como apoyo para organizar la documentación, revisar redacción y sintaxis y explicar comandos. Las configuraciones, los resultados y las capturas de este documento corresponden al proyecto y a las pruebas registradas.
