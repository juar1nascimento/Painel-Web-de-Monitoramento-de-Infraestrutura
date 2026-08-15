import streamlit as st
import psutil
import socket
import pandas as pd
import hashlib
import time
import ipaddress
import urllib.request

# --- CONFIGURAÇÃO DA PÁGINA WEB ---
st.set_page_config(
    page_title="SysMonitor Adaptive Enterprise",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- GERENCIAMENTO DE CREDENCIAIS E SEGURANÇA ---
DEFAULT_USER = "admin"
DEFAULT_PASS_HASH = "8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918" 

def verify_credentials(username, password):
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    if "credentials" in st.secrets:
        valid_user = st.secrets["credentials"].get("username", DEFAULT_USER)
        valid_hash = st.secrets["credentials"].get("password_hash", DEFAULT_PASS_HASH)
    else:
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
        st.markdown("<p style='text-align: center; color: gray;'>Painel de Gestão e Performance de Infraestrutura Adaptativa</p>", unsafe_allow_html=True)
        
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

# --- MÓDULO ADAPTATIVO DE RECONHECIMENTO DE AMBIENTE E REDE ---
def get_public_ip():
    """Obtém o IP público para mapeamento de localização/origem externa."""
    try:
        req = urllib.request.Request("https://api.ipify.org", headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=3) as response:
            return response.read().decode('utf-8')
    except Exception:
        return "Indisponível (Sem acesso externo)"

def analyze_environment_context(ip_address):
    """Classifica dinamicamente o perfil do ambiente com base na faixa de IP."""
    try:
        ip = ipaddress.ip_address(ip_address)
        if ip.is_loopback:
            return "Ambiente Localhost / Desenvolvimento", "💻"
        elif ip.is_private:
            # Identificação pragmática baseada no escopo do IP privado
            if ip_address.startswith("192.168."):
                return "Rede Doméstica / Pequeno Escritório (SOHO)", "🏠"
            elif ip_address.startswith("10."):
                return "Rede Corporativa / Enterprise", "🏢"
            elif ip_address.startswith("172."):
                return "Rede Corporativa / Sub-rede Virtual (Container/VPN)", "🏭"
            return "Rede Privada Genérica", "🔒"
        elif ip.is_global:
            return "Servidor em Nuvem / Instância Externa", "☁️"
        return "Ambiente Desconhecido", "❓"
    except Exception:
        return "Desconhecido", "🌐"

def get_active_network_context():
    """Descobre a interface de rede fisicamente ativa conectada à rede atual."""
    active_interface = None
    local_ip = "127.0.0.1"
    
    try:
        # Abre um socket UDP temporário para rota de saída default (não envia pacotes reais)
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        pass

    # Identifica a interface associada ao IP ativo
    interfaces = psutil.net_if_addrs()
    for iface_name, addrs in interfaces.items():
        for addr in addrs:
            if addr.family == socket.AF_INET and addr.address == local_ip:
                active_interface = iface_name
                break

    return active_interface, local_ip

# --- COMPONENTES VISUAIS E DE MONITORAMENTO ---
def render_adaptive_header():
    """Exibe o perfil adaptativo da rede detectada no topo do painel."""
    active_iface, local_ip = get_active_network_context()
    public_ip = get_public_ip()
    env_type, env_icon = analyze_environment_context(local_ip)

    st.markdown(f"### {env_icon} Contexto de Rede Detectado: **{env_type}**")
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Interface Ativa", active_iface or "Desconhecida")
    col2.metric("IP Local (LAN)", local_ip)
    col3.metric("IP Público (WAN)", public_ip)
    
    # Cálculo dinâmico do bloco de sub-rede
    try:
        interfaces = psutil.net_if_addrs()
        netmask = "255.255.255.0"
        if active_iface in interfaces:
            for addr in interfaces[active_iface]:
                if addr.family == socket.AF_INET:
                    netmask = addr.netmask
        
        network_cidr = ipaddress.IPv4Network(f"{local_ip}/{netmask}", strict=False)
        col4.metric("Sub-rede Detectada", str(network_cidr))
    except Exception:
        col4.metric("Sub-rede Detectada", "N/A")

def render_memory_metrics():
    st.subheader("📊 Performance do Host")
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
        
        st.progress(mem_percent / 100.0)
        
        if mem_percent > 85.0:
            st.error("⚠️ **Alerta:** Uso de RAM em nível crítico (>85%).")
        elif cpu_usage > 90.0:
            st.warning("⚠️ **Alerta:** Alta ocupação de CPU (>90%).")
        else:
            st.success("✅ Recursos do servidor operando dentro dos parâmetros de estabilidade.")
            
    except Exception as e:
        st.error(f"Erro ao acessar métricas do servidor: {e}")

def render_network_metrics():
    st.subheader("🌐 Mapeamento e Tráfego de Interfaces de Rede")
    try:
        interfaces = psutil.net_if_addrs()
        io_counters = psutil.net_io_counters(pernic=True)
        active_iface, _ = get_active_network_context()
        
        if not interfaces:
            st.warning("Nenhuma interface de rede detectada.")
            return

        for interface, addrs in interfaces.items():
            # Destaca visualmente a interface que está ativamente roteando tráfego
            is_active = (interface == active_iface)
            label = f"Interface: {interface} {'(CONECTADA AO AMBIENTE ATUAL)' if is_active else ''}"
            
            with st.expander(label, expanded=is_active):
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
                    st.info("Nenhum endereço IP ativo vinculado nesta interface.")
                    
    except Exception as e:
        st.error(f"Falha ao consultar interfaces de rede: {e}")

# --- DASHBOARD PRINCIPAL ---
def dashboard_page():
    st.sidebar.title("⚡ SysMonitor Cloud")
    st.sidebar.markdown(f"**Sessão Ativa:** `{st.session_state.get('username', 'Admin')}`")
    
    st.sidebar.divider()
    st.sidebar.subheader("⚙️ Configurações Web")
    auto_refresh = st.sidebar.checkbox("Habilitar Auto-Refresh", value=False)
    refresh_interval = st.sidebar.slider("Intervalo de Atualização (s)", 2, 30, 5) if auto_refresh else None

    st.sidebar.divider()
    st.sidebar.button("🚪 Encerrar Sessão", on_click=logout, use_container_width=True)

    st.title("🖥️ Dashboard Adaptativo de Infraestrutura de Rede")
    st.caption("Visão dinamicamente ajustável ao ambiente local de execução.")
    
    col_a, col_b = st.columns([8, 2])
    with col_b:
        if st.button("🔄 Recarregar Agora", use_container_width=True):
            st.rerun()
            
    st.divider()
    
    # Componentes em ordem de prioridade operacional
    render_adaptive_header()
    st.divider()
    render_memory_metrics()
    st.divider()
    render_network_metrics()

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