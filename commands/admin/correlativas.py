"""Administración privada de catálogos y progreso de Correlativas."""

import asyncio

import discord
from discord import app_commands

from commands.admin.base import solo_admin
from commands.correlativas import Paginador, Semestre, _filtro, _paginas
from core.discord_http import espera_restante, registrar_limite
from core.mensajes import responder
from modules.correlativas.services import asignar_estado_admin, consultar_progreso_admin, ejecutar


class CorrelativasAdminMixin:
    correlativas = app_commands.Group(
        name="correlativas", description="Administración de planes y progreso académico.",
    )

    async def _correlativas_admin_ejecutar(self, interaction, funcion, *args):
        if espera_restante() > 0:
            return
        try:
            if not await solo_admin(interaction):
                return
            # Diferir antes de ejecutar: si Discord rechaza la interacción no se escribe.
            await interaction.response.defer(ephemeral=True)
            resultado = await asyncio.to_thread(funcion, *args)
            paginas = _paginas(resultado)
            vista = Paginador(paginas, interaction.user.id) if len(paginas) > 1 else None
            await responder(interaction, "Correlativas", paginas[0], ephemeral=True, view=vista,
                            pie=f"Página 1/{len(paginas)}" if vista else None)
        except discord.HTTPException as error:
            if not registrar_limite(error, contexto="administración de correlativas"):
                raise

    @correlativas.command(name="planes", description="Lista los planes de estudio disponibles.")
    async def correlativas_planes(self, interaction: discord.Interaction):
        await self._correlativas_admin_ejecutar(interaction, ejecutar, interaction.user.id, "planes")

    @correlativas.command(name="materias", description="Lista las materias de un año del plan.")
    async def correlativas_materias(
        self, interaction: discord.Interaction, plan: app_commands.Range[str, 1, 64],
        anio: app_commands.Range[int, 1, 99], semestre: Semestre = "Ambos",
    ):
        await self._correlativas_admin_ejecutar(
            interaction, ejecutar, interaction.user.id, f"mostrar anio {plan} {anio}{_filtro(semestre)}",
        )

    @correlativas.command(name="agregar_plan", description="Agrega un plan de estudio al catálogo.")
    async def correlativas_agregar_plan(
        self, interaction: discord.Interaction, plan: app_commands.Range[str, 1, 64],
    ):
        await self._correlativas_admin_ejecutar(
            interaction, ejecutar, interaction.user.id, f"admin agregar plan {plan}", True,
        )

    @correlativas.command(name="agregar_materia", description="Agrega una materia al catálogo de un plan.")
    @app_commands.describe(previas="Códigos de materias requeridas, separados por comas.")
    async def correlativas_agregar_materia(
        self, interaction: discord.Interaction, plan: app_commands.Range[str, 1, 64],
        codigo: app_commands.Range[str, 1, 32], anio: app_commands.Range[int, 1, 99],
        nombre: app_commands.Range[str, 1, 150], previas: app_commands.Range[str, 1, 500] | None = None,
    ):
        if any(c.isspace() for c in plan + codigo) or "|" in nombre:
            await self._correlativas_admin_ejecutar(
                interaction, lambda: "Plan, código o nombre inválido.",
            )
            return
        requisitos = f" | {previas}" if previas else ""
        await self._correlativas_admin_ejecutar(
            interaction, ejecutar, interaction.user.id,
            f"admin agregar materia {plan} {codigo} {anio} {nombre}{requisitos}", True,
        )

    @correlativas.command(name="progreso", description="Consulta los estados y el avance de un usuario.")
    async def correlativas_progreso(self, interaction: discord.Interaction, usuario: discord.User):
        await self._correlativas_admin_ejecutar(interaction, consultar_progreso_admin, usuario.id)

    @correlativas.command(name="aprobar", description="Registra materias aprobadas para un usuario en un plan activo.")
    @app_commands.describe(materia="Códigos o nombres exactos, separados por comas.")
    async def correlativas_aprobar(
        self, interaction: discord.Interaction, usuario: discord.User,
        plan: app_commands.Range[str, 1, 64], materia: app_commands.Range[str, 1, 150],
    ):
        await self._correlativas_admin_ejecutar(interaction, asignar_estado_admin, usuario.id, plan, materia, "aprobada")

    @correlativas.command(name="cursando", description="Marca materias en curso para un usuario en un plan activo.")
    @app_commands.describe(materia="Códigos o nombres exactos, separados por comas.")
    async def correlativas_cursando(
        self, interaction: discord.Interaction, usuario: discord.User,
        plan: app_commands.Range[str, 1, 64], materia: app_commands.Range[str, 1, 150],
    ):
        await self._correlativas_admin_ejecutar(interaction, asignar_estado_admin, usuario.id, plan, materia, "cursando")
