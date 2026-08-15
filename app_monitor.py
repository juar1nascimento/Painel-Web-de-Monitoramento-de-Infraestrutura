import streamlit as st
import streamlit.components.v1 as components
import psutil
import pandas as pd
import hashlib
from IPy import IP  # Substitui ipaddress para suporte a mais tipos de IPs
import requests

# --- CONFIGURAÇÃO DA PÁGINA WEB ---
st.set_page_config(
    page_title="SysMonitor Client-Adaptive Enterprise",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- GERENCIAMENTO DE CREDENCIAIS E SEGURANÇA ---
DEFAULT_USER = "admin"
DEFAULT_PASS_HASH = "8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918" 

def verify_credentials(username, password):
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    valid_user = DEFAULT_USER
    valid_hash = DEFAULT_PASS_HASH

    return username == valid_user and password_hash == valid_hash

def login_page():
    st.markdown("""
        <style>
            .login-card {
                background-color: rgba(255, 255, 255, 0.05);
                padding: 2rem;
                border-radius: 10px;
                border: 1px solid rgba(255, 255, 255, 0.1);
            }
        </style>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.2, 1])
    
    with col2:
        st.markdown("<h2 style='text-align: center;'>⚡ SysMonitor Web</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: gray;'>Monitoramento Adaptativo do Dispositivo Conectado</p>", unsafe_allow_html=True)
        
        with st.form("web_login_form"):
            username = st.text_input("👤 Usuário", placeholder="Digite seu usuário")
            password = st.text_input("🔑 Senha", type="password", placeholder="Digite sua senha")
            submit = st.form_submit_button("Entrar no Painel", use_container_width=True)
            
            if submit:
                if verify_credentials(username, password):
                    st.session_state['authenticated'] = True
                    st.session_state['username'] = username
                    st.success("Autenticado com sucesso! Carregando dashboard...")
                    st.rerun()
                else:
                    st.error("❌ Credenciais inválidas. Verifique usuário e senha.")

def logout():
    st.session_state['authenticated'] = False
    st.session_state['username'] = None
    if 'client_data' in st.session_state:
        del st.session_state['client_data']
    st.rerun()

# --- COLETOR DE DADOS DO CLIENTE VIA JAVASCRIPT NATIVO ---
def inject_client_collector():
    """Injeta JavaScript nativo para obter dados do navegador e envia de volta ao servidor via URL query string."""
    js_code = """
    <script>
    async function collectAndSendMetrics() {
        const urlParams = new URLSearchParams(window.location.search);
        
        // Evita loop infinito de reload se já tivermos capturado
        if (urlParams.has('client_collected')) {
            return;
        }

        const connection = navigator.connection || navigator.mozConnection || navigator.webkitConnection || {};
        
        let clientData = {
            userAgent: navigator.userAgent,
            platform: navigator.platform,
            language: navigator.language,
            screenWidth: window.screen.width,
            screenHeight: window.screen.height,
            logicalCores: navigator.hardwareConcurrency || "Não informado",
            deviceMemoryGB: navigator.deviceMemory || "Não suportado",
            networkType: connection.effectiveType || "Desconhecido",
            downlinkMbps: connection.downlink || "N/A",
            rttMs: connection.rtt || "N/A",
            saveData: connection.saveData ? "Ativo" : "Inativo"
        };

        try {
            const ipRes = await fetch('https://ipapi.co/json/');
            const ipData = await ipRes.json();
            clientData.clientPublicIp = ipData.ip || "Desconhecido";
            clientData.org = ipData.org || "Desconhecido";
            clientData.city = ipData.city || "Desconhecido";
            clientData.region = ipData.region || "Desconhecido";
            clientData.country = ipData.country_name || "Desconhecido";
        } catch (e) {
            clientData.clientPublicIp = "Falha ao obter (Bloqueado por AdBlock/CORS)";
            clientData.org = "N/A";
            clientData.city = "N/A";
            clientData.region = "N/A";
            clientData.country = "N/A";
        }

        const params = new URLSearchParams(clientData).toString();
        window.location.search = `?${params}&client_collected=true`;
    }
    
    collectAndSendMetrics();
    </script>
    """
    st.markdown(js_code, unsafe_allow_html=True)

def get_client_data():
    url_params = st.query_params
    client_data = {}
    for key, value in url_params.items():
        if isinstance(value, list):
            client_data[key] = value[0]
    return client_data

# --- DASHBOARD PRINCIPAL ---
def dashboard_page():
    st.sidebar.title("⚡ SysMonitor Client")
    st.sidebar.markdown(f"**Usuário Conectado:** `{st.session_state.get('username', 'Admin')}`")
    
    st.sidebar.divider()
    st.sidebar.subheader("⚙️ Opções")
    if st.sidebar.button("🔄 Atualizar Métricas do Cliente", use_container_width=True):
        if 'client_data' in st.session_state:
            del st.session_state['client_data']
        st.experimental_rerun()

    st.sidebar.divider()
    st.sidebar.button("🚪 Encerrar Sessão", on_click=logout, use_container_width=True)

    st.title("📱 Painel de Monitoramento do Dispositivo Conectado")
    st.caption("Visão adaptativa focada na interface de rede e recursos do dispositivo do usuário logado.")
    
    st.divider()

    # Obtém dados da sessão ou da URL
    client_data = get_client_data()
    if not client_data:
        inject_client_collector()
    else:
        render_client_device_dashboard(client_data)

    st.divider()
    
    # Exibe métricas secundárias do servidor
    render_server_metrics()

def render_client_device_dashboard(client_data):
    st.subheader("📱 Detalhes do Dispositivo Conectado")
    info_df = pd.DataFrame([
        {"Parâmetro": "Provedor / Organização", "Valor": client_data.get("org", "N/A")},
        {"Parâmetro": "Cidade / Região", "Valor": f"{client_data.get('city', 'N/A')} / {client_data.get('region', 'N/A')}"},
        {"Parâmetro": "País", "Valor": client_data.get("country", "N/A")},
        {"Parâmetro": "Sistema / Agente do Navegador", "Valor": client_data.get("userAgent", "N/A")},
        {"Parâmetro": "Idioma do Sistema", "Valor": client_data.get("language", "N/A")},
        {"Parâmetro": "Plataforma", "Valor": client_data.get("platform", "N/A")}
    ])
    st.dataframe(info_df, use_container_width=True)

def render_server_metrics():
    """Métricas do servidor hospedando a aplicação (visão do administrador)."""
    with st.expander("🖥️ Métricas Adicionais do Servidor Web (Host)", expanded=False):
        try:
            memory = psutil.virtual_memory()
            cpu_usage = psutil.cpu_percent(interval=0.5)
            
            c1, c2, c3 = st.columns(3)
            c1.metric("Uso de CPU (Servidor)", f"{cpu_usage}%")
            c2.metric("Uso de RAM (Servidor)", f"{memory.percent}%")
            c3.metric("RAM Livre (Servidor)", f"{memory.available / (1024**2):.2f} MB")
        except Exception as e:
            st.error(f"Erro ao acessar métricas do servidor: {e}")

# --- ROTEAMENTO E INICIALIZAÇÃO ---
def main():
    if 'authenticated' not in st.session_state:
        st.session_state['authenticated'] = False

    if not st.session_state['authenticated']:
        login_page()
    else:
        dashboard_page()

if __name__ == "__main__":
    main()
