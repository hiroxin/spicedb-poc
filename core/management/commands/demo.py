from django.core.management.base import BaseCommand
from core.models import (
    PFUser,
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
    help = "SpiceDB の全操作をデモンストレーションする"

    def handle(self, *args, **options):
        self.stdout.write("=" * 70)
        self.stdout.write("SpiceDB PoC デモンストレーション (新スキーマ)")
        self.stdout.write("=" * 70)

        users = list(PFUser.objects.all())
        contents = list(Content.objects.all()[:5])
        contracts = list(Contract.objects.all())
        teams = list(Team.objects.all())

        contract_a = Contract.objects.get(name="契約A")
        team_a = Team.objects.get(name="チームa")

        self.stdout.write("\n--- 登録データ ---")
        for c in contracts:
            self.stdout.write(
                f"契約: {c.name} (管理者: {c.admin.display_name})"
            )
        for t in teams:
            self.stdout.write(
                f"チーム: {t.name} (契約: {t.parent_contract.name})"
            )
            for m in TeamMembership.objects.select_related("user").filter(team=t):
                self.stdout.write(
                    f"  {m.user.display_name} ({m.user.username}): {m.role}"
                )
        self.stdout.write(
            "コンテンツ (先頭5件): "
            + ", ".join(c.title for c in contents)
        )

        self._step_separator("ステップ 0: 初期状態のパーミッションチェック")
        self._print_content_permissions(users, contents)
        self._print_team_permissions(teams, users)

        self._step_separator(
            "ステップ 1: admin_a が セキュリティ基礎, ネットワーク入門 を契約Aに公開許可 (publish_content)"
        )

        admin_a = PFUser.objects.get(username="admin_a")
        content_1 = Content.objects.get(title="セキュリティ基礎")
        content_2 = Content.objects.get(title="ネットワーク入門")

        allowed = spicedb.check_permission(
            "contract",
            str(contract_a.id),
            "publish_content",
            "user",
            admin_a.username,
        )
        status = "ALLOWED" if allowed else "DENIED"
        self.stdout.write(
            f"\nCheckPermission(contract:{contract_a.id}, "
            f"'publish_content', user:{admin_a.username}) -> {status}"
        )

        if allowed:
            for content in [content_1, content_2]:
                _, created = ContentGrant.objects.get_or_create(
                    content=content, contract=contract_a
                )
                if created:
                    spicedb.write_relationship(
                        "content",
                        str(content.id),
                        "published_to",
                        "contract",
                        str(contract_a.id),
                    )
                    self.stdout.write(
                        f"  WriteRelationships: content:{content.id}"
                        f"#published_to@contract:{contract_a.id}"
                    )

        admin_b = PFUser.objects.get(username="admin_b")
        allowed_b = spicedb.check_permission(
            "contract",
            str(contract_a.id),
            "publish_content",
            "user",
            admin_b.username,
        )
        status_b = "ALLOWED" if allowed_b else "DENIED"
        self.stdout.write(
            f"\n(参考) admin_b が契約Aに公開許可を試みた場合:"
        )
        self.stdout.write(
            f"CheckPermission(contract:{contract_a.id}, "
            f"'publish_content', user:{admin_b.username}) -> {status_b}"
        )

        grants_str = ", ".join(
            g.content.title + " -> " + g.contract.name
            for g in ContentGrant.objects.all()
        )
        self.stdout.write(f"\n公開許可済み: {grants_str}")
        self._print_content_permissions(users, contents)

        self._step_separator(
            "ステップ 2: ta_a が セキュリティ基礎 をチームaに表示設定 (can_toggle)"
        )

        ta_a = PFUser.objects.get(username="ta_a")
        allowed = spicedb.check_permission(
            "content",
            str(content_1.id),
            "can_toggle",
            "user",
            ta_a.username,
        )
        status = "ALLOWED" if allowed else "DENIED"
        self.stdout.write(
            f"\nCheckPermission(content:{content_1.id}, "
            f"'can_toggle', user:{ta_a.username}) -> {status}"
        )

        if allowed:
            _, created = ContentVisibility.objects.get_or_create(
                content=content_1, team=team_a
            )
            if created:
                spicedb.write_relationship(
                    "content",
                    str(content_1.id),
                    "displayed_in",
                    "team",
                    str(team_a.id),
                )
                self.stdout.write(
                    f"  WriteRelationships: content:{content_1.id}"
                    f"#displayed_in@team:{team_a.id}"
                )

        allowed_admin = spicedb.check_permission(
            "content",
            str(content_1.id),
            "can_toggle",
            "user",
            admin_a.username,
        )
        status_admin = "ALLOWED" if allowed_admin else "DENIED"
        self.stdout.write(
            "\n(参考) admin_a (契約管理者) が can_toggle を試みた場合:"
        )
        self.stdout.write(
            f"CheckPermission(content:{content_1.id}, "
            f"'can_toggle', user:{admin_a.username}) -> {status_admin}"
        )

        member_a = PFUser.objects.get(username="member_a")
        allowed_m = spicedb.check_permission(
            "content",
            str(content_1.id),
            "can_toggle",
            "user",
            member_a.username,
        )
        status_m = "ALLOWED" if allowed_m else "DENIED"
        self.stdout.write(
            "\n(参考) member_a (メンバー) が can_toggle を試みた場合:"
        )
        self.stdout.write(
            f"CheckPermission(content:{content_1.id}, "
            f"'can_toggle', user:{member_a.username}) -> {status_m}"
        )

        vis_str = ", ".join(
            v.content.title + " -> " + v.team.name
            for v in ContentVisibility.objects.all()
        )
        self.stdout.write(f"\n表示設定済み: {vis_str}")
        self._print_content_permissions(users, contents)

        self._step_separator(
            "ステップ 3: admin_a がチームaの peek 機能を有効化 (configure_features)"
        )

        allowed = spicedb.check_permission(
            "team",
            str(team_a.id),
            "configure_features",
            "user",
            admin_a.username,
        )
        status = "ALLOWED" if allowed else "DENIED"
        self.stdout.write(
            f"\nCheckPermission(team:{team_a.id}, "
            f"'configure_features', user:{admin_a.username}) -> {status}"
        )

        if allowed:
            _, created = TeamFeatureConfig.objects.get_or_create(
                team=team_a, feature="peek"
            )
            if created:
                spicedb.write_relationship(
                    "team",
                    str(team_a.id),
                    "peek_enabled",
                    "user",
                    "*",
                )
                self.stdout.write(
                    f"  WriteRelationships: team:{team_a.id}#peek_enabled@user:*"
                )

        self.stdout.write("\n--- peek 有効化後のチームパーミッション ---")
        self._print_team_permissions(teams, users)

        self._step_separator(
            "ステップ 4: admin_a が公開許可取り消し (セキュリティ基礎)"
        )

        ContentGrant.objects.filter(
            content=content_1, contract=contract_a
        ).delete()
        spicedb.delete_relationship(
            "content",
            str(content_1.id),
            "published_to",
            "contract",
            str(contract_a.id),
        )
        ContentVisibility.objects.filter(content=content_1).delete()
        spicedb.delete_relationship(
            "content",
            str(content_1.id),
            "displayed_in",
            "team",
            str(team_a.id),
        )
        self.stdout.write(
            f"\n  DeleteRelationships: content:{content_1.id}"
            f"#published_to@contract:{contract_a.id}"
        )
        self.stdout.write(
            f"  DeleteRelationships: content:{content_1.id}"
            f"#displayed_in@team:{team_a.id}"
        )

        grants_str = ", ".join(
            g.content.title + " -> " + g.contract.name
            for g in ContentGrant.objects.all()
        )
        self.stdout.write(
            f"\n公開許可済み: {grants_str or '(なし)'}"
        )
        self._print_content_permissions(users, contents)

        self._step_separator("ステップ 5: peek 機能を無効化")

        TeamFeatureConfig.objects.filter(
            team=team_a, feature="peek"
        ).delete()
        spicedb.delete_relationship(
            "team",
            str(team_a.id),
            "peek_enabled",
            "user",
            "*",
        )
        self.stdout.write(
            f"\n  DeleteRelationships: team:{team_a.id}#peek_enabled@user:*"
        )
        self._print_team_permissions(teams, users)

        self.stdout.write("\n" + "=" * 70)
        self.stdout.write("デモ完了")
        self.stdout.write("=" * 70)

    def _step_separator(self, title):
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(title)
        self.stdout.write("=" * 70)

    def _print_content_permissions(self, users, contents):
        perms = ["can_toggle", "view"]
        self.stdout.write("\n--- コンテンツパーミッション ---")
        header = f"{'ユーザー':<20}"
        for c in contents:
            header += f"| {c.title[:8]:<27}"
        self.stdout.write(header)

        sub = " " * 15
        for _ in contents:
            for p in perms:
                sub += f"  {p[:7]:<7}"
            sub += "| "
        self.stdout.write(sub)
        self.stdout.write("-" * 160)

        for user in users:
            row = f"{user.display_name:<15}"
            for content in contents:
                for perm in perms:
                    allowed = spicedb.check_permission(
                        "content",
                        str(content.id),
                        perm,
                        "user",
                        user.username,
                    )
                    mark = "Y" if allowed else "N"
                    row += f"  {mark:<7}"
                row += "| "
            self.stdout.write(row)

    def _print_team_permissions(self, teams, users):
        perms = [
            "manage",
            "configure_features",
            "invite",
            "peek",
            "view_advice_history",
        ]
        self.stdout.write("\n--- チームパーミッション ---")
        header = f"{'ユーザー':<20}"
        for t in teams:
            header += f"| {t.name:<50}"
        self.stdout.write(header)

        sub = " " * 15
        for _ in teams:
            for p in perms:
                sub += f"  {p[:8]:<8}"
            sub += "| "
        self.stdout.write(sub)
        self.stdout.write("-" * 130)

        for user in users:
            row = f"{user.display_name:<15}"
            for team in teams:
                for perm in perms:
                    allowed = spicedb.check_permission(
                        "team",
                        str(team.id),
                        perm,
                        "user",
                        user.username,
                    )
                    mark = "Y" if allowed else "N"
                    row += f"  {mark:<8}"
                row += "| "
            self.stdout.write(row)
