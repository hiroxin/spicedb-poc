from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from core.models import (
    Contract,
    Team,
    TeamMembership,
    Content,
    ContentGrant,
    ContentVisibility,
    TeamFeatureConfig,
)
from core import spicedb


class Command(BaseCommand):
    help = "SpiceDB にスキーマを書き込み、DB のデータからタプルを同期する"

    def handle(self, *args, **options):
        self.stdout.write("=== setup_spicedb ===\n")

        self._write_schema()
        self._sync_tuples()

        self.stdout.write(self.style.SUCCESS("\nsetup_spicedb 完了"))

    def _write_schema(self):
        schema_path = Path(settings.BASE_DIR) / "schema.zed"
        schema_text = schema_path.read_text()
        spicedb.write_schema(schema_text)
        self.stdout.write("  スキーマ書き込み完了")

    def _sync_tuples(self):
        tuples = []

        for contract in Contract.objects.select_related("admin").all():
            tuples.append(
                {
                    "resource_type": "contract",
                    "resource_id": str(contract.id),
                    "relation": "admin",
                    "subject_type": "user",
                    "subject_id": contract.admin.username,
                }
            )
            self.stdout.write(
                f"  tuple: contract:{contract.id}#admin@user:{contract.admin.username}"
            )

        for team in Team.objects.select_related("parent_contract").all():
            tuples.append(
                {
                    "resource_type": "contract",
                    "resource_id": str(team.parent_contract.id),
                    "relation": "child_team",
                    "subject_type": "team",
                    "subject_id": str(team.id),
                }
            )
            self.stdout.write(
                f"  tuple: contract:{team.parent_contract.id}#child_team@team:{team.id}"
            )
            tuples.append(
                {
                    "resource_type": "team",
                    "resource_id": str(team.id),
                    "relation": "parent_contract",
                    "subject_type": "contract",
                    "subject_id": str(team.parent_contract.id),
                }
            )
            self.stdout.write(
                f"  tuple: team:{team.id}#parent_contract@contract:{team.parent_contract.id}"
            )

        for membership in TeamMembership.objects.select_related("user", "team").all():
            tuples.append(
                {
                    "resource_type": "team",
                    "resource_id": str(membership.team.id),
                    "relation": "member",
                    "subject_type": "user",
                    "subject_id": membership.user.username,
                }
            )
            self.stdout.write(
                f"  tuple: team:{membership.team.id}#member@user:{membership.user.username}"
            )
            if membership.role == "team_admin":
                tuples.append(
                    {
                        "resource_type": "team",
                        "resource_id": str(membership.team.id),
                        "relation": "team_admin",
                        "subject_type": "user",
                        "subject_id": membership.user.username,
                    }
                )
                self.stdout.write(
                    f"  tuple: team:{membership.team.id}#team_admin@user:{membership.user.username}"
                )

        for grant in ContentGrant.objects.select_related("content", "contract").all():
            tuples.append(
                {
                    "resource_type": "content",
                    "resource_id": str(grant.content.id),
                    "relation": "published_to",
                    "subject_type": "contract",
                    "subject_id": str(grant.contract.id),
                }
            )
            self.stdout.write(
                f"  tuple: content:{grant.content.id}#published_to@contract:{grant.contract.id}"
            )

        for vis in ContentVisibility.objects.select_related("content", "team").all():
            tuples.append(
                {
                    "resource_type": "content",
                    "resource_id": str(vis.content.id),
                    "relation": "displayed_in",
                    "subject_type": "team",
                    "subject_id": str(vis.team.id),
                }
            )
            self.stdout.write(
                f"  tuple: content:{vis.content.id}#displayed_in@team:{vis.team.id}"
            )

        for fc in TeamFeatureConfig.objects.select_related("team").all():
            relation_map = {
                "peek": "peek_enabled",
                "advice_history": "advice_history_enabled",
            }
            relation = relation_map.get(fc.feature)
            if relation:
                tuples.append(
                    {
                        "resource_type": "team",
                        "resource_id": str(fc.team.id),
                        "relation": relation,
                        "subject_type": "user",
                        "subject_id": "*",
                    }
                )
                self.stdout.write(
                    f"  tuple: team:{fc.team.id}#{relation}@user:*"
                )

        if tuples:
            spicedb.write_relationships_bulk(tuples)
            self.stdout.write(f"\n  {len(tuples)} 件のタプルを書き込みました")
        else:
            self.stdout.write("\n  タプルなし")
