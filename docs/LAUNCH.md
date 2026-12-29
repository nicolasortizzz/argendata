# Lanzamiento legítimo de argendata

Este documento es una guía para presentar el proyecto. No incluye bots, estrellas compradas, descargas artificiales, ni mensajes masivos a usuarios de GitHub.

Publicá solo cuando:

1. El README, los tests y el ejemplo de brecha estén en `main`.
2. Hayas corrido vos mismo `ad.dolar("mep")` y `ad.bcra.reservas()`.
3. El paquete esté en PyPI **o** el post diga claramente que se instala desde GitHub.

Respondé comentarios. No pidas estrellas como condición. Un post por comunidad, con el contexto de esa comunidad.

## Awesome lists

Pedí inclusión solo si el repo ya tiene README, licencia, tests y un ejemplo usable. Seguí el CONTRIBUTING de cada lista. No abras el mismo PR en diez listas el mismo día.

| Lista | Por qué encaja | Cómo proponer |
| --- | --- | --- |
| [awesome-python](https://github.com/vinta/awesome-python) | Librería Python de datos | Issue o PR según su guía; suele pedir uso real y mantenimiento |
| [awesome-pandas](https://github.com/tommyod/awesome-pandas) | La API devuelve DataFrames | PR si aceptan librerías de dominio |
| [awesome-quant](https://github.com/wilsonfreitas/awesome-quant) | Datos de mercado | Revisar si aceptan fuentes Argentina / FX |
| [awesome-argentina](https://github.com/ferminrp/awesome-argentina) o listas locales equivalentes | Ecosistema de datos AR | Buscar la lista vigente; muchas están poco mantenidas |
| [awesome-public-datasets](https://github.com/awesomedata/awesome-public-datasets) | Solo si listan APIs, no wrappers | Leer criterios: a veces no aceptan clientes |
| Listas de APIs públicas argentinas / datos.gob.ar community | Encaje temático alto | Issue con una línea de qué hace y la licencia |

Antes de mandar un PR a una awesome-list, leé si piden un mínimo de estrellas o de antigüedad. Si no llegás, esperá. No infles el número.

## Comunidades

### Reddit

Leé las reglas de cada sub. En varios, el self-promo va en un hilo semanal o pide participación previa.

- [r/Python](https://www.reddit.com/r/Python/) — suele exigir un write-up, no solo el link
- [r/learnpython](https://www.reddit.com/r/learnpython/) — solo si el post enseña algo, no como anuncio
- [r/datasets](https://www.reddit.com/r/datasets/)
- [r/argentina](https://www.reddit.com/r/argentina/) — tono local, sin spam
- [r/merval](https://www.reddit.com/r/merval/) — público que mira dólar, CEDEARs y bonos
- [r/RepublicaArgentina](https://www.reddit.com/r/RepublicaArgentina/)
- [r/dataengineering](https://www.reddit.com/r/dataengineering/) — solo si el post habla de fuentes y calidad de datos

### Otras

- [Python Argentina](https://python.org.ar/) y su comunidad en Telegram/Discord, si está activa
- Foros y Discords de ciencia de datos en español
- [Hacker News Show HN](https://news.ycombinator.com/showhn.html) — un solo post, con demo y límites claros
- LinkedIn: un post propio, no mensajes en frío a desconocidos
- X: un hilo corto con un ejemplo reproducible

No mandes DMs masivos. No abras issues en repos ajenos para promocionar este.

## Borrador para X

```text
Publiqué argendata: dólar, BCRA, inflación INDEC y CEDEARs en una línea de Python.

import argendata as ad
ad.dolar("mep")
ad.dolar_historico("blue", desde="2024-01-01")
ad.bcra.reservas()
ad.inflacion()

Devuelve DataFrames. Fuentes públicas, sin API key.
https://github.com/nicolasortizzz/argendata

Si una serie viene rara, el issue con la fecha ayuda más que un like.
```

Hilo opcional, 3 posts:

1. El problema: cada notebook vuelve a parsear DolarApi, BCRA y el IPC.
2. El ejemplo de brecha MEP vs blue, con el gráfico.
3. Límites: no calcula TIR de bonos; las fuentes pueden atrasarse un día.

## Borrador para LinkedIn

```text
Armé argendata, una librería chica para bajar datos financieros argentinos sin pelearme con cada API.

En una línea:

import argendata as ad
ad.dolar("mep")
ad.bcra.reservas()
ad.inflacion()

Cubre dólar (oficial, MEP, CCL, blue, cripto, tarjeta), principales variables del BCRA, IPC de INDEC, riesgo país, CEDEARs y precios de bonos. Devuelve pandas DataFrames.

No reemplaza a las fuentes: DolarApi, ArgentinaDatos, BCRA, INDEC y los paneles de mercado que cito en el README. Tampoco calcula todavía TIR de bonos.

Repo: https://github.com/nicolasortizzz/argendata

Si trabajás con estos datos y ves un hueco concreto (feriados, panel multi-casa, notebook), los issues están abiertos.
```

## Borrador para Reddit (r/Python)

Título: `argendata: Argentine financial data as pandas DataFrames`

```text
I maintain a small library for Argentine market data. It wraps public sources and returns DataFrames.

    import argendata as ad
    ad.dolar("mep")
    ad.dolar_historico("blue", desde="2024-01-01")
    ad.bcra.reservas()
    ad.inflacion()

What works today:
- FX: official, MEP, CCL, blue, crypto, card rate; current and historical
- BCRA series from the official statistics API
- INDEC CPI and country risk
- CEDEARs (ratios + local prices) and bond prices

What it does not do:
- bond yields / duration
- paid or scraped terminals

Repo: https://github.com/nicolasortizzz/argendata

Happy to hear which series you actually need. Bug reports with a date and a ticker are the most useful.
```

## Borrador para Reddit (r/merval)

Título: `Librería Python para dólar, BCRA, CEDEARs y bonos`

```text
Hice una librería para no repetir el mismo request en cada análisis.

import argendata as ad
ad.dolar()
ad.brecha("blue", "mep", historico=True, desde="2024-01-01")
ad.cedears()
ad.bonos()

Los precios de CEDEARs y bonos salen de data912; el dólar live, de DolarApi; el BCRA, de su API oficial. El README tiene la tabla de fuentes.

No calcula TIR. Si operás bonos, esto te da precios, no la curva.

https://github.com/nicolasortizzz/argendata
```

## Después de publicar

- Contestá issues en días, no en minutos fingidos.
- Si una fuente se cae, documentalo en el README.
- Una mejora real por semana vale más que un pico de visitas.
