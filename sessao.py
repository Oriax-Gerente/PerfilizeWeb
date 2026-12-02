from datetime import datetime


def formatar_moeda_br(valor) -> str:
    """Formata número no padrão brasileiro: R$ 1.234,56."""
    try:
        num = float(valor)
    except (TypeError, ValueError):
        num = 0.0
    s = f"{num:,.2f}"
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


def formatar_numero_br(valor, decimais: int = 2) -> str:
    """Formata número decimal no padrão brasileiro (vírgula decimal, ponto milhar)."""
    try:
        num = float(valor)
    except (TypeError, ValueError):
        num = 0.0
    s = f"{num:,.{decimais}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


class SessaoGlobal:
    """
    Controlador central de estado da sessão do PERFILIZE Desk (Streamlit).
    Mantém dados do cliente, coparticipantes, imóvel, simulação e resultados.
    """

    def __init__(self):
        self.limpar_sessao()

    def limpar_sessao(self):
        self.cliente_ativo = {
            "id": None,
            "nome": "",
            "cpf": "",
            "pis": "",
            "nascimento": "",
            "rg": "",
            "estado_civil": "Solteiro(a)",
            "regime_bens": "Comunhão Parcial",
            "nome_mae": "",
            "nome_pai": "",
            "telefone": "",
            "email": "",
            "cep": "",
            "logradouro": "",
            "numero": "",
            "complemento": "",
            "bairro": "",
            "cidade": "",
            "uf": "SP",
            "tempo_residencia": "",
            "natureza_ocupacao": "CLT",
            "cargo": "",
            "data_admissao": "",
            "cnpj_empregador": "",
            "renda_bruta_titular": 0.0,
            "renda_informal_titular": 0.0,
            "saldo_fgts_titular": 0.0,
            "anos_fgts_titular": "",
            "total_dependentes": 1.0,
            "possui_imovel_municipio": "Não",
            "beneficiario_anterior_sfh_mcmv": "Não",
            "pep": "Não",
            "restricoes_credito": "Não",
            "destinacao_imovel": "Habitação Própria",
            "origem_renda_informal": "",
            "restricoes_anteriores_fgts": "",
            "pendencias_documentais": "",
            "comproponentes": [],
        }

        self.imovel_ativo = {
            "id": None,
            "empreendimento": "",
            "unidade": "",
            "valor": 0.0,
            "metragem": 0.0,
            "quartos": 1,
            "teto_aplicavel": 0.0,
        }

        self.parametros_simulacao = {
            "renda_familiar_bruta": 0.0,
            "valor_total_imovel": 0.0,
            "saldo_fgts_total": 0.0,
            "recursos_proprios": 0.0,
            "prazo_meses": 420,
            "prazo_obra_meses": 36,
            "sistema_amortizacao": "Tabela Price",
            "taxa_juros_anual": 0.045,
            "subsidio_calculado": 0.0,
            "perc_total_obra": 30.0,
            "perc_ato_sinal": 5.0,
            "perc_mensais_obra": 15.0,
            "qtd_meses_mensais_obra": 36,
            "perc_semestrais_anuais": 5.0,
            "qtd_semestrais_anuais": 6,
            "perc_parcela_chaves": 5.0,
        }

        self.resultado_processamento = {
            "parecer_tecnico": "",
            "enquadramento_status": "Pendente",
            "tabela_parcelas": [],
            "resumo_fluxo": {},
        }

    def adicionar_comproponente(self, comprop_dict: dict):
        if isinstance(comprop_dict, dict):
            self.cliente_ativo["comproponentes"].append(comprop_dict)

    def limpar_comproponentes(self):
        self.cliente_ativo["comproponentes"] = []

    def calcular_renda_familiar_total(self) -> float:
        renda_titular = float(self.cliente_ativo.get("renda_bruta_titular", 0.0))
        renda_informal = float(self.cliente_ativo.get("renda_informal_titular", 0.0))
        renda_comproponentes = sum(
            float(p.get("renda_comprovada", p.get("renda", 0.0)))
            for p in self.cliente_ativo.get("comproponentes", [])
        )
        total = renda_titular + renda_informal + renda_comproponentes
        self.parametros_simulacao["renda_familiar_bruta"] = total
        return total

    def calcular_fgts_total(self) -> float:
        fgts_titular = float(self.cliente_ativo.get("saldo_fgts_titular", 0.0))
        fgts_comproponentes = sum(
            float(p.get("saldo_fgts", p.get("fgts", 0.0)))
            for p in self.cliente_ativo.get("comproponentes", [])
        )
        total = fgts_titular + fgts_comproponentes
        self.parametros_simulacao["saldo_fgts_total"] = total
        return total

    def obter_contexto_completo(self) -> dict:
        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "cliente_ativo": self.cliente_ativo,
            "renda_familiar_total": self.calcular_renda_familiar_total(),
            "fgts_total": self.calcular_fgts_total(),
            "imovel_ativo": self.imovel_ativo,
            "parametros_simulacao": self.parametros_simulacao,
            "resultado_processamento": self.resultado_processamento,
        }


def obter_sessao() -> SessaoGlobal:
    """Retorna a instância de SessaoGlobal armazenada no st.session_state."""
    import streamlit as st
    if "perfilize_sessao" not in st.session_state:
        st.session_state["perfilize_sessao"] = SessaoGlobal()
    return st.session_state["perfilize_sessao"]
