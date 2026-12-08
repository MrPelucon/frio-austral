"""Exporta SQL de migraciones MySQL para documentación, sin ejecutar DDL."""
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db import connections, DEFAULT_DB_ALIAS
from django.db.migrations.loader import MigrationLoader


class Command(BaseCommand):
    help = "Exporta SQL representable por Django en orden topológico; no aplica migraciones."

    def add_arguments(self, parser):
        parser.add_argument("--output", required=True)
        parser.add_argument("--database", default=DEFAULT_DB_ALIAS)

    def handle(self, *args, **options):
        connection = connections[options["database"]]
        if connection.vendor != "mysql":
            raise CommandError("Configure una conexión MySQL para generar el DDL.")
        loader = MigrationLoader(connection)
        graph = loader.graph
        targets = graph.leaf_nodes()
        seen, plan = set(), []
        for target in targets:
            for key in graph.forwards_plan(target):
                if key not in seen:
                    plan.append((graph.nodes[key], False))
                    seen.add(key)
        statements = loader.collect_sql(plan)
        output = Path(options["output"])
        output.parent.mkdir(parents=True, exist_ok=True)
        if output.exists():
            raise CommandError("El archivo ya existe; elija otro nombre para no sobrescribirlo.")
        header = "-- SQL de referencia de las migraciones Django (MySQL).\n-- No sustituye migrate: las operaciones Python no se ejecutan aquí.\n"
        output.write_text(header + "\n".join(statements) + "\n", encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"DDL de referencia exportado: {output}"))
