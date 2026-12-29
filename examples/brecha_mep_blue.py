"""Grafica la brecha entre dólar blue y MEP.

Uso:
    pip install 'argendata[charts]'
    python examples/brecha_mep_blue.py
"""

from __future__ import annotations

from pathlib import Path

import argendata as ad

DESDE = "2024-01-01"
SALIDA = Path(__file__).with_name("brecha_mep_blue.png")


def main() -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise SystemExit(
            "Este ejemplo necesita matplotlib. Instalalo con: pip install 'argendata[charts]'"
        ) from exc

    mep = ad.dolar_historico("mep", desde=DESDE)[["fecha", "venta"]].rename(
        columns={"venta": "mep"}
    )
    blue = ad.dolar_historico("blue", desde=DESDE)[["fecha", "venta"]].rename(
        columns={"venta": "blue"}
    )
    df = mep.merge(blue, on="fecha", how="inner")
    df["brecha_pct"] = (df["blue"] / df["mep"] - 1.0) * 100.0

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(10, 7), sharex=True, gridspec_kw={"height_ratios": [2, 1]}
    )
    ax1.plot(df["fecha"], df["mep"], label="MEP", color="#1f4e79")
    ax1.plot(df["fecha"], df["blue"], label="Blue", color="#c0392b")
    ax1.set_ylabel("ARS por USD")
    ax1.set_title("Dólar MEP vs blue")
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    ax2.plot(df["fecha"], df["brecha_pct"], color="#6c3483")
    ax2.axhline(0, color="black", linewidth=0.8)
    ax2.set_ylabel("Brecha blue/MEP (%)")
    ax2.set_xlabel("Fecha")
    ax2.grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(SALIDA, dpi=140)
    print(f"Filas: {len(df)}")
    print(df.tail(3).to_string(index=False))
    print(f"Gráfico: {SALIDA}")


if __name__ == "__main__":
    main()
