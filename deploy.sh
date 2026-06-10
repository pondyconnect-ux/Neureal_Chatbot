#!/usr/bin/env bash

# ==============================================================================
# Enterprise Chatbot - Azure Provisioning & Deployment Script (Native Python F1)
# ==============================================================================
# This script automates resource provisioning, native Python zip deployment, 
# and Managed Identity configuration for Key Vault access on the Free F1 tier.
# ==============================================================================

set -euo pipefail

# --- Color Definitions ---
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}===================================================================${NC}"
echo -e "${BLUE}     Enterprise Chatbot: Azure Native Python Deployer (Free F1)     ${NC}"
echo -e "${BLUE}===================================================================${NC}"

# --- Check Prerequisites ---
if ! command -v az &> /dev/null; then
    echo -e "${RED}Error: Azure CLI ('az') is not installed.${NC}"
    echo -e "Please install it first: brew install azure-cli (macOS) or visit https://aka.ms/installazurecli"
    exit 1
fi

if ! command -v zip &> /dev/null; then
    echo -e "${RED}Error: 'zip' utility is not installed.${NC}"
    exit 1
fi

# Confirm Login Status
echo -e "${BLUE}[1/7] Verifying Azure Login State...${NC}"
if ! az account show &> /dev/null; then
    echo -e "${YELLOW}You are not logged into Azure CLI. Launching login console...${NC}"
    az login
fi

# --- Configure Deployment Variables ---
SUBSCRIPTION_NAME=$(az account show --query name --output tsv)
echo -e "Active Subscription: ${GREEN}${SUBSCRIPTION_NAME}${NC}"

RANDOM_SUFFIX=$(LC_ALL=C tr -dc 'a-z0-9' < /dev/urandom | head -c 5 || echo "app")

# User custom inputs or defaults
read -p "Enter Resource Group Name [rg-neurealm-chatbot]: " RG_NAME
RG_NAME=${RG_NAME:-"rg-neurealm-chatbot"}

read -p "Enter Azure Region/Location [eastus]: " REGION
REGION=${REGION:-"eastus"}

read -p "Enter Azure Key Vault Name [kv-neurealm-$RANDOM_SUFFIX]: " KV_NAME
KV_NAME=${KV_NAME:-"kv-neurealm-$RANDOM_SUFFIX"}

read -p "Enter App Service Plan Name [plan-neurealm-chatbot]: " PLAN_NAME
PLAN_NAME=${PLAN_NAME:-"plan-neurealm-chatbot"}

read -p "Enter Web App Name [webapp-neurealm-$RANDOM_SUFFIX]: " WEBAPP_NAME
WEBAPP_NAME=${WEBAPP_NAME:-"webapp-neurealm-$RANDOM_SUFFIX"}

echo -e "\n${YELLOW}=== Deployment Overview ===${NC}"
echo -e "Resource Group:  ${GREEN}${RG_NAME}${NC}"
echo -e "Azure Region:    ${GREEN}${REGION}${NC}"
echo -e "Key Vault:       ${GREEN}${KV_NAME}${NC}"
echo -e "App Service Plan:${GREEN}${PLAN_NAME}${NC}"
echo -e "Web App Name:    ${GREEN}${WEBAPP_NAME}${NC}"
echo -e "Deployment Mode: ${GREEN}Native Python 3.12 (Free F1 SKU)${NC}"
echo -e "===========================\n"

read -p "Do you want to proceed with provisioning? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}Deployment cancelled by user.${NC}"
    exit 0
fi

# --- 1. Create Resource Group ---
echo -e "\n${BLUE}[2/7] Creating Resource Group: ${RG_NAME}...${NC}"
az group create --name "$RG_NAME" --location "$REGION" --output table

# --- 2. Create Key Vault ---
echo -e "\n${BLUE}[3/7] Provisioning Azure Key Vault: ${KV_NAME}...${NC}"
az keyvault create --name "$KV_NAME" --resource-group "$RG_NAME" --location "$REGION" --enable-rbac-authorization false --output table

# Get Key Vault URI
KV_URI=$(az keyvault show --name "$KV_NAME" --query properties.vaultUri --output tsv)

# --- 3. Create App Service Plan (Linux Free F1) ---
echo -e "\n${BLUE}[4/7] Creating App Service Plan (Linux/F1 Free): ${PLAN_NAME}...${NC}"
az appservice plan create --name "$PLAN_NAME" --resource-group "$RG_NAME" --location "$REGION" --is-linux --sku F1 --output table

# --- 4. Create Web App (Native Python 3.12) ---
echo -e "\n${BLUE}[5/7] Provisioning Linux Web App (Python 3.12): ${WEBAPP_NAME}...${NC}"
az webapp create \
  --resource-group "$RG_NAME" \
  --plan "$PLAN_NAME" \
  --name "$WEBAPP_NAME" \
  --runtime "PYTHON:3.12" \
  --output table

# Configure Application Environment Settings & Startup Command
echo -e "\nConfiguring Web App environment settings and custom startup command..."
az webapp config appsettings set \
  --resource-group "$RG_NAME" \
  --name "$WEBAPP_NAME" \
  --settings \
    SCM_DO_BUILD_DURING_DEPLOYMENT=true \
    AZURE_KEYVAULT_URL="$KV_URI" \
    PYTHONUNBUFFERED=1

# Set custom startup command for Streamlit
az webapp config set \
  --resource-group "$RG_NAME" \
  --name "$WEBAPP_NAME" \
  --startup-file "python -m streamlit run app.py --server.port 8000 --server.address 0.0.0.0"

# --- 5. Set Up Managed Identity & Key Vault Policy ---
echo -e "\n${BLUE}[6/7] Enabling System-Assigned Managed Identity & Key Vault Policies...${NC}"
WEBAPP_IDENTITY=$(az webapp identity assign --name "$WEBAPP_NAME" --resource-group "$RG_NAME" --query principalId --output tsv)

echo -e "Web App Managed Identity Principal ID: ${GREEN}${WEBAPP_IDENTITY}${NC}"

# Assign Key Vault permissions to the Web App's Managed Identity
echo -e "Granting Web App permissions to read secrets from Key Vault..."
az keyvault set-policy \
  --name "$KV_NAME" \
  --object-id "$WEBAPP_IDENTITY" \
  --secret-permissions get list

# --- 6. Pack Code & Deploy Zip ---
echo -e "\n${BLUE}[7/7] Zipping project code (excluding venv, git, and local cache)...${NC}"
zip -FS -r app.zip . -x "venv/*" -x ".git/*" -x ".gemini/*" -x "__pycache__/*" -x "*.pyc" -x "app.zip"

echo -e "\nUploading and deploying zip package to Web App..."
echo -e "${YELLOW}(Azure will compile your requirements.txt inside the cloud. This may take a minute...)${NC}"
az webapp deploy --resource-group "$RG_NAME" --name "$WEBAPP_NAME" --src-path app.zip --type zip

# Clean up zip file
rm -f app.zip

# --- Summary Output ---
echo -e "\n${GREEN}===================================================================${NC}"
echo -e "${GREEN}             Deployment Completed Successfully!                     ${NC}"
echo -e "${GREEN}===================================================================${NC}"
echo -e "Web App URL:    ${BLUE}https://${WEBAPP_NAME}.azurewebsites.net${NC}"
echo -e "Key Vault Name: ${BLUE}${KV_NAME}${NC}"
echo -e "Key Vault URI:  ${BLUE}${KV_URI}${NC}"
echo -e "===================================================================\n"

echo -e "${YELLOW}Next Steps:${NC}"
echo -e "1. Open Key Vault (${KV_NAME}) in the Azure Portal or use Azure CLI to add your secrets:"
echo -e "   - ${GREEN}openai-api-key${NC}      (Your OpenAI API Key)"
echo -e "   - ${GREEN}gemini-api-key${NC}      (Your Gemini API Key)"
echo -e "   - ${GREEN}azure-openai-api-key${NC} (Your Azure OpenAI Key)"
echo -e "   - ${GREEN}azure-openai-endpoint${NC} (e.g. https://your-resource.openai.azure.com/)"
echo -e "   - ${GREEN}azure-openai-deployment${NC} (e.g. gpt-4o-mini)"
echo -e "   - ${GREEN}azure-openai-api-version${NC} (e.g. 2024-02-01)"
echo -e "2. Restart the Web App after adding secrets to load them immediately:"
echo -e "   ${BLUE}az webapp restart --name ${WEBAPP_NAME} --resource-group ${RG_NAME}${NC}"
echo -e "3. Access your secure, enterprise chatbot at: ${BLUE}https://${WEBAPP_NAME}.azurewebsites.net${NC}\n"
