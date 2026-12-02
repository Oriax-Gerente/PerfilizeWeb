from decimal import Decimal, ROUND_HALF_UP


class MotorSubsidio:
    @staticmethod
    def calcular_subsidio(renda_familiar: Decimal, valor_imovel: Decimal, uf: str = "SP") -> dict:
        """Calcula a estimativa de subsídio do programa Minha Casa, Minha Vida."""
        renda = Decimal(str(renda_familiar))
        if renda > Decimal("5000.00"):
            return {
                "elegivel": False,
                "subsidio_estimado": Decimal("0.00"),
                "limite_teorico": Decimal("0.00"),
                "observacao": "Renda superior ao limite regulamentar para concessão de subsídio (acima de R$ 5.000,00).",
            }

        teto_teorico = Decimal("55000.00")
        fator_renda = max(Decimal("0.00"), (Decimal("5000.00") - renda) / Decimal("5000.00"))
        subsidio_estimado = (
            teto_teorico * (Decimal("0.40") + (Decimal("0.60") * fator_renda))
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        if subsidio_estimado > teto_teorico:
            subsidio_estimado = teto_teorico

        return {
            "elegivel": True,
            "subsidio_estimado": subsidio_estimado,
            "limite_teorico": teto_teorico,
            "observacao": "Estimativa sujeita à validação final da instituição financeira.",
        }
