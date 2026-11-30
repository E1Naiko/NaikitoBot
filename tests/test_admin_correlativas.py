"""Comandos administrativos de correlativas sobre interacciones reales simuladas."""

import pytest

from commands.admin.cog import Admin
from commands.correlativas import Correlativas
from core.sqlite import conectar_sync
from tests.harness import InteraccionFalsa, UsuarioFalso, construir_cog, error_http


@pytest.fixture
def cog(base_datos_limpia, monkeypatch):
    monkeypatch.setattr('core.permissions.ADMIN_USER_IDS', {1})
    return construir_cog(Admin)


async def admin(cog, comando, *args, actor=1):
    interaccion = InteraccionFalsa(user_id=actor)
    await getattr(type(cog), 'correlativas_' + comando).callback(cog, interaccion, *args)
    assert all(respuesta.efimero for respuesta in interaccion.respuestas)
    return interaccion


async def usuario(comando, user_id, *args):
    interaccion = InteraccionFalsa(user_id=user_id)
    cog = Correlativas()
    await getattr(type(cog), comando).callback(cog, interaccion, *args)
    return interaccion.texto


def estados():
    with conectar_sync() as db:
        return db.execute('SELECT * FROM correlativas_estados ORDER BY usuario, plan, codigo').fetchall()


async def test_consultar_y_asignar_progreso_a_usuario_en_plan_especifico(cog):
    destino = UsuarioFalso(42)
    await usuario('unirse', 42, 'informatica-2027')
    await usuario('unirse', 42, 'apu-2027')
    await usuario('unirse', 43, 'informatica-2027')
    assert 'No tiene materias aprobadas' in (await admin(cog, 'progreso', destino)).texto
    resultado = await admin(cog, 'cursando', destino, 'informatica-2027', 'CNE, CNP')
    assert 'En cursada' in resultado.texto
    resultado = await admin(cog, 'aprobar', destino, 'informatica-2027', 'CNE')
    assert 'Aprobadas' in resultado.texto
    respuesta = await admin(cog, 'progreso', destino)
    assert '<@42>' in respuesta.texto
    assert 'informatica-2027' in respuesta.texto and 'apu-2027' in respuesta.texto
    assert 'CNE ·' in respuesta.texto and 'CNP ·' in respuesta.texto
    assert 'CNE ·' in await usuario('siguientes', 42)  # En el otro plan sigue pendiente.
    assert 'CNE ·' not in await usuario('en_curso', 42)
    assert 'CNP ·' in await usuario('en_curso', 42)
    assert 'No tenés materias marcadas como cursando' in await usuario('en_curso', 43)
    assert ('42', 'informatica-2027', 'CNE', 'aprobada') in estados()
    assert ('42', 'apu-2027', 'CNE', 'aprobada') not in estados()


async def test_asignacion_validacion_atomica_y_no_retrocede_aprobadas(cog):
    destino = UsuarioFalso(42)
    await usuario('unirse', 42, 'informatica-2027')
    antes = estados()
    assert 'no existe' in (await admin(cog, 'aprobar', destino, 'inexistente', 'CNE')).texto
    assert 'no tiene ese plan activo' in (await admin(cog, 'aprobar', destino, 'apu-2027', 'CNE')).texto
    assert 'no tiene planes activos' in (await admin(cog, 'progreso', UsuarioFalso(99))).texto
    assert 'No se identificó' in (await admin(cog, 'aprobar', destino, 'informatica-2027', 'CNE, NO')).texto
    assert 'separados por comas' in (await admin(cog, 'cursando', destino, 'informatica-2027', 'CNE, ')).texto
    assert estados() == antes
    await admin(cog, 'aprobar', destino, 'informatica-2027', 'CNE')
    antes = estados()
    assert 'No hubo cambios' in (await admin(cog, 'cursando', destino, 'informatica-2027', 'CNE')).texto
    assert estados() == antes
    respuesta = await admin(cog, 'cursando', destino, 'informatica-2027', 'CNE, CNP, CNP')
    assert 'Sin cambios' in respuesta.texto and 'CNE' in respuesta.texto and 'CNP' in respuesta.texto


async def test_catalogo_admin_reutiliza_reglas_y_listados_existentes(cog):
    assert 'informatica-2027' in (await admin(cog, 'planes')).texto
    assert 'SI106' in (await admin(cog, 'materias', 'informatica-2027', 1, '1er Semestre')).texto
    assert 'agregado' in (await admin(cog, 'agregar_plan', 'prueba')).texto
    assert 'agregada' in (await admin(cog, 'agregar_materia', 'prueba', 'M1', 1, 'Primera')).texto
    assert 'previa' in (await admin(cog, 'agregar_materia', 'prueba', 'M2', 2, 'Segunda', 'NO')).texto
    assert 'agregada' in (await admin(cog, 'agregar_materia', 'prueba', 'M2', 2, 'Segunda', 'M1')).texto
    assert 'M2 · Segunda' in (await admin(cog, 'materias', 'prueba', 2)).texto
    assert 'inválido' in (await admin(cog, 'agregar_materia', 'prueba', 'M 3', 1, 'Tercera')).texto


@pytest.mark.parametrize('comando,args', [
    ('planes', ()),
    ('materias', ('informatica-2027', 1)),
    ('agregar_plan', ('no-autorizado',)),
    ('agregar_materia', ('informatica-2027', 'M1', 1, 'Materia')),
    ('agregar_materia', ('informatica-2027', 'M 1', 1, 'Materia')),
    ('progreso', (UsuarioFalso(42),)),
    ('aprobar', (UsuarioFalso(42), 'informatica-2027', 'CNE')),
    ('cursando', (UsuarioFalso(42), 'informatica-2027', 'CNE')),
])
async def test_admin_prohibido_para_no_admin(cog, comando, args):
    antes = estados()
    resultado = await admin(cog, comando, *args, actor=42)
    assert 'permisos' in resultado.texto
    assert estados() == antes
    assert 'no-autorizado' not in (await admin(cog, 'planes')).texto


async def test_fallo_al_diferir_impide_escritura(cog, monkeypatch):
    await usuario('unirse', 42, 'informatica-2027')
    antes = estados()
    interaccion = InteraccionFalsa(user_id=1)
    async def rechazar(**_kwargs):
        raise error_http(429)
    monkeypatch.setattr(interaccion.response, 'defer', rechazar)
    pausas = []
    monkeypatch.setattr('commands.admin.correlativas.registrar_limite', lambda e, *, contexto: pausas.append(contexto) or 1)
    await type(cog).correlativas_aprobar.callback(cog, interaccion, UsuarioFalso(42), 'informatica-2027', 'CNE')
    assert estados() == antes
    assert pausas == ['administración de correlativas']


async def test_progreso_largo_paginas_solo_para_admin(cog, monkeypatch):
    monkeypatch.setattr('commands.admin.correlativas.consultar_progreso_admin',
                        lambda _: '\n'.join(['materia ' + 'x' * 100] * 45 + ['última materia']))
    resultado = await admin(cog, 'progreso', UsuarioFalso(42))
    respuesta = resultado.respuestas[-1]
    assert respuesta.view is not None and 'última materia' not in respuesta.embed.description
    vista = respuesta.view
    assert not await vista.interaction_check(InteraccionFalsa(user_id=42))
    clic = InteraccionFalsa(user_id=1)
    assert await vista.interaction_check(clic)
    await vista.siguiente.callback(clic)
    assert 'última materia' in clic.texto


async def test_progreso_admin_es_solo_lectura_y_respeta_estados_anteriores(cog):
    destino = UsuarioFalso(42)
    await usuario('unirse', 42, 'informatica-2027')
    with conectar_sync() as db:
        db.execute('INSERT INTO correlativas_aprobadas VALUES (?, ?, ?)', ('42', 'informatica-2027', 'CNE'))
        db.commit()
    antes = estados()
    vista = await admin(cog, 'progreso', destino)
    assert 'CNE ·' in vista.texto and 'Solo aprobadas:' in vista.texto
    assert 'No tiene materias en curso.' in vista.texto
    assert estados() == antes
    assert 'No hubo cambios' in (await admin(cog, 'cursando', destino, 'informatica-2027', 'CNE')).texto
    assert estados() == antes
