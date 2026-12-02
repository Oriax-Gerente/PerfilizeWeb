from decimal import Decimal, ROUND_HALF_UP


class MotorAmortizacao:
    @staticmethod
    def taxa_mensal_efetiva(taxa_anual_decimal: Decimal) -> Decimal:
        """Converte taxa anual nominal/efetiva (ex.: 0.045 para 4,5% a.a.) em taxa mensal equivalente."""
        one = Decimal("1")
        exp = Decimal("1") / Decimal("12")
        val = float(one + taxa_anual_decimal) ** float(exp) - 1.0
        return Decimal(str(val))

    @staticmethod
    def simular_price(valor_financiado: Decimal, taxa_anual: Decimal, prazo_meses: int) -> dict:
        """Simula financiamento pela Tabela Price (parcelas fixas de amortização + juros)."""
        pv = max(Decimal("0.00"), Decimal(str(valor_financiado)))
        n = max(1, int(prazo_meses))
        if pv == Decimal("0.00"):
            return {
                "sistema": "Tabela Price",
                "parcela_inicial": Decimal("0.00"),
                "parcela_final": Decimal("0.00"),
                "total_juros": Decimal("0.00"),
                "total_pago": Decimal("0.00"),
                "cronograma": [],
            }

        i = MotorAmortizacao.taxa_mensal_efetiva(Decimal(str(taxa_anual)))
        if i == Decimal("0"):
            pmt = (pv / Decimal(n)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            fator = (Decimal("1") + i) ** n
            pmt = (pv * (i * fator) / (fator - Decimal("1"))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        saldo = pv
        total_juros = Decimal("0.00")
        total_pago = Decimal("0.00")
        cronograma = []

        for mes in range(1, n + 1):
            juros = (saldo * i).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if mes == n:
                amortizacao = saldo
                parcela = (amortizacao + juros).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            else:
                amortizacao = (pmt - juros).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                if amortizacao > saldo:
                    amortizacao = saldo
                parcela = (amortizacao + juros).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

            saldo = max(Decimal("0.00"), (saldo - amortizacao).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            total_juros += juros
            total_pago += parcela

            if mes <= 24 or mes in (36, 60, 120, 240, 360, n):
                cronograma.append({
                    "Mês": mes,
                    "Prestação (R$)": float(parcela),
                    "Amortização (R$)": float(amortizacao),
                    "Juros (R$)": float(juros),
                    "Saldo Devedor (R$)": float(saldo),
                })

        return {
            "sistema": "Tabela Price",
            "parcela_inicial": Decimal(str(cronograma[0]["Prestação (R$)"])) if cronograma else pmt,
            "parcela_final": Decimal(str(cronograma[-1]["Prestação (R$)"])) if cronograma else pmt,
            "total_juros": total_juros.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            "total_pago": total_pago.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            "cronograma": cronograma,
        }

    @staticmethod
    def simular_sac(valor_financiado: Decimal, taxa_anual: Decimal, prazo_meses: int) -> dict:
        """Simula financiamento pelo Sistema de Amortização Constante (SAC)."""
        pv = max(Decimal("0.00"), Decimal(str(valor_financiado)))
        n = max(1, int(prazo_meses))
        if pv == Decimal("0.00"):
            return {
                "sistema": "SAC",
                "parcela_inicial": Decimal("0.00"),
                "parcela_final": Decimal("0.00"),
                "total_juros": Decimal("0.00"),
                "total_pago": Decimal("0.00"),
                "cronograma": [],
            }

        i = MotorAmortizacao.taxa_mensal_efetiva(Decimal(str(taxa_anual)))
        amort_base = (pv / Decimal(n)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        saldo = pv
        total_juros = Decimal("0.00")
        total_pago = Decimal("0.00")
        cronograma = []

        for mes in range(1, n + 1):
            juros = (saldo * i).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            amortizacao = saldo if mes == n else min(amort_base, saldo)
            parcela = (amortizacao + juros).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            saldo = max(Decimal("0.00"), (saldo - amortizacao).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            total_juros += juros
            total_pago += parcela

            if mes <= 24 or mes in (36, 60, 120, 240, 360, n):
                cronograma.append({
                    "Mês": mes,
                    "Prestação (R$)": float(parcela),
                    "Amortização (R$)": float(amortizacao),
                    "Juros (R$)": float(juros),
                    "Saldo Devedor (R$)": float(saldo),
                })

        return {
            "sistema": "SAC",
            "parcela_inicial": Decimal(str(cronograma[0]["Prestação (R$)"])) if cronograma else Decimal("0.00"),
            "parcela_final": Decimal(str(cronograma[-1]["Prestação (R$)"])) if cronograma else Decimal("0.00"),
            "total_juros": total_juros.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            "total_pago": total_pago.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            "cronograma": cronograma,
        }
