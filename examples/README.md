# Ejemplos

## Brecha MEP vs blue

```bash
pip install -e ".[charts]"
python examples/brecha_mep_blue.py
```

El script descarga las dos series, calcula `(blue / mep - 1) * 100` y guarda `examples/brecha_mep_blue.png`.
