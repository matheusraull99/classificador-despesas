# -*- coding: utf-8 -*-
"""Gera uma amostra CSV da base fictícia (seed fixa) para inspeção manual.

Uso: python dados/gerar_amostra.py
"""

import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from classificador.base import gerar_base  # noqa: E402

DESTINO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "amostra_despesas.csv")


def main(linhas=60):
    """Escreve as primeiras `linhas` despesas do mês 1 em CSV."""
    _, mes1, _ = gerar_base()
    campos = ["id", "competencia", "cnpj", "fornecedor", "descricao", "valor",
              "conta_correta", "centro_correto"]
    with open(DESTINO, "w", newline="", encoding="utf-8") as arq:
        escritor = csv.DictWriter(arq, fieldnames=campos)
        escritor.writeheader()
        for despesa in mes1[:linhas]:
            escritor.writerow(despesa.para_dict())
    print("[OK] {} linhas gravadas em {}".format(min(linhas, len(mes1)), DESTINO))


if __name__ == "__main__":
    main()
