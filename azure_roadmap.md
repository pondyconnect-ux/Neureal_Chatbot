# Enterprise Chatbot: Azure Deployment Guide & Roadmap

This document serves as a guide for engineering teams to transition the Streamlit OpenAI chatbot from a local prototype to a secure, enterprise-grade deployment on Microsoft Azure.

---

## 1. Reference Architecture

The diagram below illustrates the target enterprise architecture on Azure, emphasizing security, access control, and observability.

```mermaid
graph TD
    User([User / Employee]) -->|HTTPS / Port 443| AppService[Azure App Service<br>Linux Web App - Streamlit]
    AppService -->|Managed Identity| KeyVault[Azure Key Vault<br>Stores API Keys & Endpoints]
    AppService -->|Private Endpoint| AzureOpenAI[Azure OpenAI Service<br>Enterprise GPT Models]
    AppService -->|OpenID Connect| EntraID[Azure Entra ID<br>User Authentication / SSO]
    AppService -->|Instrumentation Key| AppInsights[Application Insights<br>Telemetry & Logs]
    
    subgraph Virtual Network (VNet)
        AppService
        AzureOpenAI
        KeyVault
    end
```

---

## 2. Key Azure Services Breakdown

To build a professional, secure, and production-ready system, the following Azure services are recommended:

| Service | Role in Architecture | Key Enterprise Benefits |
| :--- | :--- | :--- |
| **Azure OpenAI Service** | Cognitive AI backend. | Enterprise-grade security, regional data compliance, zero training on customer prompts, customized content filtering. |
| **Azure App Service (Linux)** | Hosts the Python Streamlit web container. | Managed hosting, auto-scaling, built-in SSL/TLS termination, integration with Azure VNets. |
| **Azure Container Registry (ACR)** | Private repository for the app's Docker images. | Secure container storage, integration with CI/CD pipelines, vulnerability scanning. |
| **Azure Key Vault** | Secure configuration and secret management. | Eliminates hardcoded credentials; credentials can be fetched at runtime using passwordless authentication. |
| **Azure Entra ID (Active Directory)** | Identity provider for user access control. | Single Sign-On (SSO) for employees, conditional access policies, Role-Based Access Control (RBAC). |
| **Azure Monitor & App Insights** | Application Performance Monitoring (APM). | Tracks bot latency, request counts, error rates, and custom metrics (e.g. prompt token counts). |

---

## 3. Step-by-Step Deployment Roadmap

### Phase 1: Resource Provisioning & Credentials
1. **Azure OpenAI Setup**:
   - Create an Azure OpenAI resource in your region (e.g., East US or Sweden Central).
   - In Azure AI Studio, deploy a model (recommended: `gpt-4o-mini` or `gpt-4o`). Define the **Deployment Name** (used as `model` in your API requests).
2. **Azure Key Vault Setup**:
   - Create a Key Vault instance.
   - Add secrets: `openai-api-key`, `azure-openai-endpoint`, and `azure-openai-deployment`.
3. **Azure App Service**:
   - Provision a Linux Web App (Basic B1 plan or Premium V3 plan depending on traffic requirements).

---

### Phase 2: Containerization (Dockerfile)
To ensure consistent execution in Azure App Service, containerize the Streamlit app. Below is a production-ready, multi-stage **Dockerfile** that minimizes image size and runs as a non-root user for security.

Save this as `Dockerfile` in the root of your project:

```dockerfile
# ================================================
# Stage 1: Build dependencies
# ================================================
FROM python:3.11-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# ================================================
# Stage 2: Final lightweight image
# ================================================
FROM python:3.11-slim AS runner

WORKDIR /app

# Copy installed dependencies from builder
COPY --from=builder /root/.local /root/.local
COPY . /app

ENV PATH=/root/.local/bin:$PATH
ENV PYTHONUNBUFFERED=1

# Expose Streamlit's default port
EXPOSE 8501

# Create a non-privileged user and switch to it for security hardening
RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

# Healthcheck to ensure the container is running properly
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl --fail http://localhost:8501/_stcore/health || exit 1

ENTRYPOINT ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

---

### Phase 3: CI/CD Pipeline (GitHub Actions)
Automate building and deploying your container using GitHub Actions. 

Save this workflow as `.github/workflows/azure-deploy.yml`:

```yaml
name: Deploy Streamlit Chatbot to Azure

on:
  push:
    branches:
      - main

env:
  AZURE_CONTAINER_REGISTRY: 'myregistry' # Replace with your ACR name
  CONTAINER_NAME: 'chatbot-app'
  AZURE_WEBAPP_NAME: 'neurealm-chatbot'  # Replace with your App Service name

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Code
        uses: actions/checkout@v3

      - name: Log in to Azure
        uses: azure/login@v1
        with:
          creds: ${{ secrets.AZURE_CREDENTIALS }}

      - name: Log in to Azure Container Registry
        run: |
          az acr login --name ${{ env.AZURE_CONTAINER_REGISTRY }}

      - name: Build and Push Docker Image
        run: |
          docker build -t ${{ env.AZURE_CONTAINER_REGISTRY }}.azurecr.io/${{ env.CONTAINER_NAME }}:${{ github.sha }} .
          docker tag ${{ env.AZURE_CONTAINER_REGISTRY }}.azurecr.io/${{ env.CONTAINER_NAME }}:${{ github.sha }} ${{ env.AZURE_CONTAINER_REGISTRY }}.azurecr.io/${{ env.CONTAINER_NAME }}:latest
          docker push ${{ env.AZURE_CONTAINER_REGISTRY }}.azurecr.io/${{ env.CONTAINER_NAME }}:${{ github.sha }}
          docker push ${{ env.AZURE_CONTAINER_REGISTRY }}.azurecr.io/${{ env.CONTAINER_NAME }}:latest

      - name: Deploy to Azure Web App for Containers
        uses: azure/webapps-deploy@v2
        with:
          app-name: ${{ env.AZURE_WEBAPP_NAME }}
          images: '${{ env.AZURE_CONTAINER_REGISTRY }}.azurecr.io/${{ env.CONTAINER_NAME }}:latest'
```

---

### Phase 4: Enterprise Security Hardening

To make this chatbot fully enterprise-compliant:

1. **Authentication & SSO (Azure Entra ID)**:
   - In the Azure App Service portal, navigate to **Authentication** (under Settings) and click **Add Identity Provider**.
   - Select **Microsoft (Azure Entra ID)** and configure the application to require authentication.
   - **Code Integration**: The application code dynamically reads the `X-Ms-Client-Principal-Name` request header sent by Azure Easy Auth and displays the user's email in the sidebar as an **Authenticated User** badge.

2. **Managed Identity & Azure Key Vault**:
   - Turn on **System-Assigned Managed Identity** for your App Service.
   - In your Key Vault's Access Policies or Azure RBAC, grant the App Service's principal permission to read secrets (specifically the **Key Vault Secrets User** role).
   - In your App Service's **Configuration / Environment Variables**, add:
     - `AZURE_KEYVAULT_URL`: `https://<your-keyvault-name>.vault.azure.net/`
   - **Supported Secret Names in Key Vault**:
     - `gemini-api-key` (Maps to Google Gemini Key)
     - `openai-api-key` (Maps to standard OpenAI API Key)
     - `azure-openai-api-key` (Maps to Azure OpenAI API Key)
     - `azure-openai-endpoint` (Maps to Azure OpenAI endpoint URL)
     - `azure-openai-deployment` (Maps to model Deployment Name)
     - `azure-openai-api-version` (Maps to Azure OpenAI API version)
   - **Code Integration**: When `AZURE_KEYVAULT_URL` is set, `app.py` automatically authenticates using `DefaultAzureCredential` (Managed Identity in production, or local developer credentials during local testing), retrieves all keys once at startup, and caches them in the Streamlit session state to eliminate page-reload latencies.

3. **Azure Monitor & Application Insights**:
   - Create an Application Insights resource.
   - In your App Service's environment variables, configure:
     - `APPLICATIONINSIGHTS_CONNECTION_STRING`: `<your-connection-string>`
   - **Code Integration**: If this connection string is present, the app initializes the OpenTelemetry exporter (`azure-monitor-opentelemetry`), forwarding logging, errors, and interaction traces automatically to Azure Log Analytics.

4. **Network Isolation (Virtual Network Integration)**:
   - Configure **VNet Integration** on the App Service.
   - Configure **Private Endpoints** on Azure OpenAI and Azure Key Vault so they do not expose public endpoints to the internet.
   - This ensures all traffic and API requests stay strictly within your private Azure Virtual Network (VNet).
