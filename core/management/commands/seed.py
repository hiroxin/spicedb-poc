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


class Command(BaseCommand):
    help = "DB に初期データを投入する"

    def handle(self, *args, **options):
        self.stdout.write("=== seed: DB 初期データ投入 ===\n")

        self.stdout.write("  古いデータを削除中...")
        TeamFeatureConfig.objects.all().delete()
        ContentVisibility.objects.all().delete()
        ContentGrant.objects.all().delete()
        TeamMembership.objects.all().delete()
        Content.objects.all().delete()
        Team.objects.all().delete()
        Contract.objects.all().delete()
        PFUser.objects.all().delete()

        admin_a = PFUser.objects.create(
            username="admin_a",
            display_name="契約A管理者",
        )
        admin_b = PFUser.objects.create(
            username="admin_b",
            display_name="契約B管理者",
        )
        ta_a = PFUser.objects.create(
            username="ta_a",
            display_name="チームa管理者",
        )
        ta_b = PFUser.objects.create(
            username="ta_b",
            display_name="チームb管理者",
        )
        member_a = PFUser.objects.create(
            username="member_a",
            display_name="メンバーa",
        )
        member_b = PFUser.objects.create(
            username="member_b",
            display_name="メンバーb",
        )
        self.stdout.write(
            f"  ユーザー: {admin_a}, {admin_b}, {ta_a}, {ta_b}, {member_a}, {member_b}"
        )

        contract_a = Contract.objects.get_or_create(
            name="契約A",
            defaults={"admin": admin_a},
        )[0]
        contract_b = Contract.objects.get_or_create(
            name="契約B",
            defaults={"admin": admin_b},
        )[0]
        self.stdout.write(f"  契約: {contract_a} (管理者: {admin_a}), {contract_b} (管理者: {admin_b})")

        team_a = Team.objects.get_or_create(
            name="チームa",
            defaults={"parent_contract": contract_a},
        )[0]
        team_b = Team.objects.get_or_create(
            name="チームb",
            defaults={"parent_contract": contract_b},
        )[0]
        self.stdout.write(f"  チーム: {team_a} (契約A), {team_b} (契約B)")

        TeamMembership.objects.get_or_create(
            user=ta_a, team=team_a, defaults={"role": "team_admin"}
        )
        TeamMembership.objects.get_or_create(
            user=member_a, team=team_a, defaults={"role": "member"}
        )
        TeamMembership.objects.get_or_create(
            user=ta_b, team=team_b, defaults={"role": "team_admin"}
        )
        TeamMembership.objects.get_or_create(
            user=member_b, team=team_b, defaults={"role": "member"}
        )
        self.stdout.write(
            "  メンバーシップ: ta_a=team_admin(a), member_a=member(a), ta_b=team_admin(b), member_b=member(b)"
        )

        contents_data = [
            ("セキュリティ基礎", "情報セキュリティの基本概念を学ぶ"),
            ("ネットワーク入門", "TCP/IP やルーティングの基礎"),
            ("Web脆弱性演習", "XSS, CSRF, SQLi の実践演習"),
            ("クラウドセキュリティ", "AWS/GCP のセキュリティ設計"),
            ("インシデント対応", "セキュリティインシデント発生時の対応手順"),
            ("暗号化技術", "共通鍵・公開鍵暗号の仕組みと実装"),
            ("アクセス制御入門", "RBAC, ABAC, ReBAC の比較と実装"),
            ("ペネトレーションテスト", "侵入テストの手法と報告書作成"),
            ("セキュアコーディング", "安全なコードの書き方とレビュー"),
            ("フォレンジック分析", "ログ分析とデジタル証拠保全"),
        ]
        for title, desc in contents_data:
            Content.objects.get_or_create(
                title=title,
                defaults={"description": desc},
            )
        self.stdout.write(f"  コンテンツ: {len(contents_data)} 件")

        self.stdout.write(self.style.SUCCESS("\nseed 完了"))
