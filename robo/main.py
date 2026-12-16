import sys
from pathlib import Path

from robo.modules.lote import main as processar_lote
from robo.modules.relatorios import exportar_lote, exportar_faturas


def processar_lotes():
    lotes = sorted(Path("dados/lotes").glob("*.csv"))

    modo = "w"

    for lote in lotes:
        print(f"\nProcessando {lote.name}")

        resultados = processar_lote(lote)

        if resultados is not None:
            exportar_lote(resultados, lote.stem, modo)
            modo = "a"

    print("\nProcessamento finalizado!")


def main():
    comando = sys.argv[1] if len(sys.argv) > 1 else "lote"

    if comando == "lote":
        processar_lotes()

    elif comando == "desktop":
        from robo.modules.desktop import main as executar_desktop
        executar_desktop()

    elif comando == "faturas":
        from robo.modules.faturas import ler_faturas
        ler_faturas()
        exportar_faturas()

    else:
        print("Comando inválido.")
        print("Comandos disponíveis: lote, desktop, faturas")


if __name__ == "__main__":
    main()