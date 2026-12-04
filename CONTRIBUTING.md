# Contribuir

Gracias por tu interés en este proyecto. Estas pautas buscan que los cambios
sean fáciles de revisar y reproducir.

## Requisitos

- Python 3.11 o superior.
- Git.
- Opcional: `make` para usar los atajos del `Makefile`.

## Preparar el entorno

```bash
git clone https://github.com/vicvalero2205/des504-fertilizante-maiz.git
cd des504-fertilizante-maiz
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
make install
```

`make install` instala `requirements-dev.txt`, que incluye las dependencias del
proyecto, `pytest`, `ruff` y `pre-commit`.

## Ramas

- `main`: versión estable del proyecto.
- `aportes_profe_jaime`: rama de trabajo secundaria.
- Para un cambio nuevo, crea una rama descriptiva:

```bash
git switch -c feature/mi-cambio
```

## Estilo

- Sigue el estilo existente en `src/` y `identificacion causal/script.py`.
- Usa nombres de variables en español cuando el resto del archivo lo haga.
- Documenta funciones no triviales con docstrings.
- Ejecuta `make lint` antes de abrir un pull request.
- No reformatees notebooks completos ni borres sus salidas sin necesidad.

## Tests

```bash
make test
```

Los tests validan, entre otras cosas, que los DAGs de
`identificacion causal/dags.json` sean acíclicos, que los IDs sean únicos y que
los conjuntos de ajuste no incluyan descendientes del tratamiento.

## Commits

- Escribe mensajes en imperativo y con alcance claro:
  - `Agrega validacion de DAGs`
  - `Corrige ajuste backdoor en dag_03`
  - `Actualiza README de identificacion causal`
- Un commit debe resolver una idea; evita mezclar refactors con cambios de
  resultados.

## Pull requests

Antes de abrir un PR:

- [ ] `make lint` pasa.
- [ ] `make test` pasa.
- [ ] Actualizaste `README.md` o `CHANGELOG.md` si corresponde.
- [ ] No incluiste datos reales, credenciales ni rutas absolutas personales.
- [ ] Describiste el cambio, su motivación y cómo verificarlo.

## Datos

- Los datos reales van en `datos/raw/`, que está ignorado por Git.
- El banco sintético de `datos/synthetic/` sí se versiona.
- No subas bases de datos con información sensible.

## Reportar problemas

Usa las plantillas de issues del repositorio. Para vulnerabilidades, sigue
[`SECURITY.md`](SECURITY.md).
