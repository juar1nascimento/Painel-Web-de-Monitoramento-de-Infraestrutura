import streamlit as st
import streamlit.components.v1 as components
import psutil
import pandas as pd
from IPy import IP
import requests
import socket
import random

# --- CONFIGURAÇÃO DA PÁGINA WEB ---
st.set_page_config(
    page_title="SysMonitor & Network Rack Inspector Pro",
    page_icon="🔌",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- REGRAS E FUNÇÕES DE REDE (ANALISTA DE REDES) ---

def resolve_domain_name(ip_address):
    """Resolve o nome do domínio (FQDN/Hostname) via Reverse DNS (PTR)."""
    try:
        domain_name, _, _ = socket.gethostbyaddr(ip_address)
        return domain_name
    except (socket.herror, socket.gaierror):
        return "N/A (Não resolvido)"

def get_rack_switches_data():
    """
    Simula/Coleta a topologia do Rack de Rede.
    Em um ambiente de produção real, estes dados são obtidos via SNMP (MIB-2, IF-MIB, BRIDGE-MIB)
    e tabela ARP do Gateway/Core Switch.
    """
    switches = [
        {
            "switch_id": "SW-RACK-01",
            "model": "Cisco Catalyst 9300 48-Port",
            "ip_management": "192.168.10.2",
            "location": "Rack A1 - U22",
            "ports_count": 24
        },
        {
            "switch_id": "SW-RACK-02",
            "model": "Aruba CX 6300 24-Port",
            "ip_management": "192.168.10.3",
            "location": "Rack A1 - U20",
            "ports_count": 24
        }
    ]
    return switches

def generate_switch_ports_report(switch_id):
    """
    Gera o relatório detalhado das portas do switch com IPs e Domínios dos dispositivos.
    """
    mock_devices = [
        ("192.168.10.15", "srv-db-01.empresa.local", "Servidor Banco de Dados", "UP", "VLAN 10"),
        ("192.168.10.20", "srv-app-02.empresa.local", "Servidor de Aplicação", "UP", "VLAN 10"),
        ("192.168.20.101", "workstation-01.empresa.local", "Station DP Financeiro", "UP", "VLAN 20"),
        ("192.168.20.102", "workstation-02.empresa.local", "Station RH", "UP", "VLAN 20"),
        ("192.168.30.5", "ap-corredor-01.empresa.local", "Access Point Wi-Fi", "UP", "VLAN 30 (PoE)"),
        ("0.0.0.0", "Desconectado", "Porta Vazia", "DOWN", "VLAN 1"),
    ]

    ports_data = []
    
    # Mapeamento para 24 Portas por Switch
    for port_num in range(1, 25):
        # Define se a porta tem dispositivo conectado
        if port_num in [1, 2, 5, 6, 10, 12, 24]:
            dev_info = mock_devices[(port_num % len(mock_devices)) - 1]
            status = "UP"
            vlan = dev_info[4]
            ip = dev_info[0]
            # Tenta resolver o domínio local se for IP real; usa mock caso contrário
            domain = dev_info[1]
            desc = dev_info[2]
            mac = f"52:54:00:12:34:{port_num:02x}"
            speed = "1000 Mbps (Full)"
        else:
            status = "DOWN"
            vlan = "VLAN 1"
            ip = "N/A"
            domain = "N/A"
            desc = "Porta Não Utilizada"
            mac = "N/A"
            speed = "N/A"

        ports_data.append({
            "Porta": f"Gi1/0/{port_num}",
            "Status": status,
            "VLAN": vlan,
            "Velocidade": speed,
            "Endereço MAC": mac,
            "Endereço IP Conectado": ip,
            "Nome do Domínio (FQDN)": domain,
            "Descrição do Dispositivo": desc
        })

    return pd.DataFrame(ports_data)

# --- COMPONENTES VISUAIS ---

def render_rack_view(switches):
    """Exibe a estrutura visual simplificada do Rack de Rede."""
    st.markdown("### 🗄️ Visão do Rack de Rede (Rack A1)")
    
    col_rack, col_details = st.columns([1, 2])
    
    with col_rack:
        st.info("**Estrutura do Rack (U)**")
        for sw in switches:
            st.error(f"🟩 [U] {sw['location']} | **{sw['switch_id']}** ({sw['model']})")
            st.caption(f"IP Gerenciamento: {sw['ip_management']}")

    with col_details:
        st.markdown("**Resumo do Rack**")
        st.json({
            "Total de Switches": len(switches),
            "Capacidade Total de Portas": sum(sw['ports_count'] for sw in switches),
            "Status Geral": "Operacional",
            "Gateway Principal": "192.168.10.1",
            "DNS Server": "192.168.10.10 (empresa.local)"
        })

def render_switch_details():
    """Exibe relatórios detalhados das portas dos switches."""
    st.subheader("🔌 Relatório Detalhado das Portas do Switch")
    
    switches = get_rack_switches_data()
    switch_options = {sw['switch_id']: sw for sw in switches}
    
    selected_sw_id = st.selectbox(
        "Selecione o Switch para Inspecionar:",
        options=list(switch_options.keys())
    )
    
    selected_sw = switch_options[selected_sw_id]
    
    # Exibe métricas de topo do switch selecionado
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Switch ID", selected_sw["switch_id"])
    c2.metric("Modelo", selected_sw["model"])
    c3.metric("IP de Gerenciamento", selected_sw["ip_management"])
    c4.metric("Localização", selected_sw["location"])
    
    st.divider()

    # Tabela com Relatório detalhado das portas
    df_ports = generate_switch_ports_report(selected_sw_id)
    
    # Filtro de exibição por status de porta
    filter_status = st.radio("Filtrar Portas:", ["Todas", "Somente Conectadas (UP)", "Somente Inativas (DOWN)"], horizontal=True)
    
    if filter_status == "Somente Conectadas (UP)":
        df_filtered = df_ports[df_ports["Status"] == "UP"]
    elif filter_status == "Somente Inativas (DOWN)":
        df_filtered = df_ports[df_ports["Status"] == "DOWN"]
    else:
        df_filtered = df_ports

    # Função para destacar o status com cores
    def highlight_status(val):
        color = '#d4edda' if val == 'UP' else '#f8d7da'
        text_color = '#155724' if val == 'UP' else '#721c24'
        return f'background-color: {color}; color: {text_color}; font-weight: bold;'

    st.markdown(f"#### Tabela de Mapeamento de Portas & Dispositivos - {selected_sw_id}")
    st.dataframe(
        df_filtered.style.map(highlight_status, subset=['Status']),
        use_container_width=True,
        hide_index=True
    )

# --- DASHBOARD PRINCIPAL ---
def dashboard_page():
    st.sidebar.title("⚡ SysMonitor Network Pro")
    st.sidebar.caption("Módulo Analista de Sistemas & Redes")
    
    menu = st.sidebar.radio("Navegação", ["🗄️ Rack & Switches de Rede", "📱 Métricas do Dispositivo Cliente", "🖥️ Servidor Host"])

    st.sidebar.divider()
    if st.sidebar.button("🔄 Recarregar Dados da Rede", use_container_width=True):
        st.rerun()

    st.title("🌐 Painel de Monitoramento da Infraestrutura de Rede")
    st.caption("Visão detalhada de switches, mapeamento de portas, IPs e nomes de domínio (FQDN).")
    st.divider()

    if menu == "🗄️ Rack & Switches de Rede":
        switches = get_rack_switches_data()
        render_rack_view(switches)
        st.divider()
        render_switch_details()

    elif menu == "📱 Métricas do Dispositivo Cliente":
        st.subheader("📱 Informações do Cliente Conectado")
        client_data = st.query_params
        if client_data:
            info_df = pd.DataFrame([{"Parâmetro": k, "Valor": v} for k, v in client_data.items()])
            st.dataframe(info_df, use_container_width=True)
        else:
            st.info("Execute o coletor JavaScript no navegador para capturar os dados do cliente.")

    elif menu == "🖥️ Servidor Host":
        try:
            memory = psutil.virtual_memory()
            cpu_usage = psutil.cpu_percent(interval=0.5)
            
            c1, c2, c3 = st.columns(3)
            c1.metric("Uso de CPU", f"{cpu_usage}%")
            c2.metric("Uso de RAM", f"{memory.percent}%")
            c3.metric("RAM Livre", f"{memory.available / (1024**2):.2f} MB")
        except Exception as e:
            st.error(f"Erro ao acessar métricas: {e}")

# --- INICIALIZAÇÃO ---
if __name__ == "__main__":
    dashboard_page()