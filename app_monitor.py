import streamlit as st
import psutil
import socket
import pandas as pd
import hashlib
import time

# --- CONFIGURAÇÃO DA PÁGINA WEB ---
st.set_page_config(
    page_title="SysMonitor Web Enterprise",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- GERENCIAMENTO DE CREDENCIAIS E SEGURANÇA ---
# Utiliza st.secrets (ambiente Cloud) ou fallback local seguro usando Hash SHA-256
# Senha padrão local para testes: admin / admin123
DEFAULT_USER = "admin"
# Hash SHA-256 da senha 'admin123'
DEFAULT_PASS_HASH = "8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918" 

def verify_credentials(username, password):
    """Verifica credenciais usando hash SHA-256 para não expor a senha em memória."""
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    # Tenta obter dados do st.secrets se configurado no servidor Cloud
    if "credentials" in st.secrets:
        valid_user = st.secrets["credentials"].get("username", DEFAULT_USER)
        valid_hash = st.secrets["credentials"].get("password_hash", DEFAULT_PASS_HASH)
    else:
        valid_user = DEFAULT_USER
        valid_hash = DEFAULT_PASS_HASH

    return username == valid_user and password_hash == valid_hash

# --- PÁGINA DE LOGIN ---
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
        st.markdown("<p style='text-align: center; color: gray;'>Painel de Gestão e Performance de Infraestrutura</p>", unsafe_allow_html=True)
        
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
    st.rerun()

# --- COMPONENTES DE MONITORAMENTO DA APLICAÇÃO ---
def render_memory_metrics():
    st.subheader("📊 Performance de Memória e Processamento")
    try:
        memory = psutil.virtual_memory()
        cpu_usage = psutil.cpu_percent(interval=0.5)
        
        mem_percent = memory.percent
        mem_available_mb = memory.available / (1024**2)
        mem_total_gb = memory.total / (1024**3)
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Uso de CPU", f"{cpu_usage}%")
        c2.metric("Uso de RAM", f"{mem_percent}%")
        c3.metric("RAM Livre", f"{mem_available_mb:.2f} MB")
        c4.metric("RAM Total", f"{mem_total_gb:.2f} GB")
        
        st.markdown("**Capacidade de Memória RAM alocada:**")
        st.progress(mem_percent / 100.0)
        
        if mem_percent > 85.0:
            st.error("⚠️ **Alerta do Sistema:** Uso de memória RAM em nível crítico (>85%).")
        elif cpu_usage > 90.0:
            st.warning("⚠️ **Alerta do Sistema:** Alta taxa de ocupação de CPU (>90%).")
        else:
            st.success("✅ Recursos do servidor operando dentro dos parâmetros de estabilidade.")
            
    except Exception as e:
        st.error(f"Erro ao acessar métricas do servidor: {e}")

def render_network_metrics():
    st.subheader("🌐 Mapeamento e Tráfego de Rede")
    try:
        interfaces = psutil.net_if_addrs()
        io_counters = psutil.net_io_counters(pernic=True)
        
        if not interfaces:
            st.warning("Nenhuma interface de rede detectada.")
            return

        for interface, addrs in interfaces.items():
            with st.expander(f"Interface Network: {interface}", expanded=False):
                if interface in io_counters:
                    stats = io_counters[interface]
                    bytes_sent_mb = stats.bytes_sent / (1024**2)
                    bytes_recv_mb = stats.bytes_recv / (1024**2)
                    
                    t_col1, t_col2 = st.columns(2)
                    t_col1.metric("📤 Total Enviado", f"{bytes_sent_mb:.2f} MB")
                    t_col2.metric("📥 Total Recebido", f"{bytes_recv_mb:.2f} MB")
                
                ip_data = []
                for addr in addrs:
                    if addr.family == socket.AF_INET:
                        ip_data.append({
                            "Versão Protocolo": "IPv4",
                            "Endereço IP": addr.address,
                            "Máscara de Rede": addr.netmask or "N/A",
                            "Endereço Broadcast": addr.broadcast or "N/A"
                        })
                    elif addr.family == socket.AF_INET6:
                        ip_data.append({
                            "Versão Protocolo": "IPv6",
                            "Endereço IP": addr.address,
                            "Máscara de Rede": addr.netmask or "N/A",
                            "Endereço Broadcast": "N/A"
                        })
                
                if ip_data:
                    st.dataframe(pd.DataFrame(ip_data), use_container_width=True)
                else:
                    st.info("Nenhum endereço de IP ativo vinculado.")
                    
    except Exception as e:
        st.error(f"Falha ao consultar interfaces de rede: {e}")

# --- DASHBOARD PRINCIPAL ---
def dashboard_page():
    # Barra Lateral (Sidebar)
    st.sidebar.title("⚡ SysMonitor Cloud")
    st.sidebar.markdown(f"**Sessão Ativa:** `{st.session_state.get('username', 'Admin')}`")
    
    # Configuração de Auto-Refresh em tempo real
    st.sidebar.divider()
    st.sidebar.subheader("⚙️ Configurações Web")
    auto_refresh = st.sidebar.checkbox("Habilitar Auto-Refresh", value=False)
    refresh_interval = st.sidebar.slider("Intervalo de Atualização (s)", 2, 30, 5) if auto_refresh else None

    st.sidebar.divider()
    st.sidebar.button("🚪 Encerrar Sessão", on_click=logout, use_container_width=True)

    # Conteúdo Central
    st.title("🖥️ Painel Web de Monitoramento de Infraestrutura")
    st.caption("Visão centralizada de métricas em tempo real para servidores e nós de rede.")
    
    col_a, col_b = st.columns([8, 2])
    with col_b:
        if st.button("🔄 Recarregar Agora", use_container_width=True):
            st.rerun()
            
    st.divider()
    
    # Renderiza Visões
    render_memory_metrics()
    st.divider()
    render_network_metrics()

    # Lógica do Auto-Refresh Web
    if auto_refresh and refresh_interval:
        time.sleep(refresh_interval)
        st.rerun()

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