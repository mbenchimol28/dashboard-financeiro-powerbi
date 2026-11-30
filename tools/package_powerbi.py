"""Package the fictional report with its public CSV snapshot inside Power Query."""
from base64 import b64encode
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile
import zlib


def package(source, destination):
    tables = ("fTransacoes", "fFaturas", "dContas")
    model = "powerbi/FinancasMichel.SemanticModel/definition/tables/"
    with ZipFile(source) as original, TemporaryDirectory() as workspace:
        stage = Path(workspace)
        script = stage / "gerar_dados.py"
        script.write_bytes(original.read("gerar_dados.py"))
        subprocess.run([sys.executable, str(script)], check=True)
        replacements = {}
        for table in tables:
            csv = f"{table}.csv"
            raw = original.read("powerbi/" + csv)
            if raw.decode("utf-8-sig").splitlines() != (stage / "powerbi" / csv).read_text(encoding="utf-8-sig").splitlines():
                raise ValueError(f"{csv} diverge da geração fictícia de referência.")
            compressor = zlib.compressobj(level=9, wbits=-15)
            snapshot = b64encode(compressor.compress(raw) + compressor.flush()).decode("ascii")
            embedded = f'Binary.Decompress(Binary.FromText("{snapshot}", BinaryEncoding.Base64), Compression.Deflate)'
            name = model + table + ".tmdl"
            text = original.read(name).decode("utf-8-sig")
            lookup = f'File.Contents(PastaDados & "{csv}")'
            if text.count(lookup) != 1:
                raise ValueError(f"Consulta de origem inesperada em {name}.")
            replacements[name] = text.replace(lookup, embedded).encode("utf-8")
        completed = stage / "power-bi.zip"
        with ZipFile(completed, "w", compression=ZIP_DEFLATED) as output:
            for name in original.namelist():
                if not name.endswith("/"):
                    output.writestr(name, replacements.get(name) or original.read(name))
        shutil.copyfile(completed, destination)


if __name__ == "__main__":
    package(*sys.argv[1:])
