"""
Plota a série de preços de todos os CSVs processados de um produto.

Uso:
    python src/plot.py suinos              # abre a janela do gráfico
    python src/plot.py milho milho.png     # salva em arquivo
"""
import glob
import os
import sys

import matplotlib.pyplot as plt
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROCESSED_DIR = os.path.join(ROOT, "data", "processed")


def plot_product(product, output=None):
    files = sorted(glob.glob(os.path.join(PROCESSED_DIR, product, "*_processed.csv")))
    if not files:
        print(f"Nenhum CSV em data/processed/{product} — rode src/convert.py antes.")
        return

    plt.figure(figsize=(10, 5))
    for filename in files:
        df = pd.read_csv(filename, sep=";", usecols=[0, 1])  # data e preço em R$
        df.columns = ["Data", "Preco"]
        df["Data"] = pd.to_datetime(df["Data"], dayfirst=True, errors="coerce")
        df["Preco"] = pd.to_numeric(df["Preco"], errors="coerce")
        df = df.dropna()
        label = os.path.basename(filename).replace("_processed.csv", "")
        plt.plot(df["Data"], df["Preco"], label=label)

    plt.xlabel("Data")
    plt.ylabel("Preço à vista (R$)")
    plt.title(f"Preços Cepea — {product}")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    if output:
        plt.savefig(output, dpi=120)
        print(f"Gráfico salvo em {output}")
    else:
        plt.show()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    plot_product(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
