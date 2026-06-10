# Neurealm Enterprise Chatbot: Azure Architecture & Live Demo Guide

This document explains the cloud architecture of the secure, enterprise-grade Neurealm Chatbot deployed on **Microsoft Azure**, the rationale behind each service choice, and the engineering details of the live demo.

---

## 1. Target Reference Architecture

Below is the secure enterprise target architecture. All services are isolated inside a private **Azure Virtual Network (VNet)**, communicating passwordlessly using **Managed Identity**.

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

## 2. Key Azure Services Breakdown (The "Why")

We selected these specific services to fulfill core enterprise compliance, security, and scalability requirements:

| Azure Service | Role in Architecture | Technical Rationale & Enterprise Benefits |
| :--- | :--- | :--- |
| **Azure App Service (Linux)** | Web Hosting Platform | **PaaS Efficiency**: Hosting the Python Streamlit code natively requires no VM management, supports automatic scale-out/scale-in, handles SSL termination automatically, and integrates seamlessly with VNets. |
| **Azure Key Vault** | Secrets & Credentials Vault | **Zero Hardcoded Secrets**: Compliance standard. Storing OpenAI and Gemini API keys securely outside the codebase. Eliminates the risk of keys leaking into source code control. |
| **Azure Managed Identity** | Passwordless Service Authentication | **Identity-based Access**: Rather than using a password or connection string to access Key Vault, the App Service gets a secure OAuth token automatically from the Azure metadata service. If the app is compromised, there are no static passwords to steal. |
| **Azure Entra ID (SSO)** | Identity Provider & Auth | **Access Control**: Authenticates employees before they access the chatbot interface. Easy Auth (OIDC) automatically passes the user profile headers directly to Streamlit, which displays the user's active session. |
| **Azure Monitor & App Insights** | Observability & Telemetry | **LLM Usage Auditing**: Instruments the application with OpenTelemetry to track response latencies, model consumption metrics (token counts), error rates, and custom chat telemetry. |

---

## 3. The Quota & Region Pivot (Engineering Decision)

> [!TIP]
> **Key Presentation Talking Point:** During local testing, we encountered standard subscription limits: a `MissingSubscriptionRegistration` for Key Vault, and an `Operation cannot be completed without additional quota` error (indicating a `0 VM cores` limit on B1 container instances in `eastus`).
> 
> **Resolution**: 
> 1. Registered the `Microsoft.KeyVault` resource provider via Azure CLI.
> 2. Switched from container-based hosting to **native Python deployment** which supports the **Free (F1) App Service plan**.
> 3. Deployed the resources to **West Europe** where the subscription VM core limits were enabled.
> 4. This resolved all quota blockers without requiring credit card upgrades, provisioning a live, secure cloud demo at zero cost.

---

## 4. Live Cloud Deployment Details

*   **Live Web App URL**: [webapp-neurealm-weur.azurewebsites.net](https://webapp-neurealm-weur.azurewebsites.net)
*   **Resource Group**: `rg-neurealm-weur`
*   **Key Vault Name**: `kv-neurealm-weur`
*   **Key Vault URI**: `https://kv-neurealm-weur.vault.azure.net/`
*   **App Service Plan**: `plan-neurealm-weur` (Free F1 Linux Plan)
*   **Managed Identity Principal ID**: `7ac2d8c5-73bb-44eb-956f-018a3e412673`

---

## 5. Interactive Demo Features (Built-in Tab)

We developed a dedicated **☁️ Azure Demo & Architecture** tab directly inside the chatbot to simulate and demonstrate cloud operations:

1. **Entra ID SSO Simulator**: Inject a mock corporate email header to demonstrate how the app automatically reads the Easy Auth `x-ms-client-principal-name` header, updates the UI, and logs user-specific sessions.
2. **Key Vault Fetch Simulator**: Prints real-time monospaced logging output showing how `DefaultAzureCredential` requests token credentials from the IMDS metadata endpoint (`http://169.254.169.254`) to fetch secrets without passwords.
3. **Application Insights OpenTelemetry Emitter**: Simulates generating custom OpenTelemetry spans and token usage metrics, batching them, and posting them to the telemetry ingestion endpoint.

---

## 6. How to Add API Keys to Start Chatting

To connect the live cloud app to OpenAI/Gemini engines, add your API keys directly into your secure Azure Key Vault:

### Option A: Azure CLI Command
```bash
# Authenticate
az login --tenant 745bc6ac-dc16-4a5c-897d-2f45427c638b

# Add Google Gemini API Key
az keyvault secret set --vault-name "kv-neurealm-weur" --name "gemini-api-key" --value "YOUR_GEMINI_KEY"

# Add OpenAI API Key
az keyvault secret set --vault-name "kv-neurealm-weur" --name "openai-api-key" --value "YOUR_OPENAI_KEY"

# Restart the Web App to load changes immediately
az webapp restart --name webapp-neurealm-weur --resource-group rg-neurealm-weur
```

### Option B: Azure Portal UI
1. Go to [Azure Portal Key Vaults](https://portal.azure.com/#view/HubsExtension/BrowseResource/resourceType/Microsoft.KeyVault%2Fvaults).
2. Open **`kv-neurealm-weur`**.
3. Select **Secrets** under Objects in the left panel, click **Generate/Import**, and add your secrets (`gemini-api-key`, `openai-api-key`, etc.).
4. Go to App Service `webapp-neurealm-weur` and click **Restart**.
