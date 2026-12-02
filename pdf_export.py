from io import BytesIO
from datetime import datetime


def _escapar_pdf(texto: str) -> str:
    """Escapa caracteres especiais e converte para Latin-1 compatível com PDF Type1."""
    if texto is None:
        return ""
    s = str(texto)
    substituicoes = {
        "–": "-",
        "—": "-",
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "•": "-",
    }
    for k, v in substituicoes.items():
        s = s.replace(k, v)
    s_latin = s.encode("latin-1", errors="replace").decode("latin-1")
    return s_latin.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _quebrar_linhas(texto: str, max_chars: int = 88) -> list[str]:
    linhas = []
    for paragrafo in str(texto).splitlines():
        if not paragrafo.strip():
            linhas.append("")
            continue
        palavras = paragrafo.split(" ")
        atual = ""
        for p in palavras:
            teste = f"{atual} {p}".strip()
            if len(teste) <= max_chars:
                atual = teste
            else:
                if atual:
                    linhas.append(atual)
                atual = p
        if atual:
            linhas.append(atual)
    return linhas


def gerar_pdf_atendimento(contexto: dict, resumo_texto: str, alertas: list[str], moedas: dict) -> bytes:
    """Gera um PDF válido de ficha de atendimento / parecer imobiliário."""
    cli = contexto.get("cliente_ativo", {})
    imo = contexto.get("imovel_ativo", {})
    sim = contexto.get("parametros_simulacao", {})
    data_hora = contexto.get("timestamp") or datetime.now().strftime("%d/%m/%Y %H:%M")

    blocos = [
        "PERFILIZE DESK - FICHA DE ATENDIMENTO E PARECER TECNICO",
        f"Gerado em: {data_hora}",
        "-" * 82,
        "1. DADOS DO PROPONENTE E COMPOSICAO",
        f"Nome: {cli.get('nome') or 'Nao informado'}   |   CPF: {cli.get('cpf') or 'Nao informado'}",
        f"Telefone: {cli.get('telefone') or 'Nao informado'}   |   UF: {cli.get('uf') or 'SP'}",
        f"Estado Civil: {cli.get('estado_civil') or '-'}   |   Ocupacao: {cli.get('natureza_ocupacao') or '-'}",
        f"Renda Familiar Total: {moedas.get('renda_familiar', 'R$ 0,00')}   |   FGTS Total: {moedas.get('fgts_total', 'R$ 0,00')}",
        "",
        "2. IMOVEL E ENQUADRAMENTO",
        f"Empreendimento: {imo.get('empreendimento') or 'Nao informado'}   |   Unidade: {imo.get('unidade') or '-'}",
        f"Valor do Imovel: {moedas.get('valor_imovel', 'R$ 0,00')}   |   Faixa: {moedas.get('faixa', '-')}",
        f"Subsidio Estimado: {moedas.get('subsidio', 'R$ 0,00')}",
        "",
        "3. SIMULACAO DE FINANCIAMENTO",
        f"Valor a Financiar: {moedas.get('valor_financiado', 'R$ 0,00')}",
        f"Sistema: {sim.get('sistema_amortizacao', 'Tabela Price')}   |   Prazo: {sim.get('prazo_meses', 420)} meses",
        f"1a Prestacao: {moedas.get('parcela_inicial', 'R$ 0,00')}   |   Ultima Prestacao: {moedas.get('parcela_final', 'R$ 0,00')}",
        f"Total de Juros Estimado: {moedas.get('total_juros', 'R$ 0,00')}",
        "",
        "4. COMPLIANCE E OBSERVACOES",
    ]

    if alertas:
        for a in alertas:
            blocos.append(f"[ATENCAO] {a}")
    else:
        blocos.append("[OK] Sem alertas impeditivos declarados no pre-atendimento.")

    blocos.append("")
    blocos.append("5. RESUMO CONSOLIDADO")
    blocos.extend(_quebrar_linhas(resumo_texto, max_chars=84))

    linhas_finais = []
    for b in blocos:
        linhas_finais.extend(_quebrar_linhas(b, max_chars=88))

    stream_cmds = ["BT", "/F1 10 Tf", "45 795 Td", "14 TL"]
    for idx, linha in enumerate(linhas_finais[:48]):
        escapada = _escapar_pdf(linha)
        if idx == 0:
            stream_cmds.append(f"/F2 13 Tf ({escapada}) Tj /F1 10 Tf T*")
        else:
            stream_cmds.append(f"({escapada}) Tj T*")
    stream_cmds.append("ET")
    content_stream = "\n".join(stream_cmds).encode("latin-1", errors="replace")

    buf = BytesIO()
    buf.write(b"%PDF-1.4\n")

    offsets = [0]
    def write_obj(obj_id: int, body: bytes):
        offsets.append(buf.tell())
        buf.write(f"{obj_id} 0 obj\n".encode("latin-1"))
        buf.write(body)
        if not body.endswith(b"\n"):
            buf.write(b"\n")
        buf.write(b"endobj\n")

    write_obj(1, b"<< /Type /Catalog /Pages 2 0 R >>")
    write_obj(2, b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    write_obj(
        3,
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> "
        b"/Contents 6 0 R >>",
    )
    write_obj(4, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    write_obj(5, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
    write_obj(
        6,
        f"<< /Length {len(content_stream)} >>\nstream\n".encode("latin-1")
        + content_stream
        + b"\nendstream",
    )

    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("latin-1"))

    buf.write(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return buf.getvalue()
