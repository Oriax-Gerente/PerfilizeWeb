from decimal import Decimal
import json
import pandas as pd
import streamlit as st

from engines.motor_regras import MotorRegrasMCMV
from engines.motor_subsidio import MotorSubsidio
from engines.motor_amortizacao import MotorAmortizacao
from utils.sessao import obter_sessao, formatar_moeda_br, formatar_numero_br
from utils.pdf_export import gerar_pdf_atendimento

st.set_page_config(
    page_title="PERFILIZE Desk — Atendimento & Simulação MCMV",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .stApp {
            background-color: #0E1117;
            color: #FAFAFA;
        }
        .header-banner {
            background: linear-gradient(90deg, #161B22 0%, #1F2937 100%);
            border-left: 5px solid #10B981;
            padding: 16px 22px;
            border-radius: 8px;
            margin-bottom: 18px;
        }
        .header-title {
            font-size: 1.55rem;
            font-weight: 700;
            color: #FFFFFF;
            margin: 0;
        }
        .header-sub {
            font-size: 0.9rem;
            color: #9CA3AF;
            margin-top: 4px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

sessao = obter_sessao()
cli = sessao.cliente_ativo
imo = sessao.imovel_ativo
sim = sessao.parametros_simulacao

st.markdown(
    """
    <div class="header-banner">
        <div class="header-title">🏢 PERFILIZE DESK — Atendimento, Enquadramento MCMV & Simulação</div>
        <div class="header-sub">Fluxo unificado de qualificação de clientes, composição de renda, subsídio, amortização (Price / SAC) e proposta comercial</div>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("### ⚙️ Controles da Sessão")
    if st.button("🔄 Novo Atendimento (Limpar Dados)", use_container_width=True):
        sessao.limpar_sessao()
        st.rerun()

    st.divider()
    st.markdown("### 📊 Resumo em Tempo Real")
    renda_total = sessao.calcular_renda_familiar_total()
    fgts_total = sessao.calcular_fgts_total()
    st.metric("Renda Familiar Total", formatar_moeda_br(renda_total))
    st.metric("FGTS Total Composição", formatar_moeda_br(fgts_total))
    st.metric("Valor do Imóvel", formatar_moeda_br(sim["valor_total_imovel"]))

abas = st.tabs([
    "1️⃣ Cliente & Composição",
    "2️⃣ Imóvel & Enquadramento",
    "3️⃣ Simulação & Fluxo",
    "4️⃣ Parecer & Exportação",
])

# ==============================================================================
# ABA 1: CLIENTE, COMPLIANCE & COPARTICIPANTES
# ==============================================================================
with abas[0]:
    st.subheader("Dados do Proponente Titular")
    c1, c2, c3 = st.columns(3)
    with c1:
        cli["nome"] = st.text_input("Nome Completo", value=cli["nome"])
        cli["cpf"] = st.text_input("CPF", value=cli["cpf"])
        cli["telefone"] = st.text_input("Telefone / WhatsApp", value=cli["telefone"])
    with c2:
        estados_civis = ["Solteiro(a)", "Casado(a)", "União Estável", "Divorciado(a)", "Viúvo(a)"]
        idx_ec = estados_civis.index(cli["estado_civil"]) if cli["estado_civil"] in estados_civis else 0
        cli["estado_civil"] = st.selectbox("Estado Civil", estados_civis, index=idx_ec)
        cli["natureza_ocupacao"] = st.selectbox(
            "Natureza da Ocupação",
            ["CLT", "Autônomo / Informal", "Empresário / PJ", "Servidor Público", "Aposentado / Pensionista"],
            index=0,
        )
        cli["uf"] = st.selectbox(
            "UF do Imóvel / Atendimento",
            ["SP", "RJ", "MG", "PR", "SC", "RS", "BA", "PE", "CE", "GO", "DF"],
            index=0,
        )
    with c3:
        cli["renda_bruta_titular"] = st.number_input(
            "Renda Bruta Comprovada Titular (R$)",
            min_value=0.0,
            step=100.0,
            value=float(cli["renda_bruta_titular"]),
            format="%.2f",
        )
        cli["renda_informal_titular"] = st.number_input(
            "Renda Informal / Variável Titular (R$)",
            min_value=0.0,
            step=100.0,
            value=float(cli["renda_informal_titular"]),
            format="%.2f",
        )
        cli["saldo_fgts_titular"] = st.number_input(
            "Saldo FGTS Titular (R$)",
            min_value=0.0,
            step=500.0,
            value=float(cli["saldo_fgts_titular"]),
            format="%.2f",
        )

    st.markdown("#### Compliance & Critérios Regulatórios (MCMV / CEF)")
    r1, r2, r3, r4 = st.columns(4)
    with r1:
        cli["total_dependentes"] = st.number_input(
            "Total de Dependentes",
            min_value=0.0,
            max_value=15.0,
            step=1.0,
            value=float(cli["total_dependentes"]),
        )
    with r2:
        cli["possui_imovel_municipio"] = st.selectbox(
            "Imóvel no Município?",
            ["Não", "Sim"],
            index=0 if cli["possui_imovel_municipio"] == "Não" else 1,
        )
    with r3:
        cli["beneficiario_anterior_sfh_mcmv"] = st.selectbox(
            "Beneficiário Anterior SFH/MCMV?",
            ["Não", "Sim"],
            index=0 if cli["beneficiario_anterior_sfh_mcmv"] == "Não" else 1,
        )
    with r4:
        cli["restricoes_credito"] = st.selectbox(
            "Restrições de Crédito?",
            ["Não", "Sim"],
            index=0 if cli["restricoes_credito"] == "Não" else 1,
        )

    st.divider()
    st.subheader("Coparticipantes / Composição de Renda")
    with st.form("form_coparticipante", clear_on_submit=True):
        p1, p2, p3, p4 = st.columns([3, 2, 2, 2])
        with p1:
            nome_cop = st.text_input("Nome do Coparticipante")
        with p2:
            parentesco_cop = st.selectbox(
                "Vínculo",
                ["Cônjuge / Companheiro(a)", "Pai / Mãe", "Filho(a)", "Irmão(ã)", "Outro"],
            )
        with p3:
            renda_cop = st.number_input("Renda Bruta (R$)", min_value=0.0, step=100.0, format="%.2f")
        with p4:
            fgts_cop = st.number_input("Saldo FGTS (R$)", min_value=0.0, step=500.0, format="%.2f")
        add_cop = st.form_submit_button("➕ Adicionar Coparticipante")
        if add_cop and nome_cop.strip():
            sessao.adicionar_comproponente({
                "nome": nome_cop.strip(),
                "vinculo": parentesco_cop,
                "renda_comprovada": float(renda_cop),
                "saldo_fgts": float(fgts_cop),
            })
            st.rerun()

    if cli["comproponentes"]:
        df_cop = pd.DataFrame(cli["comproponentes"])
        df_cop_exib = df_cop.copy()
        df_cop_exib["renda_comprovada"] = df_cop_exib["renda_comprovada"].apply(formatar_moeda_br)
        df_cop_exib["saldo_fgts"] = df_cop_exib["saldo_fgts"].apply(formatar_moeda_br)
        st.dataframe(df_cop_exib, use_container_width=True, hide_index=True)
        if st.button("🗑️ Remover Todos os Coparticipantes"):
            sessao.limpar_comproponentes()
            st.rerun()

# ==============================================================================
# ABA 2: IMÓVEL & ENQUADRAMENTO MCMV / SUBSÍDIO
# ==============================================================================
with abas[1]:
    st.subheader("Dados do Imóvel e Enquadramento")
    i1, i2, i3 = st.columns(3)
    with i1:
        imo["empreendimento"] = st.text_input("Empreendimento", value=imo["empreendimento"])
        imo["unidade"] = st.text_input("Unidade / Torre", value=imo["unidade"])
    with i2:
        valor_imovel_input = st.number_input(
            "Valor Total do Imóvel (R$)",
            min_value=0.0,
            step=5000.0,
            value=float(sim["valor_total_imovel"]),
            format="%.2f",
        )
        imo["valor"] = valor_imovel_input
        sim["valor_total_imovel"] = valor_imovel_input
    with i3:
        imo["metragem"] = st.number_input(
            "Área Privativa (m²)",
            min_value=0.0,
            step=1.0,
            value=float(imo["metragem"]),
            format="%.2f",
        )
        imo["quartos"] = st.number_input(
            "Dormitórios",
            min_value=1,
            max_value=6,
            step=1,
            value=int(imo["quartos"]),
        )

    renda_fam_dec = Decimal(str(sessao.calcular_renda_familiar_total()))
    valor_imo_dec = Decimal(str(sim["valor_total_imovel"]))

    info_faixa = MotorRegrasMCMV.determinar_faixa(renda_fam_dec)
    info_sub = MotorSubsidio.calcular_subsidio(renda_fam_dec, valor_imo_dec, uf=cli["uf"])
    sim["subsidio_calculado"] = float(info_sub["subsidio_estimado"])
    imo["teto_aplicavel"] = float(info_faixa["teto_imovel_padrao"])

    st.divider()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Faixa Enquadramento", info_faixa["faixa"])
    m2.metric("Teto Padrão do Imóvel", formatar_moeda_br(info_faixa["teto_imovel_padrao"]))
    m3.metric("Subsídio Estimado", formatar_moeda_br(info_sub["subsidio_estimado"]))
    excede_teto = valor_imo_dec > info_faixa["teto_imovel_padrao"] and info_faixa["teto_imovel_padrao"] > 0
    m4.metric("Status do Teto", "Acima do Teto" if excede_teto else "Dentro do Teto")

    st.info(info_sub["observacao"])

# ==============================================================================
# ABA 3: SIMULAÇÃO DE FINANCIAMENTO & FLUXO DE OBRA
# ==============================================================================
with abas[2]:
    st.subheader("Parâmetros de Financiamento e Entrada")
    s1, s2, s3, s4 = st.columns(4)
    with s1:
        sim["recursos_proprios"] = st.number_input(
            "Recursos Próprios / Ato / Parcelamento (R$)",
            min_value=0.0,
            step=1000.0,
            value=float(sim["recursos_proprios"]),
            format="%.2f",
        )
    with s2:
        sim["prazo_meses"] = st.number_input(
            "Prazo de Financiamento (Meses)",
            min_value=12,
            max_value=420,
            step=12,
            value=int(sim["prazo_meses"]),
        )
    with s3:
        sim["sistema_amortizacao"] = st.selectbox(
            "Sistema de Amortização",
            ["Tabela Price", "SAC"],
            index=0 if sim["sistema_amortizacao"] == "Tabela Price" else 1,
        )
    with s4:
        taxa_pct = st.number_input(
            "Taxa de Juros Anual (% a.a.)",
            min_value=0.0,
            max_value=25.0,
            step=0.25,
            value=float(Decimal(str(sim["taxa_juros_anual"])) * Decimal("100")),
            format="%.2f",
        )
        sim["taxa_juros_anual"] = float(Decimal(str(taxa_pct)) / Decimal("100"))

    fgts_total_float = sessao.calcular_fgts_total()
    subsidio_float = float(sim["subsidio_calculado"])
    valor_total_float = float(sim["valor_total_imovel"])
    recursos_float = float(sim["recursos_proprios"])

    valor_financiado = max(0.0, valor_total_float - subsidio_float - fgts_total_float - recursos_float)

    taxa_mensal_pct = float(MotorAmortizacao.taxa_mensal_efetiva(Decimal(str(sim["taxa_juros_anual"])))) * 100

    f1, f2, f3 = st.columns(3)
    f1.metric("Subsídio + FGTS + Rec. Próprios", formatar_moeda_br(subsidio_float + fgts_total_float + recursos_float))
    f2.metric("Valor Líquido a Financiar", formatar_moeda_br(valor_financiado))
    f3.metric("Taxa Mensal Equivalente", f"{formatar_numero_br(taxa_mensal_pct, 4)}% a.m.")

    if sim["sistema_amortizacao"] == "Tabela Price":
        res_sim = MotorAmortizacao.simular_price(
            Decimal(str(valor_financiado)),
            Decimal(str(sim["taxa_juros_anual"])),
            int(sim["prazo_meses"]),
        )
    else:
        res_sim = MotorAmortizacao.simular_sac(
            Decimal(str(valor_financiado)),
            Decimal(str(sim["taxa_juros_anual"])),
            int(sim["prazo_meses"]),
        )

    p1, p2, p3 = st.columns(3)
    p1.metric("1ª Prestação Estimada", formatar_moeda_br(res_sim["parcela_inicial"]))
    p2.metric("Última Prestação Estimada", formatar_moeda_br(res_sim["parcela_final"]))
    p3.metric("Total de Juros Estimado", formatar_moeda_br(res_sim["total_juros"]))

    if res_sim["cronograma"]:
        df_cron = pd.DataFrame(res_sim["cronograma"])
        df_exib = df_cron.copy()
        for col in ["Prestação (R$)", "Amortização (R$)", "Juros (R$)", "Saldo Devedor (R$)"]:
            df_exib[col] = df_exib[col].apply(formatar_moeda_br)
        st.dataframe(df_exib, use_container_width=True, hide_index=True)

# ==============================================================================
# ABA 4: PARECER TÉCNICO & EXPORTAÇÃO JSON
# ==============================================================================
with abas[3]:
    st.subheader("Parecer Consolidado do Atendimento")
    contexto = sessao.obter_contexto_completo()
    renda_t = contexto["renda_familiar_total"]
    fgts_t = contexto["fgts_total"]
    faixa_atual = MotorRegrasMCMV.determinar_faixa(Decimal(str(renda_t)))
    sub_atual = MotorSubsidio.calcular_subsidio(
        Decimal(str(renda_t)),
        Decimal(str(sim["valor_total_imovel"])),
        cli["uf"],
    )

    alertas = []
    if cli["possui_imovel_municipio"] == "Sim":
        alertas.append("Possui imóvel no município (verificar elegibilidade SFH/MCMV).")
    if cli["beneficiario_anterior_sfh_mcmv"] == "Sim":
        alertas.append("Beneficiário anterior de SFH/MCMV (verificar bloqueio de novo benefício).")
    if cli["restricoes_credito"] == "Sim":
        alertas.append("Possui restrições de crédito declaradas (regularização prévia recomendada).")

    if alertas:
        mensagem_alerta = "⚠️ Pontos de Atenção / Compliance:\n- " + "\n- ".join(alertas)
        st.warning(mensagem_alerta)
    else:
        st.success("✅ Sem alertas impeditivos declarados no pré-atendimento.")

    resumo_texto = (
        f"Proponente: {cli['nome'] or 'Não informado'} | CPF: {cli['cpf'] or 'Não informado'}\n"
        f"Renda Familiar Total: {formatar_moeda_br(renda_t)} | Enquadramento: {faixa_atual['faixa']}\n"
        f"Subsídio Estimado: {formatar_moeda_br(sub_atual['subsidio_estimado'])} | FGTS Total: {formatar_moeda_br(fgts_t)}\n"
        f"Imóvel: {imo['empreendimento'] or 'Não informado'} ({imo['unidade'] or '-'}) — {formatar_moeda_br(sim['valor_total_imovel'])}\n"
        f"Valor a Financiar: {formatar_moeda_br(valor_financiado)} ({sim['sistema_amortizacao']}, {sim['prazo_meses']} meses)"
    )
    st.code(resumo_texto, language="text")

    moedas_pdf = {
        "renda_familiar": formatar_moeda_br(renda_t),
        "fgts_total": formatar_moeda_br(fgts_t),
        "valor_imovel": formatar_moeda_br(sim["valor_total_imovel"]),
        "faixa": faixa_atual["faixa"],
        "subsidio": formatar_moeda_br(sub_atual["subsidio_estimado"]),
        "valor_financiado": formatar_moeda_br(valor_financiado),
        "parcela_inicial": formatar_moeda_br(res_sim["parcela_inicial"]),
        "parcela_final": formatar_moeda_br(res_sim["parcela_final"]),
        "total_juros": formatar_moeda_br(res_sim["total_juros"]),
    }
    pdf_bytes = gerar_pdf_atendimento(contexto, resumo_texto, alertas, moedas_pdf)
    nome_base = (cli["nome"] or "cliente").strip().lower().replace(" ", "_")
    st.download_button(
        label="📄 Baixar Ficha e Parecer em PDF (.pdf)",
        data=pdf_bytes,
        file_name=f"parecer_{nome_base}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
