"""Comprueba las descripciones que realmente se envían al sincronizar slash commands."""

import discord
import pytest
from discord.ext import commands, tasks


EXTENSIONES = (
    "commands.general", "commands.madrugue", "commands.lahora",
    "commands.admin", "commands.ssf", "commands.box",
    "commands.correlativas",
)


def errores_descripcion(comando, ruta=()):
    """Valida comandos, subcomandos, opciones y traducciones de sus descripciones."""
    ruta = (*ruta, comando.get("name", "?"))
    errores = []
    if "description" in comando:
        descripcion = comando["description"]
        if not isinstance(descripcion, str) or not 1 <= len(descripcion) <= 100:
            errores.append(f"{' '.join(ruta)}: descripción {descripcion!r}")
    for idioma, descripcion in (comando.get("description_localizations") or {}).items():
        if not isinstance(descripcion, str) or not 1 <= len(descripcion) <= 100:
            errores.append(f"{' '.join(ruta)} ({idioma}): descripción {descripcion!r}")
    for opcion in comando.get("options", []):
        # Todos los subcomandos y parámetros deben tener descripción.
        if "description" not in opcion:
            errores.append(f"{' '.join((*ruta, opcion.get('name', '?')))}: sin descripción")
        errores.extend(errores_descripcion(opcion, ruta))
    return errores


def tamanio_comando(comando):
    """Cuenta el texto de un comando con opciones, elecciones y localizaciones.

    Se usan unidades UTF-16 y valores numéricos como texto para mantener una
    estimación conservadora frente al límite de Discord de 8000 caracteres.
    """
    def longitud(valor):
        if isinstance(valor, str):
            return len(valor.encode("utf-16-le")) // 2
        if isinstance(valor, (int, float)) and not isinstance(valor, bool):
            return len(str(valor))
        return 0

    total = 0
    for campo in ("name", "description", "value"):
        localizaciones = comando.get(f"{campo}_localizations") or {}
        total += max([longitud(comando.get(campo))] + [longitud(valor) for valor in localizaciones.values()])
    return total + sum(tamanio_comando(opcion) for opcion in comando.get("options", [])) + sum(
        tamanio_comando(eleccion) for eleccion in comando.get("choices", [])
    )


@pytest.mark.parametrize("en_servidor", [False, True])
async def test_arbol_completo_respeta_limites_de_discord(
    base_datos_limpia, monkeypatch, en_servidor
):
    # No se ejecutan tareas periódicas ni se contacta a Discord: se inspecciona
    # el payload real construido por discord.py para ambos alcances de sync.
    monkeypatch.setattr(tasks.Loop, "start", lambda *_args, **_kwargs: None)
    bot = commands.Bot(command_prefix="$!", intents=discord.Intents.default())
    for extension in EXTENSIONES:
        await bot.load_extension(extension)

    guild = discord.Object(id=123456789) if en_servidor else None
    if guild is not None:
        bot.tree.copy_global_to(guild=guild)
    comandos = bot.tree.get_commands(guild=guild)
    assert comandos
    payload = [comando.to_dict(bot.tree) for comando in comandos]
    # Los comandos de contexto no llevan descripción; los slash sí.
    errores = [
        f"{comando['name']}: sin descripción"
        for comando in payload
        if comando.get("type") == 1 and "description" not in comando
    ]
    errores.extend(error for comando in payload for error in errores_descripcion(comando))
    assert not errores, "Descripciones rechazadas por Discord:\n" + "\n".join(errores)
    # Discord limita cada comando raíz a 8000 caracteres. Dejamos un margen
    # para futuras opciones y diferencias de cómputo de caracteres.
    tamanios = {comando["name"]: tamanio_comando(comando) for comando in payload}
    assert all(tamanio <= 7600 for tamanio in tamanios.values()), tamanios


def test_validador_detecta_descripciones_invalidas_anidadas_y_traducciones():
    datos = {
        "name": "admin", "description": "Administración",
        "options": [
            {"name": "420", "description": "420", "options": [
                {"name": "sincronizar", "description": "x" * 101,
                 "description_localizations": {"en-US": ""},
                 "options": [{"name": "canal"}]},
            ]},
        ],
    }
    errores = errores_descripcion(datos)
    assert any("admin 420 sincronizar:" in error for error in errores)
    assert any("en-US" in error for error in errores)
    assert any("admin 420 sincronizar canal: sin descripción" in error for error in errores)


def test_tamanio_incluye_opciones_elecciones_y_localizacion_mas_larga():
    datos = {
        "name": "a", "name_localizations": {"en-US": "abcd", "es-ES": "ab"},
        "description": "xx", "description_localizations": {"en-US": "z"},
        "options": [{"name": "p", "description": "d", "choices": [
            {"name": "😀", "value": "texto", "name_localizations": {"en-US": "largo"}},
            {"name": "n", "value": 123},
        ]}],
    }
    assert tamanio_comando(datos) == 4 + 2 + 1 + 1 + 5 + 5 + 1 + 3
    assert tamanio_comando({"name": "😀"}) == 2
    assert tamanio_comando({"name": "x", "description": "a" * 8000}) > 8000
