# Referencia Técnica Azure — Triage de Soporte TI

> Documentación técnica completa: especificaciones de recursos, archivos de configuración, comandos de verificación y gestión.

---

## Índice

1. [Recursos Azure creados](#recursos-azure-creados)
2. [Especificaciones técnicas por recurso](#especificaciones-técnicas-por-recurso)
3. [Archivos de configuración](#archivos-de-configuración)
4. [Comandos de verificación (todo el pipeline)](#comandos-de-verificación)
5. [Comandos de gestión del ACI](#comandos-de-gestión-del-aci)
6. [Comandos para reproducir el despliegue](#comandos-para-reproducir-el-despliegue)

---

## Recursos Azure creados

| Recurso | Tipo | Nombre | Región | Origen |
|---|---|---|---|---|
| Resource Group | `Microsoft.Resources/resourceGroups` | `rg-microproyecto3` | Central US | Manual |
| Azure ML Workspace | `Microsoft.MachineLearningServices/workspaces` | `ml-triage-ti` | Central US | Manual |
| Azure ML Compute | `AmlCompute` | `cpu-cluster` | Central US | Manual |
| ML Data Asset | `uri_folder` | `triage-dataset:2` | — | Manual |
| ML Command Job | `CommandJob` | `gray_zoo_4c16815wvn` | Central US | Manual |
| ML Model | `custom_model` | `triage-ti-model:1` | — | Manual |
| Container Registry | `Microsoft.ContainerRegistry/registries` | `acrtriageti` | Central US | Manual |
| Container Instance | `Microsoft.ContainerInstance/containerGroups` | `triage-ti-app` | Central US | Manual |
| Storage Account | `Microsoft.Storage/storageAccounts` | `mitriageti3225473136` | Central US | Auto (workspace) |
| Key Vault | `Microsoft.KeyVault/vaults` | `mitriageti5538505589` | Central US | Auto (workspace) |
| Application Insights | `Microsoft.Insights/components` | `mitriageti3891185162` | Central US | Auto (workspace) |
| Log Analytics Workspace | `Microsoft.OperationalInsights/workspaces` | `mitriageti5199916446` | Central US | Auto (workspace) |

---

## Especificaciones técnicas por recurso

### Resource Group

```
Nombre:   rg-microproyecto3
Región:   centralus
```

### Azure ML Workspace

```
Nombre:   ml-triage-ti
Región:   centralus
SKU:      Basic
```

### Azure ML Compute — AmlCompute

```
Nombre:            cpu-cluster
Tipo:              AmlCompute
VM Size:           Standard_DS3_v2
  └─ vCPU:         4
  └─ RAM:          14 GB
  └─ Disco temp:   28 GB SSD
min_instances:     0  (escala a cero cuando no hay jobs)
max_instances:     2
idle_time_before_scale_down: 120 segundos
OS:                Linux
```

### Azure ML Data Asset

```
Nombre:    triage-dataset
Versión:   2
Tipo:      uri_folder
Imágenes:  405
Categorías: 7
  - acceso_contrasenas
  - aplicacion_errores
  - correo_office365
  - hardware_equipo
  - impresion_perifericos
  - red_conectividad
  - vpn_remoto
Tamaño:    ~163 MB
```

### Azure ML Command Job (entrenamiento)

```
Job name:          gray_zoo_4c16815wvn
Display name:      triage-ti-training
Experiment:        triage-soporte-ti
Estado:            Completed
Compute:           cpu-cluster (Standard_DS3_v2)
Duración:          ~30 minutos
Entorno base:      mcr.microsoft.com/azureml/openmpi4.1.0-ubuntu22.04

Dependencias instaladas en el job:
  numpy<2.0
  torch==2.2.2
  torchvision==0.17.2
  transformers==4.40.0
  scikit-learn
  pillow
  joblib
  mlflow
  azureml-mlflow

Script ejecutado:  scripts/train_aml.py
  --data-path    ${{inputs.dataset}}
  --output-path  ${{outputs.model}}

Métricas registradas (MLflow):
  val_macro_f1   → registrado
  val_accuracy   → registrado
  classifier     → svm_rbf_c10
  train_samples  → registrado
  n_classes      → 7

Artefactos de salida:
  classifier.pkl   (pipeline: StandardScaler + SVC)
  labels.json      (lista de 7 categorías)
  val_report.txt   (classification_report de validación)
```

### Azure ML Model Registry

```
Nombre:    triage-ti-model
Versión:   1
Tipo:      custom_model
Artefactos:
  - classifier.pkl
  - labels.json
  - val_report.txt
Job origen: gray_zoo_4c16815wvn
```

### Azure Container Registry

```
Nombre:    acrtriageti
Login server: acrtriageti.azurecr.io
SKU:       Basic
Imagen:    triage-ti:latest
Plataforma: linux/amd64  (compilado con docker buildx desde Mac Apple Silicon)
```

### Azure Storage Account (workspace)

```
Nombre:    mitriageti3225473136
Tipo:      Microsoft.Storage/storageAccounts
Origen:    Auto-provisionado por Azure ML Workspace
Función:   Almacena artefactos de jobs, snapshots de código,
           outputs del Model Registry y logs internos del workspace
SKU:       Standard LRS
```

### Azure Key Vault (workspace)

```
Nombre:    mitriageti5538505589
Tipo:      Microsoft.KeyVault/vaults
Origen:    Auto-provisionado por Azure ML Workspace
Función:   Gestiona de forma segura:
           - Credenciales de acceso al Storage Account
           - Llaves del Container Registry
           - Tokens de acceso al workspace
SKU:       Standard
```

### Azure Application Insights (workspace)

```
Nombre:    mitriageti3891185162
Tipo:      Microsoft.Insights/components
Origen:    Auto-provisionado por Azure ML Workspace
Función:   Monitoreo de telemetría:
           - Métricas de rendimiento de jobs
           - Errores HTTP del servicio ACI
           - Tiempos de respuesta y disponibilidad
           - Alertas ante fallos del pipeline
Backend:   Log Analytics Workspace mitriageti5199916446
```

### Azure Log Analytics Workspace

```
Nombre:    mitriageti5199916446
Tipo:      Microsoft.OperationalInsights/workspaces
Origen:    Auto-provisionado por Azure ML Workspace
Función:   Backend de análisis de logs:
           - Centraliza logs de Application Insights
           - Logs de ejecución del ACI
           - Permite consultas KQL sobre todo el pipeline
Tier:      PerGB2018 (pay-per-use, primeros 5 GB gratis)
```

### Azure Container Instance

```
Nombre:          triage-ti-app
Resource Group:  rg-microproyecto3
Región:          centralus
Imagen:          acrtriageti.azurecr.io/triage-ti:latest
CPU:             2 vCPU
RAM:             4 GB
OS:              Linux
Puerto:          8000 (TCP)
DNS Label:       triage-ti-demo
FQDN:            triage-ti-demo.centralus.azurecontainer.io
URL pública:     http://triage-ti-demo.centralus.azurecontainer.io:8000
```

---

## Archivos de configuración

### `azure-ml/train-job.yaml` — definición del job de entrenamiento

```yaml
$schema: https://azuremlschemas.azureedge.net/latest/commandJob.schema.json

display_name: triage-ti-training
description: Entrenamiento clasificador de triage TI con DeiT-Tiny + SVM

compute: azureml:cpu-cluster

code: ..

environment:
  image: mcr.microsoft.com/azureml/openmpi4.1.0-ubuntu22.04

command: >-
  pip install "numpy<2.0" torch==2.2.2 torchvision==0.17.2 transformers==4.40.0
  scikit-learn pillow joblib mlflow azureml-mlflow &&
  python scripts/train_aml.py
  --data-path ${{inputs.dataset}}
  --output-path ${{outputs.model}}

inputs:
  dataset:
    type: uri_folder
    path: azureml:triage-dataset:2

outputs:
  model:
    type: uri_folder
    mode: rw_mount

experiment_name: triage-soporte-ti
```

### `Dockerfile` — imagen de la aplicación web

```dockerfile
FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# numpy<2.0 DEBE instalarse antes que torch para evitar conflicto de ABI
RUN pip install --no-cache-dir "numpy<2.0"

RUN pip install --no-cache-dir \
    torch==2.2.2 torchvision==0.17.2 \
    transformers==4.40.0 \
    "fastapi==0.110.0" "uvicorn==0.29.0" python-multipart \
    "jinja2==3.1.3" pillow scikit-learn joblib \
    reportlab \
    grpcio grpcio-tools protobuf

COPY src/ src/
COPY models/ models/

ENV PYTHONPATH=/app

EXPOSE 8000

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### `scripts/train_aml.py` — script de entrenamiento (resumen)

```
Modelo extractor:  facebook/deit-tiny-patch16-224 (DeiTModel, HuggingFace)
Embedding:         CLS token — outputs.last_hidden_state[:, 0, :] — 192 dimensiones
Preprocesado:      Resize(256) → CenterCrop(224) → ToTensor → Normalize(ImageNet)
Clasificador:      Pipeline([StandardScaler, SVC(kernel='rbf', C=10, gamma='scale', probability=True)])
Split:             70% train / 15% val / 15% test (estratificado, random_state=42)
Salida:            classifier.pkl, labels.json, val_report.txt
Tracking:          mlflow.log_metric / log_param (integrado con Azure ML)
```

---

## Comandos de verificación

Todos los comandos asumen que tienes `az` y `az ml` instalados y sesión activa (`az login`).

### Estado general del resource group

```bash
az group show \
  --name rg-microproyecto3 \
  --query "{nombre:name, estado:properties.provisioningState, region:location}" \
  -o table
```

### Listar todos los recursos del proyecto

```bash
az resource list \
  --resource-group rg-microproyecto3 \
  --query "[].{tipo:type, nombre:name, estado:properties.provisioningState}" \
  -o table
```

### Azure ML Workspace

```bash
az ml workspace show \
  --name ml-triage-ti \
  --resource-group rg-microproyecto3 \
  --query "{nombre:name, region:location, estado:provisioningState}" \
  -o table
```

### Compute cluster

```bash
az ml compute show \
  --name cpu-cluster \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3
```

### Data Asset (dataset)

```bash
# Ver versión 2 del dataset
az ml data show \
  --name triage-dataset \
  --version 2 \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3

# Listar todas las versiones
az ml data list \
  --name triage-dataset \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3 \
  -o table
```

### Job de entrenamiento

```bash
# Ver estado del job completado
az ml job show \
  --name gray_zoo_4c16815wvn \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3 \
  --query "{nombre:name, estado:status, duracion:properties.endTimeUtc}" \
  -o table

# Ver métricas registradas en MLflow
az ml job show \
  --name gray_zoo_4c16815wvn \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3 \
  --query "properties.metrics"

# Listar todos los jobs del experimento
az ml job list \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3 \
  --query "[].{nombre:name, estado:status, experimento:experimentName}" \
  -o table
```

### Modelo registrado

```bash
# Ver modelo versión 1
az ml model show \
  --name triage-ti-model \
  --version 1 \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3

# Listar versiones del modelo
az ml model list \
  --name triage-ti-model \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3 \
  -o table
```

### Storage Account, Key Vault, Application Insights y Log Analytics

```bash
# Ver el Storage Account del workspace
az storage account show \
  --name mitriageti3225473136 \
  --resource-group rg-microproyecto3 \
  --query "{nombre:name, estado:provisioningState, sku:sku.name}" \
  -o table

# Ver el Key Vault del workspace
az keyvault show \
  --name mitriageti5538505589 \
  --resource-group rg-microproyecto3 \
  --query "{nombre:name, estado:properties.provisioningState, sku:properties.sku.name}" \
  -o table

# Ver Application Insights
az monitor app-insights component show \
  --app mitriageti3891185162 \
  --resource-group rg-microproyecto3 \
  --query "{nombre:name, estado:provisioningState, tipo:applicationType}" \
  -o table

# Ver Log Analytics Workspace
az monitor log-analytics workspace show \
  --workspace-name mitriageti5199916446 \
  --resource-group rg-microproyecto3 \
  --query "{nombre:name, estado:provisioningState, sku:sku.name}" \
  -o table
```

### Container Registry

```bash
# Ver información del ACR
az acr show \
  --name acrtriageti \
  --resource-group rg-microproyecto3 \
  --query "{nombre:name, loginServer:loginServer, sku:sku.name}" \
  -o table

# Listar imágenes en el ACR
az acr repository list \
  --name acrtriageti \
  -o table

# Ver tags de la imagen triage-ti
az acr repository show-tags \
  --name acrtriageti \
  --repository triage-ti \
  -o table
```

### Container Instance

```bash
# Estado completo del ACI
az container show \
  --resource-group rg-microproyecto3 \
  --name triage-ti-app

# Solo el estado de ejecución
az container show \
  --resource-group rg-microproyecto3 \
  --name triage-ti-app \
  --query "instanceView.state" -o tsv

# IP pública y FQDN
az container show \
  --resource-group rg-microproyecto3 \
  --name triage-ti-app \
  --query "{ip:ipAddress.ip, fqdn:ipAddress.fqdn, estado:instanceView.state}" \
  -o table

# Ver logs del contenedor
az container logs \
  --resource-group rg-microproyecto3 \
  --name triage-ti-app

# Eventos recientes (útil para diagnosticar fallos)
az container show \
  --resource-group rg-microproyecto3 \
  --name triage-ti-app \
  --query "containers[0].instanceView.events" \
  -o table
```

### Verificar que la app responde

```bash
# Healthcheck
curl http://triage-ti-demo.centralus.azurecontainer.io:8000/health

# Clasificar una imagen desde terminal
curl -X POST \
  http://triage-ti-demo.centralus.azurecontainer.io:8000/api/predict \
  -F "file=@/ruta/a/imagen.png"
```

---

## Comandos de gestión del ACI

```bash
# Iniciar el contenedor (antes de la sustentación)
az container start \
  --resource-group rg-microproyecto3 \
  --name triage-ti-app

# Detener el contenedor (para no consumir créditos)
az container stop \
  --resource-group rg-microproyecto3 \
  --name triage-ti-app

# Reiniciar el contenedor
az container restart \
  --resource-group rg-microproyecto3 \
  --name triage-ti-app
```

---

## Comandos para reproducir el despliegue

Si se necesita recrear todo desde cero, en este orden:

### 1 — Login y configurar defaults

```bash
az login
az account set --subscription <subscription-id>
az configure --defaults group=rg-microproyecto3 workspace=ml-triage-ti
```

### 2 — Crear Resource Group

```bash
az group create \
  --name rg-microproyecto3 \
  --location centralus
```

### 3 — Crear Azure ML Workspace

```bash
az ml workspace create \
  --name ml-triage-ti \
  --resource-group rg-microproyecto3 \
  --location centralus
```

### 4 — Crear Compute Cluster

```bash
az ml compute create \
  --name cpu-cluster \
  --type AmlCompute \
  --size Standard_DS3_v2 \
  --min-instances 0 \
  --max-instances 2 \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3
```

### 5 — Subir el dataset

```bash
# Crear data asset desde carpeta local
az ml data create \
  --name triage-dataset \
  --version 2 \
  --type uri_folder \
  --path data/raw/ \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3
```

### 6 — Lanzar el job de entrenamiento

```bash
az ml job create \
  --file azure-ml/train-job.yaml \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3 \
  --stream
```

### 7 — Registrar el modelo entrenado

```bash
# Obtener el nombre del job primero
JOB_NAME=$(az ml job list \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3 \
  --query "[0].name" -o tsv)

az ml model create \
  --name triage-ti-model \
  --version 1 \
  --type custom_model \
  --path azureml://jobs/$JOB_NAME/outputs/model \
  --workspace-name ml-triage-ti \
  --resource-group rg-microproyecto3
```

### 8 — Crear Container Registry

```bash
az acr create \
  --name acrtriageti \
  --resource-group rg-microproyecto3 \
  --sku Basic \
  --location centralus
```

### 9 — Construir y subir imagen Docker

```bash
# Login al ACR
az acr login --name acrtriageti

# Build para linux/amd64 (obligatorio desde Mac Apple Silicon)
docker buildx build \
  --platform linux/amd64 \
  -t acrtriageti.azurecr.io/triage-ti:latest \
  --push \
  .
```

### 10 — Desplegar en Azure Container Instance

```bash
# Obtener credenciales del ACR
ACR_PASS=$(az acr credential show --name acrtriageti --query "passwords[0].value" -o tsv)

az container create \
  --resource-group rg-microproyecto3 \
  --name triage-ti-app \
  --image acrtriageti.azurecr.io/triage-ti:latest \
  --registry-login-server acrtriageti.azurecr.io \
  --registry-username acrtriageti \
  --registry-password "$ACR_PASS" \
  --cpu 2 \
  --memory 4 \
  --ports 8000 \
  --os-type Linux \
  --dns-name-label triage-ti-demo \
  --location centralus
```

---

## Notas técnicas importantes

| Problema encontrado | Causa | Solución aplicada |
|---|---|---|
| `Unable to create tensor` en el job | `AutoFeatureExtractor` deprecado en transformers 4.40 para DeiT | Cambiar a `DeiTModel` + `torchvision.transforms` manual con `pixel_values` |
| `Numpy is not available` | Torch 2.2.2 compilado con numpy 1.x, Azure instala numpy 2.x por defecto | Instalar `"numpy<2.0"` **antes** que torch en el job y en el Dockerfile |
| MLflow API 404 en `log_model` | `mlflow.sklearn.log_model()` usa API MLflow 3.x no soportada por Azure ML | Eliminar `log_model()`, solo usar `log_metric` y `log_param` |
| Imagen Docker no corre en ACI | Mac Apple Silicon genera imagen `arm64`, ACI requiere `linux/amd64` | Compilar con `docker buildx build --platform linux/amd64` |
| `TypeError: unhashable type: 'dict'` en Jinja2 | Incompatibilidad Jinja2 latest con FastAPI 0.110 | Fijar `"jinja2==3.1.3"` y `"fastapi==0.110.0"` en el Dockerfile |
| `InvalidOsType` al crear ACI | Falta flag `--os-type Linux` en el comando `az container create` | Agregar `--os-type Linux` |
