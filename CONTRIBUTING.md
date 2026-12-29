# Cómo contribuir

Gracias por mirar `argendata`. El objetivo es una librería chica, predecible y fácil de citar.

## Setup

```bash
git clone https://github.com/nicolasortizzz/argendata.git
cd argendata
python -m pip install -e ".[dev]"
pytest
```

Los tests unitarios mockean HTTP. No hace falta red para `pytest`.

Si tocás un cliente, probalo también contra la fuente real:

```python
import argendata as ad
print(ad.dolar("blue"))
```

## Qué entra en un PR

- Un cambio concreto: bug, fuente, docstring, ejemplo o test.
- Type hints y docstring en funciones públicas.
- Tests nuevos si cambia el parseo o la API.
- Sin credenciales, sin datos inventados y sin scrapers agresivos.

## Estilo

- Python 3.10+.
- La API pública se importa desde `argendata`.
- Las funciones devuelven `pandas.DataFrame`.
- Los errores de fuente heredan de `FuenteError` y dicen qué URL falló.

## Issues

Usá las plantillas. Para un primer aporte, mirá el roadmap del README: hay tareas marcadas como good first issue.

## Release

El workflow `Release` publica en PyPI con Trusted Publishing cuando se crea un GitHub Release. No publiques a mano desde una notebook ni subas tokens al repo. Hasta que el maintainer configure el publisher en PyPI, ese workflow va a fallar si se dispara: es esperable.

## Código de conducta

Sé concreto y respetuoso. Los datos pueden estar mal en la fuente: reportá el síntoma, la URL y la fecha.
