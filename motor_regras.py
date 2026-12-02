from decimal import Decimal


class MotorRegrasMCMV:
    @staticmethod
    def determinar_faixa(renda_familiar: Decimal) -> dict:
        """Determina a faixa do MCMV com base na renda familiar bruta (regras 2026)."""
        renda = Decimal(str(renda_familiar))
        if renda <= Decimal("3200.00"):
            return {
                "faixa": "Faixa 1",
                "teto_imovel_padrao": Decimal("275000.00"),
                "permite_subsidio": True,
            }
        elif renda <= Decimal("5000.00"):
            return {
                "faixa": "Faixa 2",
                "teto_imovel_padrao": Decimal("275000.00"),
                "permite_subsidio": True,
            }
        elif renda <= Decimal("9600.00"):
            return {
                "faixa": "Faixa 3",
                "teto_imovel_padrao": Decimal("400000.00"),
                "permite_subsidio": False,
            }
        elif renda <= Decimal("13000.00"):
            return {
                "faixa": "Classe Média",
                "teto_imovel_padrao": Decimal("600000.00"),
                "permite_subsidio": False,
            }
        else:
            return {
                "faixa": "Fora do Programa (Acima do Teto)",
                "teto_imovel_padrao": Decimal("0.00"),
                "permite_subsidio": False,
            }
