# argendata

Datos financieros argentinos en una línea de Python: dólar, BCRA, inflación INDEC, riesgo país, CEDEARs y bonos.

[![CI](https://github.com/nicolasortizzz/argendata/actions/workflows/ci.yml/badge.svg)](https://github.com/nicolasortizzz/argendata/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Estado](https://img.shields.io/badge/versi%C3%B3n-0.1.0-informational.svg)](CHANGELOG.md)

`argendata` devuelve `pandas.DataFrame` y habla con fuentes públicas. No pide API key.

> El paquete todavía no está publicado en PyPI. Mientras tanto: `pip install git+https://github.com/nicolasortizzz/argendata.git`

## Arranque en 30 segundos

```bash
pip install git+https://github.com/nicolasortizzz/argendata.git
```

```python
import argendata as ad

ad.dolar("mep")
ad.dolar_historico("blue", desde="2024-01-01")
ad.bcra.reservas()
ad.inflacion()
```

En la terminal:

```bash
argendata dolar
argendata dolar mep
argendata historico blue --desde 2024-01-01 --limit 10
argendata bcra reservas --desde 2026-01-01
argendata inflacion
```

## Qué incluye

| Función | Qué devuelve |
| --- | --- |
| `ad.dolar()` / `ad.dolar("mep")` | Cotización actual: oficial, MEP, CCL, blue, cripto, tarjeta, mayorista |
| `ad.dolar_historico("blue", desde=...)` | Serie diaria de una casa |
| `ad.brecha("blue", "oficial")` | Brecha porcentual entre dos casas |
| `ad.bcra.reservas()` | Reservas internacionales |
| `ad.bcra.base_monetaria()` | Base monetaria |
| `ad.bcra.tasas()` | BADLAR, TM20 y TAMAR |
| `ad.bcra.serie("cer")` | Cualquier alias o id de la API v4.0 |
| `ad.inflacion()` | IPC mensual e interanual |
| `ad.ipc()` | Índice IPC nacional, base dic-2016 = 100 |
| `ad.riesgo_pais()` | Serie de riesgo país |
| `ad.cedears()` | Padrón, ratio y último precio en pesos |
| `ad.cedear_historico("AAPL")` | Histórico del CEDEAR en BYMA |
| `ad.cedear_usd("AAPL")` | Subyacente en USD (`pip install 'argendata[yfinance]'`) |
| `ad.bonos()` | Panel live de bonos |
| `ad.bono_historico("AL30")` | Histórico de un bono |

Alias de dólar: `mep` = bolsa, `ccl` = contado con liquidación.

## Ejemplos

### Brecha MEP vs blue

```python
import argendata as ad

mep = ad.dolar_historico("mep", desde="2024-01-01")[["fecha", "venta"]]
blue = ad.dolar_historico("blue", desde="2024-01-01")[["fecha", "venta"]]
df = mep.merge(blue, on="fecha", suffixes=("_mep", "_blue"))
df["brecha_pct"] = (df["venta_blue"] / df["venta_mep"] - 1) * 100
print(df.tail())
```

El script [`examples/brecha_mep_blue.py`](examples/brecha_mep_blue.py) arma este gráfico:

![Dólar MEP vs blue y brecha](docs/brecha_mep_blue.png)

### Inflación y reservas

```python
import argendata as ad

ipc = ad.inflacion(desde="2024-01-01")
reservas = ad.bcra.reservas(desde="2024-01-01")
print(ipc.tail())
print(reservas.tail())
```

## Fuentes y atribución

Los datos siguen siendo de sus publicadores. `argendata` solo los ordena.

| Dato | Fuente | Notas |
| --- | --- | --- |
| Dólar actual | [DolarApi](https://dolarapi.com/docs/argentina/) | Cotizaciones en vivo |
| Dólar histórico | [ArgentinaDatos](https://argentinadatos.com/) | Series diarias por casa |
| BCRA | [API estadísticas v4.0](https://www.bcra.gob.ar/apis-banco-central/) | Oficial, sin token |
| Inflación / IPC | INDEC, vía [ArgentinaDatos](https://api.argentinadatos.com/v1/finanzas/indices/inflacion) | Mensual, interanual e índice |
| Riesgo país | [ArgentinaDatos](https://argentinadatos.com/) | EMBI Argentina |
| CEDEARs: ratios | Padrón Comafi/BYMA, vía [google-sheets-argento](https://github.com/ferminrp/google-sheets-argento) | Fallback: [cedears.com](https://cedears.com/) |
| CEDEARs y bonos: precios | [data912](https://data912.com/) | Panel live e histórico |
| CEDEAR subyacente USD | Yahoo Finance vía yfinance | Extra opcional |

Si usás estos datos en un producto, citá a la fuente original. Las APIs de terceros pueden cambiar o cortarse.

## Caché, timeouts y errores

```python
import argendata as ad

ad.set_timeout(10)
ad.clear_cache()
```

- Cotizaciones live: caché corta (~1 minuto).
- Series históricas: caché más larga.
- Errores: `FuenteError`, `CasaDesconocidaError`, `ParametroInvalidoError`.

## Instalación para desarrollar

```bash
git clone https://github.com/nicolasortizzz/argendata.git
cd argendata
python -m pip install -e ".[dev]"
pytest
```

Guía completa: [CONTRIBUTING.md](CONTRIBUTING.md).

## Roadmap y good first issues

Ideas acotadas para un primer PR:

1. **Formato de tabla del CLI**: alinear números y usar separador de miles.
2. **`ad.dolar_historico` multi-casa**: devolver un panel con una columna por casa.
3. **Feriados**: exponer `ad.feriados(año)` desde ArgentinaDatos.
4. **CER / UVA en una función corta**: `ad.bcra.cer()` y `ad.bcra.uva()`, hoy disponibles vía `ad.bcra.serie`.
5. **Notebook del ejemplo de brecha**: pasar `examples/brecha_mep_blue.py` a un `.ipynb`.
6. **TIR de bonos**: hoy hay precios, no flujos. Hace falta una fuente libre y estable de condiciones de emisión.

Todavía no hay:

- Cálculo de TIR, duration o paridad de bonos.
- Tipos de cambio distintos de USD, salvo lo que ya publica el BCRA.
- Garantía de SLA: son APIs públicas, a veces con un día de rezago.

## English

`argendata` is a small Python library for Argentine financial data. It returns pandas DataFrames and uses free public sources. No API key.

```python
import argendata as ad

ad.dolar("mep")                                  # current MEP quote
ad.dolar_historico("blue", desde="2024-01-01")   # blue dollar history
ad.bcra.reservas()                               # BCRA international reserves
ad.inflacion()                                   # INDEC monthly and yearly CPI
ad.riesgo_pais()
ad.cedears()
ad.bonos()
```

Install from GitHub until the PyPI release:

```bash
pip install git+https://github.com/nicolasortizzz/argendata.git
```

CLI: `argendata dolar`.

Data stays owned by the original publishers: DolarApi, ArgentinaDatos, BCRA, INDEC, data912, and the CEDEAR registry sources listed above. This project is MIT licensed and is not affiliated with those providers.

PyPI trusted publishing is wired in GitHub Actions, but **nothing is published yet**. Configure the `pypi` environment and the trusted publisher on PyPI before the first release.

## Licencia

MIT. Ver [LICENSE](LICENSE).
