# -*- coding: utf-8 -*-
import os
import streamlit as st
import google.generativeai as genai
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Optional Azure Application Insights Telemetry
app_insights_connection = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")
if app_insights_connection:
    try:
        from azure_monitor_opentelemetry import configure_azure_monitor
        import logging
        configure_azure_monitor(connection_string=app_insights_connection)
        # Root logger gets tracked by Application Insights
        logger = logging.getLogger("azure_chatbot")
        logger.info("Application Insights telemetry configured successfully.")
    except Exception:
        pass

# Streamlit Page Config
st.set_page_config(
    page_title="Neurealm Assistant",
    page_icon="🤖",
    layout="centered",
    initial_sidebar_state="expanded",
)

# Premium Custom CSS Styling
st.markdown("""
<style>
    /* Import modern Google Font */
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap');

    /* Apply font globally */
    html, body, [data-testid="stAppViewContainer"], [data-testid="stHeader"], .stMarkdown {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    /* Modernize Sidebar & ensure light text */
    [data-testid="stSidebar"] {
        background-color: #0b0d16 !important;
        color: #e5e7eb !important;
        border-right: 1px solid #1f2937;
    }
    
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
        gap: 1.2rem;
    }

    /* Style sidebar label and text colors */
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] .stMarkdown p,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] div[data-testid="stWidgetLabel"] p {
        color: #e5e7eb !important;
    }

    /* Style native selectbox styling inside sidebar */
    [data-testid="stSidebar"] div[data-baseweb="select"] > div {
        background-color: #111827 !important;
        color: #ffffff !important;
        border: 1px solid #374151 !important;
    }
    
    [data-testid="stSidebar"] div[data-baseweb="select"] svg {
        fill: #9ca3af !important;
    }

    /* Style text inputs & textareas inside sidebar */
    [data-testid="stSidebar"] input,
    [data-testid="stSidebar"] textarea {
        background-color: #111827 !important;
        color: #ffffff !important;
        border: 1px solid #374151 !important;
    }

    /* Style focus states for inputs/textareas inside sidebar */
    [data-testid="stSidebar"] input:focus,
    [data-testid="stSidebar"] textarea:focus {
        border-color: #4f46e5 !important;
        box-shadow: 0 0 0 1px #4f46e5 !important;
    }

    /* Style sidebar expander styling */
    [data-testid="stSidebar"] [data-testid="stExpander"] {
        background-color: #111827 !important;
        border: 1px solid #1f2937 !important;
        border-radius: 8px;
    }

    [data-testid="stSidebar"] [data-testid="stExpander"] summary {
        color: #ffffff !important;
        font-weight: 500;
    }
    
    [data-testid="stSidebar"] [data-testid="stExpander"] summary svg {
        fill: #9ca3af !important;
    }

    /* Style sliders (min/max values, current value indicator, labels) */
    [data-testid="stSidebar"] div[data-testid="stSlider"] {
        color: #e5e7eb !important;
    }
    
    [data-testid="stSidebar"] div[data-testid="stSlider"] [data-testid="stWidgetLabel"] {
        color: #e5e7eb !important;
    }

    [data-testid="stSidebar"] div[data-testid="stSlider"] div {
        color: #e5e7eb !important;
    }

    /* Help tooltips inside sidebar */
    [data-testid="stSidebar"] [data-testid="stTooltipIcon"] {
        color: #9ca3af !important;
    }

    /* Keep alert text readable in warnings/errors */
    [data-testid="stSidebar"] div[data-testid="stAlert"] p {
        color: inherit !important;
    }

    /* Customize input elements in sidebar */
    .sidebar-header {
        font-size: 1.25rem;
        font-weight: 700;
        color: #f3f4f6;
        margin-bottom: 0.5rem;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .status-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    
    .status-badge.connected {
        background-color: rgba(16, 185, 129, 0.15);
        color: #10b981;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }
    
    .status-badge.disconnected {
        background-color: rgba(239, 68, 68, 0.15);
        color: #ef4444;
        border: 1px solid rgba(239, 68, 68, 0.3);
    }

    /* Cards styling for metrics */
    .metric-card {
        background-color: #111827;
        border: 1px solid #1f2937;
        border-radius: 10px;
        padding: 12px;
        text-align: center;
        margin-bottom: 10px;
    }

    .metric-value {
        font-size: 1.5rem;
        font-weight: 700;
        color: #4f46e5;
    }

    .metric-label {
        font-size: 0.75rem;
        color: #9ca3af;
        text-transform: uppercase;
        letter-spacing: 0.05rem;
    }

    /* Streamlit native widget customization */
    div.stButton > button {
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.2s ease;
    }

    div.stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(79, 70, 229, 0.25);
    }
    
    /* Secondary clear buttons */
    [data-testid="stSidebar"] div.stButton > button {
        width: 100%;
        background-color: transparent;
        border: 1px solid #374151;
        color: #d1d5db;
    }
    
    [data-testid="stSidebar"] div.stButton > button:hover {
        background-color: #1f2937;
        color: #ffffff;
        border-color: #4b5563;
    }

    /* Fine-tune layout spaces */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    /* Azure Service Grid and Status Cards */
    .azure-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(285px, 1fr));
        gap: 16px;
        margin-bottom: 24px;
        margin-top: 15px;
    }
    
    .azure-card {
        background-color: #111827;
        border: 1px solid #1f2937;
        border-radius: 12px;
        padding: 20px;
        position: relative;
        transition: all 0.2s ease;
    }
    
    .azure-card:hover {
        border-color: #374151;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.4);
    }
    
    .azure-card-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 12px;
    }
    
    .azure-card-title {
        font-size: 1.1rem;
        font-weight: 600;
        color: #f3f4f6;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    
    .azure-status-badge {
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
        display: inline-block;
    }
    
    .azure-status-badge.connected {
        background-color: rgba(16, 185, 129, 0.15);
        color: #10b981;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }
    
    .azure-status-badge.warning {
        background-color: rgba(245, 158, 11, 0.15);
        color: #f59e0b;
        border: 1px solid rgba(245, 158, 11, 0.3);
    }
    
    .azure-status-badge.disconnected {
        background-color: rgba(239, 68, 68, 0.15);
        color: #ef4444;
        border: 1px solid rgba(239, 68, 68, 0.3);
    }
    
    .azure-card-content {
        font-size: 0.875rem;
        color: #9ca3af;
        line-height: 1.5;
    }

    .azure-card-content strong {
        color: #e5e7eb;
    }
    
    /* Mock Console styling */
    .mock-console {
        background-color: #0f172a;
        border: 1px solid #1e293b;
        border-radius: 8px;
        padding: 14px;
        font-family: 'Courier New', Courier, monospace;
        font-size: 0.85rem;
        height: 250px;
        overflow-y: auto;
        margin-top: 10px;
        box-shadow: inset 0 2px 8px rgba(0, 0, 0, 0.8);
    }
    
    .console-line {
        margin-bottom: 6px;
        line-height: 1.4;
    }
    
    .console-line.info {
        color: #94a3b8;
    }
    
    .console-line.success {
        color: #4ade80;
    }
    
    .console-line.warn {
        color: #fbbf24;
    }
    
    .console-line.error {
        color: #f87171;
    }

""", unsafe_allow_html=True)

# ----------------- AZURE INTEGRATION HELPERS -----------------

# Helper to get user email from Entra ID headers (Easy Auth)
def get_user_from_headers():
    if "mock_user_email" in st.session_state and st.session_state.mock_user_email:
        return st.session_state.mock_user_email
    try:
        # Streamlit >= 1.35.0
        headers = st.context.headers
        return headers.get("x-ms-client-principal-name")
    except AttributeError:
        try:
            # Streamlit older versions
            from streamlit.web.server.websocket_headers import _get_websocket_headers
            headers = _get_websocket_headers()
            return headers.get("X-Ms-Client-Principal-Name")
        except Exception:
            return None

# Helper to fetch and cache secrets from Azure Key Vault
def fetch_and_cache_secrets():
    kv_url = os.getenv("AZURE_KEYVAULT_URL")
    if not kv_url:
        return
    
    if "secrets_loaded" not in st.session_state:
        st.session_state.secrets_loaded = False

    if not st.session_state.secrets_loaded:
        try:
            from azure.identity import DefaultAzureCredential
            from azure.keyvault.secrets import SecretClient
            
            credential = DefaultAzureCredential()
            client = SecretClient(vault_url=kv_url, credential=credential)
            
            def get_val(name):
                try:
                    return client.get_secret(name).value
                except Exception:
                    return None
            
            # Cache the secrets in Streamlit session state to avoid reload latency
            st.session_state.gemini_key = get_val("gemini-api-key")
            st.session_state.openai_key = get_val("openai-api-key")
            st.session_state.azure_openai_key = get_val("azure-openai-api-key")
            st.session_state.azure_openai_endpoint = get_val("azure-openai-endpoint")
            st.session_state.azure_openai_deployment = get_val("azure-openai-deployment")
            st.session_state.azure_openai_version = get_val("azure-openai-api-version")
            st.session_state.secrets_loaded = True
        except Exception as e:
            st.sidebar.warning(f"Key Vault connection failed: {e}")

# Helper to get a secret (Key Vault cache first, then Env)
def get_secret(cache_name, env_var_fallback):
    if getattr(st.session_state, "secrets_loaded", False):
        val = getattr(st.session_state, cache_name, None)
        if val is not None:
            return val
    return os.getenv(env_var_fallback, "")

# Run Key Vault loading if URL is set
fetch_and_cache_secrets()

# ----------------- SESSION STATE INIT -----------------
if "messages" not in st.session_state:
    st.session_state.messages = []
if "mock_user_email" not in st.session_state:
    st.session_state.mock_user_email = ""
if "simulated_kv_logs" not in st.session_state:
    st.session_state.simulated_kv_logs = []
if "simulated_telemetry_logs" not in st.session_state:
    st.session_state.simulated_telemetry_logs = []

# ----------------- SIDEBAR CONFIG -----------------
with st.sidebar:
    st.markdown('<div class="sidebar-header">⚙️ Provider Settings</div>', unsafe_allow_html=True)
    
    # Entra ID User Login Info (SSO)
    user_email = get_user_from_headers()
    if user_email:
        st.markdown(f"""
            <div style="background-color: rgba(79, 70, 229, 0.15); border: 1px solid rgba(79, 70, 229, 0.3); border-radius: 8px; padding: 10px; margin-bottom: 10px;">
                <div style="font-size: 0.75rem; color: #9ca3af; text-transform: uppercase; letter-spacing: 0.05rem;">Authenticated User</div>
                <div style="font-size: 0.875rem; font-weight: 600; color: #ffffff; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">&#128100; {user_email}</div>
            </div>
        """, unsafe_allow_html=True)

    # API Provider Selection
    provider = st.selectbox(
        "API Provider",
        options=["Azure OpenAI", "Gemini", "OpenAI"],
        index=0,
        help="Switch between Azure OpenAI, Google Gemini, and standard OpenAI."
    )
    
    st.markdown("---")
    
    # Provider-Specific inputs
    if provider == "Azure OpenAI":
        azure_openai_endpoint = get_secret("azure_openai_endpoint", "AZURE_OPENAI_ENDPOINT")
        if not azure_openai_endpoint:
            azure_openai_endpoint = st.text_input(
                "Azure Endpoint", 
                value="", 
                help="e.g. https://your-resource.openai.azure.com/"
            )
            
        azure_openai_key = get_secret("azure_openai_key", "AZURE_OPENAI_API_KEY")
        if not azure_openai_key:
            azure_openai_key = st.text_input(
                "Azure API Key", 
                type="password", 
                help="Enter your Azure OpenAI API key."
            )
            
        azure_openai_deployment = get_secret("azure_openai_deployment", "AZURE_OPENAI_DEPLOYMENT")
        if not azure_openai_deployment:
            azure_openai_deployment = st.text_input(
                "Deployment Name", 
                help="Deployment name of the model in Azure AI Studio."
            )

        azure_openai_version = get_secret("azure_openai_version", "AZURE_OPENAI_API_VERSION")
        if not azure_openai_version:
            azure_openai_version = st.text_input(
                "API Version", 
                value="2024-05-01-preview", 
                help="Azure OpenAI API version."
            )
            
        if azure_openai_key and azure_openai_endpoint and azure_openai_deployment:
            st.markdown('<span class="status-badge connected">● Azure OpenAI Connected</span>', unsafe_allow_html=True)
            model_choice = azure_openai_deployment
        else:
            st.markdown('<span class="status-badge disconnected">● Azure Credentials Missing</span>', unsafe_allow_html=True)
            st.warning("Please configure Azure OpenAI Endpoint, Key, and Deployment Name to proceed.")
            model_choice = "azure-openai-model"

    elif provider == "Gemini":
        gemini_key = get_secret("gemini_key", "GEMINI_API_KEY")
        if not gemini_key:
            gemini_key = st.text_input("Gemini API Key", type="password", help="Enter your Google Gemini API key.")
        
        if gemini_key:
            st.markdown('<span class="status-badge connected">● Gemini Connected</span>', unsafe_allow_html=True)
        else:
            st.markdown('<span class="status-badge disconnected">● Gemini Key Missing</span>', unsafe_allow_html=True)
            st.warning("Please set the GEMINI_API_KEY in your environment (.env) or enter it above to proceed.")
            
        model_choice = st.selectbox(
            "Model Selection",
            options=["gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.0-flash"],
            index=0,
            help="gemini-1.5-flash is standard/fast, gemini-1.5-pro is standard/high intelligence."
        )
    else:
        # OpenAI Parameters
        openai_key = get_secret("openai_key", "OPENAI_API_KEY")
        if not openai_key:
            openai_key = st.text_input("OpenAI API Key", type="password", help="Enter your OpenAI API key.")
        
        if openai_key:
            st.markdown('<span class="status-badge connected">● OpenAI Connected</span>', unsafe_allow_html=True)
        else:
            st.markdown('<span class="status-badge disconnected">● OpenAI Key Missing</span>', unsafe_allow_html=True)
            st.warning("Please set the OPENAI_API_KEY in your environment (.env) or enter it above to proceed.")
            
        model_choice = st.selectbox(
            "Model Selection",
            options=["gpt-4o-mini", "gpt-4o", "gpt-4-turbo"],
            index=0,
            help="gpt-4o-mini is standard/fast, gpt-4o is the high intelligence model."
        )
            
    st.markdown("---")
    
    # Advanced settings expander
    with st.expander("🛠️ Advanced Settings", expanded=False):
        system_prompt = st.text_area(
            "System Prompt",
            value="You are Neurealm Assistant, a highly intelligent, professional, and helpful AI chatbot. Respond in detail, providing structured code blocks, tables, or formatted text when appropriate.",
            help="Define the chatbot's instructions, role, and baseline persona."
        )
        
        temperature = st.slider(
            "Creativity (Temperature)",
            min_value=0.0,
            max_value=2.0,
            value=0.7,
            step=0.1,
            help="Higher values make output more random, lower values make it more focused and deterministic."
        )
        
        max_tokens = st.slider(
            "Max Response Length (Tokens)",
            min_value=100,
            max_value=4096,
            value=2048,
            step=100,
            help="The maximum length of the response generated by the model."
        )

    st.markdown("---")
    
    # Analytics / Info Cards
    st.markdown('<div class="sidebar-header">📊 Chat Metrics</div>', unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{len(st.session_state.messages)}</div>
                <div class="metric-label">Messages</div>
            </div>
        """, unsafe_allow_html=True)
    with col2:
        # Number of assistant replies
        replies_count = sum(1 for m in st.session_state.messages if m["role"] == "assistant")
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{replies_count}</div>
                <div class="metric-label">AI Replies</div>
            </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    
    # Control Actions
    if st.button("🧹 Clear Conversation", help="Clears history of the active session"):
        st.session_state.messages = []
        st.rerun()

# ----------------- MAIN UI -----------------

# Modern Header with gradient accent
st.markdown("""
    <div style="display: flex; align-items: center; gap: 15px; margin-bottom: 25px;">
        <div style="background: linear-gradient(135deg, #4f46e5 0%, #06b6d4 100%); padding: 12px; border-radius: 12px; color: white; display: flex; align-items: center; justify-content: center; box-shadow: 0 4px 15px rgba(79, 70, 229, 0.3);">
            <svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-bot"><path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/><path d="M2 14h2"/><path d="M20 14h2"/><path d="M15 13v2"/><path d="M9 13v2"/></svg>
        </div>
        <div>
            <h1 style="margin: 0; font-size: 1.8rem; font-weight: 700; background: linear-gradient(90deg, #4f46e5, #06b6d4); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">Neurealm Assistant</h1>
            <p style="margin: 0; font-size: 0.9rem; color: #6b7280;">A premium, modern conversational assistant interface</p>
        </div>
    </div>
""", unsafe_allow_html=True)

# Create tabs for Chat and Azure Architecture
tab_chat, tab_azure = st.tabs(["💬 Chat Assistant", "☁️ Azure Demo & Architecture"])

# ----------------- CHAT TAB -----------------
with tab_chat:
    # Display active conversation history
    for msg in st.session_state.messages:
        avatar = "👤" if msg["role"] == "user" else "🤖"
        with st.chat_message(msg["role"], avatar=avatar):
            st.write(msg["content"])

    # Quick Suggestion Cards if chat is empty
    if not st.session_state.messages:
        st.markdown("""
            <div style="margin-top: 30px; margin-bottom: 15px;">
                <h3 style="font-size: 1.1rem; font-weight: 600; color: #4b5563;">Get started with a prompt:</h3>
            </div>
        """, unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("💡 Explain quantum computing simply", use_container_width=True):
                st.session_state.messages.append({"role": "user", "content": "Explain quantum computing in simple terms for a beginner."})
                st.rerun()
            if st.button("📧 Write a professional apology email", use_container_width=True):
                st.session_state.messages.append({"role": "user", "content": "Write a professional email apologizing for a delayed project deliverable, outlining a timeline revision."})
                st.rerun()
        with col2:
            if st.button("🐍 Help me debug some Python code", use_container_width=True):
                st.session_state.messages.append({"role": "user", "content": "Help me understand why a list index out of range error happens in Python, and how to prevent it."})
                st.rerun()
            if st.button("🗺️ Plan a 3-day itinerary for Tokyo", use_container_width=True):
                st.session_state.messages.append({"role": "user", "content": "Plan a detailed 3-day itinerary for a first-time visitor in Tokyo, focusing on culture, tech, and local food."})
                st.rerun()

    # Check if last message is from user; if so, trigger assistant response
    if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
        user_msg = st.session_state.messages[-1]["content"]
        
        with st.chat_message("assistant", avatar="🤖"):
            message_placeholder = st.empty()
            full_response = ""
            
            # Validate selected provider inputs
            has_credentials = True
            if provider == "Azure OpenAI":
                if not azure_openai_key or not azure_openai_endpoint or not azure_openai_deployment:
                    st.error("Azure OpenAI credentials or deployment name missing. Please supply them in the sidebar.")
                    has_credentials = False
            elif provider == "Gemini" and not gemini_key:
                st.error("No Gemini API key found. Please supply a GEMINI_API_KEY in the sidebar configuration.")
                has_credentials = False
            elif provider == "OpenAI" and not openai_key:
                st.error("No OpenAI API key found. Please supply an OPENAI_API_KEY in the sidebar configuration.")
                has_credentials = False
                
            if has_credentials:
                try:
                    # Initialize correct API client and stream completion
                    if provider == "Gemini":
                        # Configure SDK
                        genai.configure(api_key=gemini_key)
                        
                        # Convert history (excluding last message) to Gemini history format
                        gemini_history = []
                        for m in st.session_state.messages[:-1]:
                            role = "user" if m["role"] == "user" else "model"
                            gemini_history.append({
                                "role": role,
                                "parts": [m["content"]]
                            })
                        
                        # Setup model
                        model = genai.GenerativeModel(
                            model_name=model_choice,
                            system_instruction=system_prompt
                        )
                        
                        # Start chat and generate streaming response
                        chat = model.start_chat(history=gemini_history)
                        response = chat.send_message(
                            user_msg,
                            generation_config=genai.types.GenerationConfig(
                                temperature=temperature,
                                max_output_tokens=max_tokens
                            ),
                            stream=True
                        )
                        
                        for chunk in response:
                            try:
                                if chunk.text:
                                    full_response += chunk.text
                                    message_placeholder.markdown(full_response + "▌")
                            except ValueError:
                                # Response content blocked by safety filters
                                full_response += "\n\n*(Response content blocked by safety filters)*"
                                message_placeholder.markdown(full_response + "▌")
                    
                    elif provider == "Azure OpenAI":
                        from openai import AzureOpenAI
                        
                        # Parse API messages for OpenAI format
                        openai_messages = [{"role": "system", "content": system_prompt}]
                        for m in st.session_state.messages:
                            openai_messages.append({"role": m["role"], "content": m["content"]})
                            
                        client = AzureOpenAI(
                            api_key=azure_openai_key,
                            api_version=azure_openai_version,
                            azure_endpoint=azure_openai_endpoint
                        )
                        stream = client.chat.completions.create(
                            model=azure_openai_deployment,  # Deployment name is passed as model
                            messages=openai_messages,
                            temperature=temperature,
                            max_tokens=max_tokens,
                            stream=True
                        )
                        
                        for chunk in stream:
                            if chunk.choices and len(chunk.choices) > 0:
                                content = chunk.choices[0].delta.content
                                if content:
                                    full_response += content
                                    message_placeholder.markdown(full_response + "▌")
                    
                    else:
                        # Parse API messages for OpenAI format
                        openai_messages = [{"role": "system", "content": system_prompt}]
                        for m in st.session_state.messages:
                            openai_messages.append({"role": m["role"], "content": m["content"]})
                            
                        client = OpenAI(api_key=openai_key)
                        stream = client.chat.completions.create(
                            model=model_choice,
                            messages=openai_messages,
                            temperature=temperature,
                            max_tokens=max_tokens,
                            stream=True
                        )
                        
                        for chunk in stream:
                            if chunk.choices and len(chunk.choices) > 0:
                                content = chunk.choices[0].delta.content
                                if content:
                                    full_response += content
                                    message_placeholder.markdown(full_response + "▌")
                    
                    # Final render without cursor character
                    message_placeholder.markdown(full_response)
                    
                    # Add to chat history
                    st.session_state.messages.append({"role": "assistant", "content": full_response})
                    st.rerun()
                    
                except Exception as e:
                    error_msg = str(e)
                    # Friendly display errors
                    if "api key" in error_msg.lower() or "invalid api key" in error_msg.lower():
                        friendly_error = "🔑 **Authentication Failed**: The provided API key is invalid or blocked. Please check your credentials."
                    elif "quota" in error_msg.lower() or "limit" in error_msg.lower():
                        friendly_error = "⚠️ **Rate Limit or Quota Exceeded**: You have run out of API credits or triggered a rate limit."
                    elif "endpoint" in error_msg.lower() or "connection" in error_msg.lower():
                        friendly_error = "🌐 **Connection Error**: Failed to reach the API server. Please check your network settings."
                    else:
                        friendly_error = f"🛑 **API Error**: An unexpected error occurred:\n`{error_msg}`"
                    
                    message_placeholder.markdown(friendly_error)
                    st.session_state.messages.append({"role": "assistant", "content": friendly_error})
                    st.rerun()

    # Bottom Text Input Box
    prompt = st.chat_input("Ask Neurealm Assistant anything...")
    
    if prompt:
        # Append user input
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.rerun()

# ----------------- AZURE DEMO TAB -----------------
with tab_azure:
    st.markdown("""
        ### Azure Enterprise Architecture
        This prototype demonstrates an enterprise-ready chatbot architecture deployed securely on **Microsoft Azure**.
        All components are isolated within a private **Virtual Network (VNet)** and communicate securely using **Managed Identity** (passwordless authentication).
    """)
    
    # Render Mermaid Reference Architecture Diagram
    st.markdown("""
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
    """)
    
    st.markdown("---")
    st.markdown("### 🟢 Live Azure Service Status")
    
    # Compute active variables
    is_app_service = "WEBSITE_HOSTNAME" in os.environ
    app_service_status = "Connected"
    app_service_class = "connected"
    app_service_mode = "Azure App Service (Managed Container)" if is_app_service else "Localhost (Development Mode)"
    app_service_host = os.environ.get("WEBSITE_HOSTNAME", "localhost:8501")
    app_service_region = os.environ.get("REGION_NAME", "Local Dev Environment")
    
    kv_url = os.getenv("AZURE_KEYVAULT_URL")
    kv_status = "Connected" if kv_url else "Local Fallback"
    kv_class = "connected" if kv_url else "warning"
    kv_auth = "Managed Identity (DefaultAzureCredential)" if kv_url else "None (Fallback to Env)"
    
    # Entra ID User Login Info (SSO)
    user_email_active = get_user_from_headers()
    entra_status = "Active User" if user_email_active else "Inactive"
    entra_class = "connected" if user_email_active else "disconnected"
    entra_email = user_email_active if user_email_active else "Anonymous Guest"
    
    # OpenAI / Azure OpenAI status
    if provider == "Azure OpenAI" and azure_openai_key and azure_openai_endpoint:
        openai_status = "Connected"
        openai_class = "connected"
        openai_desc = f"Endpoint: <code>{azure_openai_endpoint}</code><br>Deployment: <strong>{azure_openai_deployment}</strong><br>Version: {azure_openai_version}"
    elif provider == "Azure OpenAI":
        openai_status = "Not Configured"
        openai_class = "disconnected"
        openai_desc = "Azure OpenAI is selected but credentials are not set."
    else:
        openai_status = "Inactive (Using Fallback)"
        openai_class = "warning"
        openai_desc = f"Active Provider: <strong>{provider}</strong><br>Model: {model_choice}"
        
    insights_status = "Active" if app_insights_connection else "Inactive"
    insights_class = "connected" if app_insights_connection else "warning"
    insights_conn = (app_insights_connection[:25] + "..." + app_insights_connection[-15:]) if app_insights_connection else "Not configured"
    
    # Build Service Cards HTML grid
    st.markdown(f"""
        <div class="azure-grid">
            <div class="azure-card">
                <div class="azure-card-header">
                    <div class="azure-card-title">🌐 App Service</div>
                    <span class="azure-status-badge {app_service_class}">{app_service_status}</span>
                </div>
                <div class="azure-card-content">
                    Mode: <strong>{app_service_mode}</strong><br>
                    Host: <code>{app_service_host}</code><br>
                    Region: <strong>{app_service_region}</strong>
                </div>
            </div>
            <div class="azure-card">
                <div class="azure-card-header">
                    <div class="azure-card-title">🔒 Key Vault</div>
                    <span class="azure-status-badge {kv_class}">{kv_status}</span>
                </div>
                <div class="azure-card-content">
                    URL: <code>{kv_url if kv_url else 'None (local environment)'}</code><br>
                    Auth: <strong>{kv_auth}</strong><br>
                    Secrets Loaded: <strong>{str(st.session_state.get('secrets_loaded', False))}</strong>
                </div>
            </div>
            <div class="azure-card">
                <div class="azure-card-header">
                    <div class="azure-card-title">🔑 Entra ID (SSO)</div>
                    <span class="azure-status-badge {entra_class}">{entra_status}</span>
                </div>
                <div class="azure-card-content">
                    User: <strong>{entra_email}</strong><br>
                    Auth Mode: <strong>Easy Auth (OIDC)</strong><br>
                    Header: <code>X-Ms-Client-Principal-Name</code>
                </div>
            </div>
            <div class="azure-card">
                <div class="azure-card-header">
                    <div class="azure-card-title">🧠 OpenAI Service</div>
                    <span class="azure-status-badge {openai_class}">{openai_status}</span>
                </div>
                <div class="azure-card-content">
                    {openai_desc}
                </div>
            </div>
            <div class="azure-card">
                <div class="azure-card-header">
                    <div class="azure-card-title">📈 Application Insights</div>
                    <span class="azure-status-badge {insights_class}">{insights_status}</span>
                </div>
                <div class="azure-card-content">
                    Connection String: <code>{insights_conn}</code><br>
                    Exporter: <strong>OpenTelemetry</strong><br>
                    Logs Mode: <strong>Auto-routing to Log Analytics</strong>
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    st.markdown("### 🛠️ Interactive Service Simulations")
    
    sim_col1, sim_col2 = st.columns(2)
    
    with sim_col1:
        st.markdown("#### 👤 Entra ID SSO Simulator")
        st.write("Simulate an incoming HTTP header injection from Azure Application Gateway / Easy Auth to see how the application updates dynamically.")
        
        sim_email = st.text_input("Enter Mock Email Address", value=st.session_state.mock_user_email, placeholder="e.g. director@neurealm.com")
        
        btn_col1, btn_col2 = st.columns(2)
        with btn_col1:
            if st.button("🔌 Simulate Login", use_container_width=True):
                if sim_email:
                    st.session_state.mock_user_email = sim_email
                    st.toast(f"Logged in as {sim_email}", icon="👤")
                    st.rerun()
                else:
                    st.error("Please enter a mock email.")
        with btn_col2:
            if st.button("❌ Clear Simulation", use_container_width=True):
                st.session_state.mock_user_email = ""
                st.toast("Cleared SSO simulation", icon="🔌")
                st.rerun()
                
    with sim_col2:
        st.markdown("#### 🔒 Key Vault Retrieval Simulator")
        st.write("Simulate how `DefaultAzureCredential` retrieves secrets from Azure Key Vault using Managed Identity (passwordless access token retrieval).")
        
        if st.button("🔑 Retrieve Secret via Managed Identity", use_container_width=True):
            import datetime
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            vault_name = "neurealm-vault"
            if kv_url:
                try:
                    vault_name = kv_url.split("//")[1].split(".")[0]
                except Exception:
                    pass
            
            st.session_state.simulated_kv_logs = [
                f"{now} [INFO] DefaultAzureCredential: Resolving token credentials...",
                f"{now} [INFO] DefaultAzureCredential: EnvironmentalCredential not available.",
                f"{now} [INFO] DefaultAzureCredential: ManagedIdentityCredential available.",
                f"{now} [INFO] ManagedIdentityCredential: Requesting access token from IMDS endpoint (http://169.254.169.254)...",
                f"{now} [INFO] ManagedIdentityCredential: Access token retrieved (Scope: vault.azure.net, Expires: +1 hour).",
                f"{now} [INFO] SecretClient: Initializing request to https://{vault_name}.vault.azure.net/...",
                f"{now} [INFO] SecretClient: Retrieving secret 'azure-openai-api-key'...",
                f"{now} [SUCCESS] SecretClient: Secret value successfully retrieved (SHA-256 hash: e3b0c442...)."
            ]
            st.toast("Secret fetch simulation complete!", icon="🔑")
            
        if st.session_state.simulated_kv_logs:
            # Display logs in console
            console_html = '<div class="mock-console">'
            for log in st.session_state.simulated_kv_logs:
                cls = "info"
                if "[SUCCESS]" in log:
                    cls = "success"
                elif "[ERROR]" in log:
                    cls = "error"
                console_html += f'<div class="console-line {cls}">{log}</div>'
            console_html += '</div>'
            st.markdown(console_html, unsafe_allow_html=True)
            if st.button("🧹 Clear Logs", key="clear_kv_logs"):
                st.session_state.simulated_kv_logs = []
                st.rerun()
                
    st.markdown("---")
    st.markdown("#### 📈 Application Insights OpenTelemetry Emitter")
    st.write("Simulate sending system logs, token usage metrics, and tracing spans to Application Insights via the OpenTelemetry SDK.")
    
    col_telemetry_btn, _ = st.columns([1, 1])
    with col_telemetry_btn:
        if st.button("🚀 Emit Simulated Telemetry Batch", use_container_width=True):
            import datetime
            import random
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            prompt_tokens = random.randint(100, 500)
            completion_tokens = random.randint(150, 800)
            latency = random.randint(400, 2200)
            
            st.session_state.simulated_telemetry_logs = [
                f"{now} [INFO] OpenTelemetry: Initializing TracerProvider with AzureMonitorTraceExporter...",
                f"{now} [INFO] Tracer: Started span 'chat_assistant_completion'...",
                f"{now} [INFO] OpenTelemetry: Instrumenting request to Azure OpenAI model '{azure_openai_deployment if provider == 'Azure OpenAI' else 'gpt-4o-mini'}'...",
                f"{now} [INFO] Metrics: Tracked metric 'prompt_token_count' = {prompt_tokens} tokens.",
                f"{now} [INFO] Metrics: Tracked metric 'completion_token_count' = {completion_tokens} tokens.",
                f"{now} [INFO] Metrics: Tracked metric 'request_duration_ms' = {latency} ms.",
                f"{now} [INFO] Tracer: Ended span 'chat_assistant_completion' with status OK.",
                f"{now} [INFO] AzureMonitorExporter: Batching telemetry payload (6 metrics, 1 span, 2 logs)...",
                f"{now} [SUCCESS] AzureMonitorExporter: Successfully posted payload to https://dc.services.visualstudio.com/v2/track (Response: 200 OK)."
            ]
            st.toast("Telemetry emitted to App Insights simulator!", icon="🚀")
            
    if st.session_state.simulated_telemetry_logs:
        console_html = '<div class="mock-console">'
        for log in st.session_state.simulated_telemetry_logs:
            cls = "info"
            if "[SUCCESS]" in log:
                cls = "success"
            elif "[ERROR]" in log:
                cls = "error"
            console_html += f'<div class="console-line {cls}">{log}</div>'
        console_html += '</div>'
        st.markdown(console_html, unsafe_allow_html=True)
        if st.button("🧹 Clear Logs", key="clear_telemetry_logs"):
            st.session_state.simulated_telemetry_logs = []
            st.rerun()
