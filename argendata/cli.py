"""CLI de argendata: tablas en la terminal, sin notebook."""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

import pandas as pd

from argendata import __version__
from argendata import bcra
from argendata.bonos import bonos
from argendata.cedears import cedears
from argendata.dolar import dolar, dolar_historico
from argendata.exceptions import ArgendataError
from argendata.inflacion import inflacion
from argendata.riesgo import riesgo_pais_actual


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        if args.command is None:
            parser.print_help()
            return 0
        df = _run(args)
        _print_table(df, limit=args.limit, recientes=_usar_cola(args))
        return 0
    except ArgendataError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except BrokenPipeError:
        return 0


def _parser() -> argparse.ArgumentParser:
    comun = argparse.ArgumentParser(add_help=False)
    comun.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Máximo de filas a imprimir (default: 20). Usá 0 para todas.",
    )

    parser = argparse.ArgumentParser(
        prog="argendata",
        description="Datos financieros argentinos en la terminal.",
        parents=[comun],
    )
    parser.add_argument("--version", action="version", version=f"argendata {__version__}")
    sub = parser.add_subparsers(dest="command")

    p_dolar = sub.add_parser("dolar", help="Cotización actual del dólar", parents=[comun])
    p_dolar.add_argument(
        "casa",
        nargs="?",
        help="oficial, mep, ccl, blue, cripto, tarjeta o mayorista",
    )

    p_hist = sub.add_parser("historico", help="Histórico de una casa de dólar", parents=[comun])
    p_hist.add_argument("casa", help="oficial, mep, ccl, blue, cripto, tarjeta")
    p_hist.add_argument("--desde", help="YYYY-MM-DD")
    p_hist.add_argument("--hasta", help="YYYY-MM-DD")

    p_bcra = sub.add_parser("bcra", help="Variables del BCRA", parents=[comun])
    p_bcra.add_argument(
        "variable",
        nargs="?",
        default="reservas",
        help="reservas, base_monetaria, badlar, tamar, tasas o variables",
    )
    p_bcra.add_argument("--desde", help="YYYY-MM-DD")
    p_bcra.add_argument("--hasta", help="YYYY-MM-DD")

    p_inf = sub.add_parser(
        "inflacion",
        help="Inflación INDEC mensual e interanual",
        parents=[comun],
    )
    p_inf.add_argument("--desde", help="YYYY-MM-DD")
    p_inf.add_argument("--hasta", help="YYYY-MM-DD")
    p_inf.add_argument(
        "--tipo",
        default="ambas",
        choices=("ambas", "mensual", "interanual"),
    )

    sub.add_parser("riesgo", help="Último riesgo país", parents=[comun])

    p_ced = sub.add_parser("cedears", help="CEDEARs con ratio y precio", parents=[comun])
    p_ced.add_argument("--con-precio", action="store_true")

    p_bonos = sub.add_parser("bonos", help="Panel live de bonos", parents=[comun])
    p_bonos.add_argument("--letras", action="store_true", help="Incluye letras")

    return parser


def _run(args: argparse.Namespace) -> pd.DataFrame:
    if args.command == "dolar":
        return dolar(args.casa)
    if args.command == "historico":
        return dolar_historico(args.casa, desde=args.desde, hasta=args.hasta)
    if args.command == "bcra":
        variable = args.variable
        if variable == "variables":
            return bcra.variables()
        if variable == "tasas":
            return bcra.tasas(desde=args.desde, hasta=args.hasta)
        return bcra.serie(variable, desde=args.desde, hasta=args.hasta)
    if args.command == "inflacion":
        return inflacion(tipo=args.tipo, desde=args.desde, hasta=args.hasta)
    if args.command == "riesgo":
        return riesgo_pais_actual()
    if args.command == "cedears":
        return cedears(solo_con_precio=args.con_precio)
    if args.command == "bonos":
        return bonos(incluir_letras=args.letras)
    raise ArgendataError(f"Comando desconocido: {args.command}")


def _usar_cola(args: argparse.Namespace) -> bool:
    if args.command in {"historico", "inflacion"}:
        return True
    if args.command == "bcra" and getattr(args, "variable", None) != "variables":
        return True
    return False


def _print_table(df: pd.DataFrame, *, limit: int, recientes: bool = False) -> None:
    if df.empty:
        print("(sin datos)")
        return
    if limit == 0 or len(df) <= limit:
        vista = df
    elif recientes:
        vista = df.tail(limit)
    else:
        vista = df.head(limit)
    texto = vista.to_string(index=False, max_colwidth=42)
    print(texto)
    if limit and len(df) > limit:
        print(f"\n({len(df)} filas, mostrando {len(vista)}. Usá --limit 0 para ver todo.)")


if __name__ == "__main__":
    raise SystemExit(main())
