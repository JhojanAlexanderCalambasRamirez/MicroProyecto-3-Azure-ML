# Microproyecto 3 — Triage de Soporte TI con Azure Machine Learning

**Computación en la Nube — Universidad Autónoma de Occidente**
**Docente:** Prof. Oscar Mondragón

---

## Integrantes

| Nombre | Código |
|---|---|
| Alexander Calambas Ramirez | 22602907 |
| Angelo Parra Cortez | 22506988 |
| Oscar Portela Ospina | 22507314 |

---

## Descripción del proyecto

En los help desks y áreas de soporte TI, el proceso de triage inicial es una de las actividades más repetitivas y propensas a errores. Los agentes deben leer manualmente descripciones de usuarios, interpretar capturas de pantalla y determinar el tipo de incidente para enrutarlo al equipo correcto.

Este proyecto propone una solución basada en **Visión por Computadora con Transformers** y desplegada en **Azure Machine Learning** para automatizar ese triage: el sistema recibe una captura de pantalla de un incidente TI, la clasifica en una categoría de soporte predefinida y sugiere el equipo responsable de atenderlo.

---

---

# Punto 1 — Análisis de Requerimientos (20%)

---

## 1a. Descripción de la empresa y requerimientos

### Empresa: UAO HelpDesk Services

**UAO HelpDesk Services** es el área de soporte TI de una universidad que atiende incidentes reportados por estudiantes, docentes y administrativos. El equipo recibe diariamente entre 80 y 150 tickets de soporte, muchos de ellos acompañados de capturas de pantalla del problema.

### Problemática

El proceso de **triage manual** es el principal cuello de botella:

- Un agente debe leer cada ticket, interpretar la captura de pantalla y determinar el tipo de incidente
- Este proceso tarda entre 3 y 8 minutos por ticket
- Los errores de enrutamiento generan retrasos adicionales y aumentan el MTTR (Mean Time To Resolution)
- El 60% de los tickets incluyen capturas de pantalla que podrían clasificarse automáticamente

### Requerimientos funcionales

| ID | Requerimiento | Criterio de aceptación |
|---|---|---|
| RF-01 | Clasificar imágenes en 7 categorías de soporte | Macro-F1 >= 0.70 en dataset de evaluación |
| RF-02 | Retornar predicción con score de confianza | Top-3 categorías con probabilidad |
| RF-03 | Rechazar clasificaciones con baja confianza | Score < 0.40 → "Revisión humana" |
| RF-04 | Interfaz web para carga de imágenes | Accesible desde navegador sin instalación |
| RF-05 | Endpoint REST para integración | POST /api/predict retorna JSON |
| RF-06 | Generar reporte PDF del triage | Incluye imagen, categoría, score y timestamp |
| RF-07 | Healthcheck del servicio | GET /health retorna 200 en < 1s |

### Restricciones

| ID | Restricción | Justificación |
|---|---|---|
| RNF-01 | Inferencia sin GPU | Reducción de costos en producción |
| RNF-02 | Imágenes < 8 MB | Límite de tamaño para uploads |
| RNF-03 | Respuesta < 2 segundos | Experiencia de usuario aceptable |
| RNF-04 | Sin datos PII en dataset | Cumplimiento normativa de privacidad |
| RNF-05 | Confianza mínima 0.40 | Evitar enrutamientos automáticos erróneos |

### Categorías de clasificación

| Categoría | Ejemplos de imagen | Equipo sugerido |
|---|---|---|
| Red / Conectividad | Router, switch, Wi-Fi, errores de conexión | Equipo Redes |
| Acceso / Contraseñas | Pantallas de login, bloqueos, MFA | Soporte N1 / IAM |
| Correo / Office 365 | Outlook, OWA, errores de sincronización | Equipo O365 |
| Impresión / Periféricos | Impresoras, spooler, escáneres | Equipo Periféricos |
| Aplicación / Errores | Stack traces, errores de app, crash Windows | Equipo Aplicaciones |
| Hardware / Equipo | PC sin encender, pantallas, componentes | Equipo Hardware |
| VPN / Remoto | Cliente VPN, errores de túnel, RDP | Equipo Seguridad/Redes |

---

## 1b. Generación y selección de alternativas

Se evaluaron 4 alternativas para resolver el problema de clasificación de imágenes:

| Alternativa | Pros | Contras | Decisión |
|---|---|---|---|
| CNN clásica (ResNet50, VGG16) | Alta precisión en imágenes | Requiere GPU, dataset grande (>1000 imgs), tiempo de entrenamiento alto | Descartada |
| **DeiT-Tiny + SVM** | CPU-only, ligero (~22 MB), rápido, dataset pequeño (20–50 imgs/categoría) | Precisión moderada en dataset pequeño | **Elegida** |
| Azure Custom Vision | Sin código, interfaz gráfica, fácil de usar | Costo recurrente por predicción, dependencia total de Azure, menos flexible | Alternativa documentada |
| GPT-4 Vision | Muy preciso, sin entrenamiento | Costo muy alto (~$0.01/imagen), latencia alta, dependencia de OpenAI | Descartada |

### Justificación de la alternativa elegida

**DeiT-Tiny (Data-efficient Image Transformers)** de Facebook AI Research fue seleccionado porque:

1. Es un modelo Vision Transformer preentrenado en ImageNet-1k, optimizado para datasets pequeños
2. Produce embeddings de 192 dimensiones por imagen en CPU en < 1 segundo
3. El clasificador final (SVM con kernel RBF, C=10) es ligero y exportable como `.pkl`
4. El modelo completo ocupa ~22 MB en disco y ~200 MB en RAM
5. Permite entrenamiento con 20–50 imágenes por categoría sin sobreajuste severo

---

## 1c. Propuesta del Pipeline de Azure Machine Learning

### Componentes Azure ML utilizados

| Componente | Servicio Azure | Función en el pipeline |
|---|---|---|
| Almacenamiento del dataset | Azure Blob Storage | Almacena las 405 imágenes en 7 categorías (163 MB) |
| Registro de datos | Azure ML Data Asset | Versiona el dataset como `triage-dataset:2` |
| Cluster de cómputo | Azure ML Compute (AmlCompute) | Ejecuta el job de entrenamiento (Standard_DS3_v2, min=0, max=2) |
| Job de entrenamiento | Azure ML Command Job | Ejecuta `scripts/train_aml.py`: extrae embeddings, entrena SVM, guarda artefactos |
| Tracking de experimentos | MLflow integrado en Azure ML | Registra parámetros, métricas (F1, accuracy) y artefactos |
| Registro de modelo | Azure ML Model Registry | Versiona el modelo entrenado como `triage-ti-model:1` |
| Almacenamiento del workspace | Azure Storage Account | Storage por defecto del workspace (logs, artefactos, estado de jobs) |
| Gestión de secretos | Azure Key Vault | Almacena credenciales y llaves de acceso del workspace de forma segura |
| Monitoreo y telemetría | Azure Application Insights | Registra métricas de rendimiento, errores y solicitudes del servicio |
| Análisis de logs | Azure Log Analytics Workspace | Centraliza y analiza los logs de Application Insights y del ACI |
| Registro de contenedores | Azure Container Registry | Almacena la imagen Docker `linux/amd64` de la aplicación FastAPI |
| Despliegue del demo | Azure Container Instance | Sirve la aplicación web accesible desde internet |

### Flujo del pipeline

```
[data/raw/ — 405 imágenes, 7 categorías]
        ↓
[Azure Blob Storage — triage-dataset:2]
        ↓
[Azure ML Command Job — cpu-cluster (Standard_DS3_v2)]
    1. Cargar imágenes del dataset desde Blob Storage
    2. Extraer embeddings con DeiT-Tiny (192 dims por imagen)
    3. Split estratificado 70/15/15 (train/val/test)
    4. Entrenar SVM (kernel RBF, C=10) sobre embeddings
    5. Registrar métricas en MLflow (val_macro_f1, val_accuracy)
    6. Guardar classifier.pkl y labels.json como artefactos
        ↓
[Azure ML Model Registry — triage-ti-model:1]
        ↓
[Azure Container Registry — acrtriageti.azurecr.io/triage-ti:latest]
        ↓
[Azure Container Instance — triage-ti-demo.centralus.azurecontainer.io:8000]
```

---

## 1d. Cálculo aproximado de costos

| Servicio | Tier / Configuración | Costo estimado/mes |
|---|---|---|
| Azure ML Workspace | Basic (incluye MLflow) | $0 |
| Azure Blob Storage (dataset) | LRS, 163 MB de dataset | ~$0.01 |
| Azure Storage Account (workspace) | LRS, artefactos y logs del workspace | ~$0.01 |
| Azure ML Compute | Standard_DS3_v2, entrenamiento ~30 min/mes | ~$0.50 |
| Azure ML Model Registry | Incluido en workspace | $0 |
| Azure Key Vault | Standard tier, operaciones básicas | ~$0.03 |
| Azure Application Insights | Hasta 5 GB/mes incluidos gratis | $0 |
| Azure Log Analytics Workspace | Primeros 5 GB/mes gratuitos | $0 |
| Azure Container Registry | Basic SKU | ~$5.00 |
| Azure Container Instance | 2 vCPU, 4 GB RAM, 8 h/día hábil | ~$24.00 |
| **Total estimado** | | **~$30/mes** |

> Para la demo académica se usa ACI bajo demanda (~$0.10/hora). En producción real se recomendaría Azure App Service (B1 ~$13/mes) para mayor estabilidad y menor costo.

---

---

# Punto 2 — Propuesta de Diseño (25%)

---

## 2a. Diagrama de componentes Azure

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                        AZURE — rg-microproyecto3                             │
│                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                  Azure Machine Learning Workspace                     │   │
│  │                          ml-triage-ti                                 │   │
│  │                                                                       │   │
│  │   Pipeline de entrenamiento:                                          │   │
│  │   ┌──────────────┐   ┌──────────────────┐   ┌──────────────────┐    │   │
│  │   │ Blob Storage  │   │   AML Compute    │   │  Model Registry  │    │   │
│  │   │ triage-       │──▶│   cpu-cluster    │──▶│  triage-ti-      │    │   │
│  │   │ dataset:2     │   │   Standard_      │   │  model:1         │    │   │
│  │   │ (405 imgs)    │   │   DS3_v2         │   │  (classifier.pkl)│    │   │
│  │   │               │   │   (min=0, max=2) │   │                  │    │   │
│  │   └──────────────┘   └────────┬─────────┘   └──────────────────┘    │   │
│  │                               │ MLflow Tracking                       │   │
│  │                               │ (val_macro_f1, val_accuracy)          │   │
│  │                                                                       │   │
│  │   Infraestructura del workspace (auto-provisionada por Azure):        │   │
│  │   ┌────────────────┐  ┌──────────────────┐  ┌─────────────────────┐ │   │
│  │   │ Storage Account │  │    Key Vault     │  │ Application Insights │ │   │
│  │   │ (artefactos,    │  │ (credenciales y  │  │ + Log Analytics      │ │   │
│  │   │  logs, estado   │  │  llaves de acceso│  │ (monitoreo y logs)   │ │   │
│  │   │  de jobs)       │  │  del workspace)  │  │                      │ │   │
│  │   └────────────────┘  └──────────────────┘  └─────────────────────┘ │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│  ┌───────────────────────┐      ┌──────────────────────────────────────┐    │
│  │   Container Registry  │      │        Container Instance            │    │
│  │   acrtriageti.azurecr │─────▶│        triage-ti-app                │    │
│  │   triage-ti:latest    │      │        2 vCPU / 4 GB RAM            │    │
│  │   (linux/amd64)       │      │        Puerto 8000                   │    │
│  └───────────────────────┘      └──────────────────┬───────────────────┘    │
│                                                     │                        │
└─────────────────────────────────────────────────────┼────────────────────────┘
                                                      │
                                                      ▼
                                    http://triage-ti-demo.centralus
                                        .azurecontainer.io:8000
                                                      │
                                    ┌─────────────────┴──────────────────┐
                                    │           USUARIO FINAL             │
                                    │  Sube screenshot de incidente TI   │
                                    │  Recibe categoría + equipo sugerido │
                                    └────────────────────────────────────┘
```

---

## 2b. Relación y flujo de trabajo entre componentes

### Flujo de entrenamiento (offline)

```
1. Dataset local (data/raw/ — 405 imágenes, 7 categorías)
        │
        ▼
2. Azure Blob Storage
   └── Almacena imágenes organizadas por categoría
   └── Registrado como Data Asset: triage-dataset:2
        │
        ▼
3. Azure ML Command Job (cpu-cluster)
   └── Monta el dataset desde Blob Storage
   └── Ejecuta scripts/train_aml.py:
       ├── Carga imágenes por categoría
       ├── Extrae embeddings con DeiT-Tiny (192 dims)
       ├── Split 70/15/15 estratificado
       ├── Entrena SVM (kernel RBF, C=10)
       └── Guarda classifier.pkl + labels.json
        │
        ▼
4. Azure ML Model Registry
   └── Versiona el modelo como triage-ti-model:1
   └── Almacena classifier.pkl y labels.json con trazabilidad
        │
        ▼
5. Azure Container Registry
   └── Imagen Docker linux/amd64 con modelo incluido
   └── acrtriageti.azurecr.io/triage-ti:latest
```

### Flujo de inferencia (online)

```
1. Usuario abre navegador
   └── http://triage-ti-demo.centralus.azurecontainer.io:8000
        │
        ▼
2. Azure Container Instance (FastAPI + Uvicorn)
   └── Carga classifier.pkl y labels.json al arrancar
   └── Carga modelo DeiT-Tiny desde caché en la imagen
        │
        ▼
3. Usuario sube imagen (screenshot del incidente)
   └── POST /api/predict (multipart/form-data)
        │
        ▼
4. Pipeline de inferencia
   ├── Validar formato y tamaño (< 8 MB)
   ├── Preprocesar: resize 224x224, normalizar ImageNet
   ├── Extraer embedding con DeiT-Tiny (192 dims, CLS token)
   ├── Predecir con SVM → Top-3 categorías + scores
   └── Si score < 0.40 → retorna "Revisión humana"
        │
        ▼
5. Respuesta JSON al usuario
   └── Categoría, score de confianza, equipo sugerido, timestamp
        │
        ▼
6. Opcional: POST /api/report
   └── Genera PDF descargable con resultado del triage
```

---

## 2c. Descripción de los componentes

### Azure Machine Learning Workspace (`ml-triage-ti`)
Servicio central que orquesta todos los recursos de ML. Proporciona el entorno unificado para gestionar datos, experimentos, modelos y deployments. Integra MLflow para tracking de experimentos sin configuración adicional.

### Azure Blob Storage — Data Asset (`triage-dataset:2`)
Almacena el dataset de 405 imágenes organizadas en 7 carpetas (una por categoría). El Data Asset versiona el puntero al storage, permitiendo reproducibilidad: cualquier job puede referenciar exactamente los datos usados en el experimento.

### Azure ML Compute — AmlCompute (`cpu-cluster`)
Cluster de cómputo elástico configurado con `min_instances=0` y `max_instances=2`. Cuando no hay jobs activos, escala a cero nodos y **no genera costo**. Al recibir un job, aprovisiona automáticamente un nodo `Standard_DS3_v2` (4 vCPU, 14 GB RAM) para ejecutar el entrenamiento.

### Azure ML Command Job (`gray_zoo_4c16815wvn`)
Job de entrenamiento que ejecutó `scripts/train_aml.py` en el compute cluster. Montó el dataset desde Blob Storage, extrajo embeddings con DeiT-Tiny, entrenó el clasificador SVM y registró métricas en MLflow. Estado: **Completed**. Duración: ~30 minutos.

### MLflow (integrado en Azure ML)
Sistema de tracking de experimentos integrado nativamente en Azure ML. Registra automáticamente parámetros del modelo (tipo de clasificador, número de clases), métricas de validación (Macro-F1, accuracy) y artefactos del experimento.

### Azure ML Model Registry (`triage-ti-model:1`)
Repositorio centralizado de modelos entrenados. Almacena `classifier.pkl` y `labels.json` con metadatos de trazabilidad: qué job lo entrenó, con qué datos y en qué fecha. Permite versionar y promover modelos entre ambientes (Development → Staging → Production).

### Azure Container Registry (`acrtriageti.azurecr.io`)
Registro privado de imágenes Docker. Almacena la imagen `triage-ti:latest` compilada para `linux/amd64`, que incluye el código FastAPI, el modelo entrenado y todas las dependencias. La imagen fue construida con `docker buildx` desde Mac Apple Silicon para garantizar compatibilidad con los nodos Linux de Azure.

### Azure Container Instance (`triage-ti-app`)
Servicio de contenedores serverless que ejecuta la imagen Docker sin necesidad de gestionar infraestructura. Configurado con 2 vCPU y 4 GB RAM para soportar la carga del modelo DeiT-Tiny en CPU. Expone el puerto 8000 con IP pública y DNS personalizado. Se paga únicamente por el tiempo de ejecución activo.

### Azure Storage Account (`mitriageti3225473136`)
Cuenta de almacenamiento por defecto del Azure ML Workspace, provisionada automáticamente al crear el workspace. Almacena los artefactos de salida de cada job (modelos, reportes, logs), el estado de los experimentos, snapshots del código y los outputs del Model Registry. Es distinto del Blob Storage donde se sube el dataset: este es la infraestructura interna del workspace.

### Azure Key Vault (`mitriageti5538505589`)
Servicio de gestión de secretos provisionado automáticamente por Azure ML Workspace. Almacena de forma segura las credenciales de acceso al Storage Account, las llaves del Container Registry y los tokens de acceso al workspace. Ningún secreto queda expuesto en texto plano en el código ni en las variables de entorno.

### Azure Application Insights (`mitriageti3891185162`)
Servicio de monitoreo de aplicaciones provisionado automáticamente por el workspace. Registra métricas de rendimiento del servicio, errores HTTP, tiempos de respuesta y telemetría de los jobs de entrenamiento. Permite detectar anomalías y configurar alertas ante fallos del ACI o degradación del modelo.

### Azure Log Analytics Workspace (`mitriageti5199916446`)
Backend de análisis de logs al que se conecta Application Insights. Centraliza todos los logs del pipeline: desde los outputs del job de entrenamiento hasta las solicitudes HTTP del ACI. Permite ejecutar consultas KQL (Kusto Query Language) para analizar patrones de uso, errores y métricas del sistema completo.

---

---

# Punto 3 — Implementación del DEMO (30%)

---

## Demo en producción

La aplicación está desplegada y accesible en Azure:

```
http://triage-ti-demo.centralus.azurecontainer.io:8000
```

### Recursos desplegados

| Recurso | Nombre | Estado |
|---|---|---|
| Resource Group | `rg-microproyecto3` | Activo |
| Azure ML Workspace | `ml-triage-ti` | Activo |
| Azure ML Compute | `cpu-cluster` | Standard_DS3_v2, min=0, max=2 |
| Data Asset | `triage-dataset:2` | 405 imágenes, 163 MB |
| ML Job | `gray_zoo_4c16815wvn` | **Completed** |
| Model Registry | `triage-ti-model:1` | Registrado |
| Storage Account | `mitriageti3225473136` | Artefactos y logs del workspace |
| Key Vault | `mitriageti5538505589` | Secretos y credenciales del workspace |
| Application Insights | `mitriageti3891185162` | Monitoreo activo |
| Log Analytics Workspace | `mitriageti5199916446` | Análisis de logs activo |
| Container Registry | `acrtriageti.azurecr.io` | `triage-ti:latest` (linux/amd64) |
| Container Instance | `triage-ti-app` | Running — puerto 8000 |

### Endpoints disponibles

| Método | Endpoint | Descripción |
|---|---|---|
| `GET` | `/health` | Healthcheck — retorna `{"status": "ok"}` |
| `GET` | `/` | Interfaz web para carga de imágenes |
| `POST` | `/api/predict` | Clasificación Top-3 con score y equipo sugerido |
| `POST` | `/api/report` | Genera reporte PDF descargable |

### Ejemplo de respuesta — `POST /api/predict`

```json
{
  "predictions": [
    {
      "category": "Red / Conectividad",
      "category_key": "red_conectividad",
      "score": 0.87,
      "team": "Equipo Redes"
    },
    {
      "category": "VPN / Remoto",
      "category_key": "vpn_remoto",
      "score": 0.08,
      "team": "Equipo Seguridad/Redes"
    },
    {
      "category": "Acceso / Contraseñas",
      "category_key": "acceso_contrasenas",
      "score": 0.03,
      "team": "Soporte N1 / IAM"
    }
  ],
  "model": {
    "model_id": "facebook/deit-tiny-patch16-224",
    "top_k": 3,
    "min_confidence": 0.40
  },
  "timestamp": "2026-03-23T14:32:10.123456"
}
```

---

## Gestión del ACI (antes y después de la sustentación)

```bash
# Ver estado actual
az container show \
  --resource-group rg-microproyecto3 \
  --name triage-ti-app \
  --query "instanceView.state" -o tsv

# Iniciar antes de la sustentación
az container start \
  --resource-group rg-microproyecto3 \
  --name triage-ti-app

# Detener para no consumir créditos
az container stop \
  --resource-group rg-microproyecto3 \
  --name triage-ti-app

# Ver logs del contenedor
az container logs \
  --resource-group rg-microproyecto3 \
  --name triage-ti-app
```

## Comandos para verificar el pipeline completo en Azure ML

```bash
# Ver el job de entrenamiento completado
az ml job show \
  --name gray_zoo_4c16815wvn \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3

# Ver el modelo registrado
az ml model show \
  --name triage-ti-model \
  --version 1 \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3

# Listar todos los jobs del experimento
az ml job list \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3 \
  --query "[].{name:name, status:status, created:creationContext.createdAt}" \
  -o table
```

---

## Stack tecnológico

| Capa | Tecnología |
|---|---|
| Extractor de features | DeiT-Tiny (`facebook/deit-tiny-patch16-224`) — Vision Transformer, HuggingFace |
| Clasificador | SVM kernel RBF, C=10 — scikit-learn, exportado como `.pkl` |
| API Backend | FastAPI + Uvicorn (ASGI, CPU-only) |
| Frontend | HTML/CSS + Jinja2 templates |
| Contenedor | Docker (`python:3.12-slim`, `linux/amd64`) |
| Entrenamiento cloud | Azure ML Command Job + MLflow tracking |
| Despliegue cloud | Azure Container Registry + Azure Container Instance |
