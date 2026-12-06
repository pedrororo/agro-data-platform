"""
Converte as planilhas brutas do Cepea (data/raw/<produto>/*.xls|*.xlsx) em CSVs limpos
(data/processed/<produto>/*_processed.csv).

Uso:
    python src/convert.py            # todos os produtos
    python src/convert.py suinos     # só uma pasta
"""
import glob
import os
import subprocess
import sys
import tempfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw")
PROCESSED_DIR = os.path.join(ROOT, "data", "processed")

LIBREOFFICE = (
    r"C:\Program Files\LibreOffice\program\soffice.exe" if os.name == "nt" else "libreoffice"
)
# Filtro CSV do LibreOffice: separador ',', aspas '"', codificação UTF-8 (76)
CSV_FILTER = 'csv:Text - txt - csv (StarCalc):44,34,76'


def convert_to_csv(raw_files, out_dir):
    """Converte todos os arquivos em uma única chamada do LibreOffice (uma inicialização só)."""
    subprocess.run(
        [LIBREOFFICE, "--headless", "--convert-to", CSV_FILTER, "--outdir", out_dir, *raw_files],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )


def process_csv(csv_file, processed_file, skip_rows=3):
    df = pd.read_csv(
        csv_file,
        skiprows=skip_rows,
        encoding="utf-8",
        sep=",",
        decimal=",",      # decimais com vírgula
        thousands=".",
        engine="python",
    )
    df = df.dropna(how="all")
    df.to_csv(processed_file, index=False, encoding="utf-8", decimal=".", sep=";")


def process_product(product):
    raw_files = sorted(glob.glob(os.path.join(RAW_DIR, product, "*.xls*")))
    if not raw_files:
        print(f"Nenhum arquivo em data/raw/{product}")
        return

    out_dir = os.path.join(PROCESSED_DIR, product)
    os.makedirs(out_dir, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        try:
            convert_to_csv(raw_files, tmp)
        except subprocess.CalledProcessError as e:
            print(f"Erro ao converter {product}: {e.stderr.decode()}")
            return

        for raw_file in raw_files:
            name = os.path.splitext(os.path.basename(raw_file))[0]
            csv_file = os.path.join(tmp, name + ".csv")
            processed_file = os.path.join(out_dir, name + "_processed.csv")
            try:
                process_csv(csv_file, processed_file)
                print(f"{raw_file} -> {processed_file}")
            except Exception as e:
                print(f"Erro ao processar {raw_file}: {e}")


if __name__ == "__main__":
    products = sys.argv[1:] or sorted(
        d for d in os.listdir(RAW_DIR) if os.path.isdir(os.path.join(RAW_DIR, d))
    )
    for product in products:
        process_product(product)
