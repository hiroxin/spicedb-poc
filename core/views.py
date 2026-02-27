from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from core.models import (
    PFUser, Contract, Team, TeamMembership,
    Content, ContentGrant, ContentVisibility, TeamFeatureConfig,
)
from core import spicedb


def _get_user_role(user):
    contract = Contract.objects.filter(admin=user).first()
    if contract:
        return "admin", "契約管理者"
    membership = TeamMembership.objects.filter(user=user).first()
    if membership:
        if membership.role == "team_admin":
            return "team_admin", "チーム管理者"
        return "member", "メンバー"
    return "member", "メンバー"


def _build_user_info(user):
    role, role_label = _get_user_role(user)
    return {"id": user.id, "username": user.username, "display_name": user.display_name, "role": role, "role_label": role_label}


def _build_all_users():
    return [_build_user_info(u) for u in PFUser.objects.all()]


def _build_content_permission_matrix(all_contents):
    permissions = ["can_toggle", "view"]
    rows = []
    for user in PFUser.objects.all():
        role, role_label = _get_user_role(user)
        user_perms = []
        for content in all_contents:
            content_perms = {}
            for perm in permissions:
                try:
                    content_perms[perm] = spicedb.check_permission("content", str(content.id), perm, "user", user.username)
                except Exception:
                    content_perms[perm] = False
            user_perms.append(content_perms)
        rows.append({"display_name": user.display_name, "username": user.username, "role": role, "role_label": role_label, "permissions": user_perms})
    return rows


def _build_contract_permission_matrix(all_contracts):
    permissions = ["publish_content", "manage"]
    rows = []
    for user in PFUser.objects.all():
        role, role_label = _get_user_role(user)
        user_perms = []
        for contract in all_contracts:
            contract_perms = {}
            for perm in permissions:
                try:
                    contract_perms[perm] = spicedb.check_permission("contract", str(contract.id), perm, "user", user.username)
                except Exception:
                    contract_perms[perm] = False
            user_perms.append(contract_perms)
        rows.append({"display_name": user.display_name, "username": user.username, "role": role, "role_label": role_label, "permissions": user_perms})
    return rows


def _build_team_permission_matrix(all_teams):
    permissions = ["manage", "configure_features", "invite", "peek", "view_advice_history"]
    rows = []
    for user in PFUser.objects.all():
        role, role_label = _get_user_role(user)
        user_perms = []
        for team in all_teams:
            team_perms = {}
            for perm in permissions:
                try:
                    team_perms[perm] = spicedb.check_permission("team", str(team.id), perm, "user", user.username)
                except Exception:
                    team_perms[perm] = False
            user_perms.append(team_perms)
        rows.append({"display_name": user.display_name, "username": user.username, "role": role, "role_label": role_label, "permissions": user_perms})
    return rows


def _build_tuples():
    tuples = []
    for c in Contract.objects.select_related("admin").all():
        tuples.append({"resource": f"contract:{c.id}", "relation": "admin", "subject": f"user:{c.admin.username}", "category": "structure"})
    for t in Team.objects.select_related("parent_contract").all():
        tuples.append({"resource": f"contract:{t.parent_contract.id}", "relation": "child_team", "subject": f"team:{t.id}", "category": "structure"})
        tuples.append({"resource": f"team:{t.id}", "relation": "parent_contract", "subject": f"contract:{t.parent_contract.id}", "category": "structure"})
    for m in TeamMembership.objects.select_related("user", "team").all():
        tuples.append({"resource": f"team:{m.team.id}", "relation": m.role if m.role == "team_admin" else "member", "subject": f"user:{m.user.username}", "category": "structure"})
        if m.role == "team_admin":
            tuples.append({"resource": f"team:{m.team.id}", "relation": "member", "subject": f"user:{m.user.username}", "category": "structure"})
    for g in ContentGrant.objects.select_related("content", "contract").all():
        tuples.append({"resource": f"content:{g.content.id}", "relation": "published_to", "subject": f"contract:{g.contract.id}", "category": "grant"})
    for v in ContentVisibility.objects.select_related("content", "team").all():
        tuples.append({"resource": f"content:{v.content.id}", "relation": "displayed_in", "subject": f"team:{v.team.id}", "category": "visibility"})
    for fc in TeamFeatureConfig.objects.select_related("team").all():
        rel = {"peek": "peek_enabled", "advice_history": "advice_history_enabled"}.get(fc.feature)
        if rel:
            tuples.append({"resource": f"team:{fc.team.id}", "relation": rel, "subject": "user:*", "category": "feature"})
    return tuples


def dashboard(request):
    username = request.GET.get("user", "admin_a")
    try:
        current_pf_user = PFUser.objects.get(username=username)
    except PFUser.DoesNotExist:
        current_pf_user = PFUser.objects.first()
    current_user = _build_user_info(current_pf_user)
    all_users = _build_all_users()
    all_contents = list(Content.objects.all())
    all_teams = list(Team.objects.all())
    all_contracts = list(Contract.objects.all())
    messages = []
    msg = request.GET.get("msg")
    level = request.GET.get("level", "success")
    if msg:
        messages.append({"text": msg, "level": level})

    admin_content_list = []
    admin_contract = None
    contract_admin_teams = []
    if current_user["role"] == "admin":
        admin_contract = Contract.objects.filter(admin=current_pf_user).first()
        if admin_contract:
            for content in all_contents:
                granted = ContentGrant.objects.filter(content=content, contract=admin_contract).exists()
                admin_content_list.append({"content": content, "granted": granted})
            for team in admin_contract.teams.all():
                peek_on = TeamFeatureConfig.objects.filter(team=team, feature="peek").exists()
                advice_on = TeamFeatureConfig.objects.filter(team=team, feature="advice_history").exists()
                contract_admin_teams.append({"team": team, "peek_enabled": peek_on, "advice_history_enabled": advice_on})

    team_admin_content_list = []
    team_admin_features = {}
    member_visible_contents = []
    current_team = None
    if current_user["role"] == "team_admin":
        membership = TeamMembership.objects.filter(user=current_pf_user, role="team_admin").select_related("team").first()
        if membership:
            current_team = membership.team
            for content in all_contents:
                try:
                    can_toggle = spicedb.check_permission("content", str(content.id), "can_toggle", "user", current_pf_user.username)
                except Exception:
                    can_toggle = False
                if can_toggle:
                    visible = ContentVisibility.objects.filter(content=content, team=current_team).exists()
                    team_admin_content_list.append({"content": content, "visible": visible})
            visible_ids = ContentVisibility.objects.filter(team=current_team).values_list("content_id", flat=True)
            member_visible_contents = list(Content.objects.filter(id__in=visible_ids))
            try:
                can_peek = spicedb.check_permission("team", str(current_team.id), "peek", "user", current_pf_user.username)
            except Exception:
                can_peek = False
            try:
                can_advice = spicedb.check_permission("team", str(current_team.id), "view_advice_history", "user", current_pf_user.username)
            except Exception:
                can_advice = False
            team_admin_features = {"peek": can_peek, "view_advice_history": can_advice}

    viewable_contents = []
    if current_user["role"] == "member":
        for content in all_contents:
            try:
                if spicedb.check_permission("content", str(content.id), "view", "user", current_pf_user.username):
                    viewable_contents.append(content)
            except Exception:
                pass

    team_visibility_summary = []
    if current_user["role"] == "admin":
        contract = Contract.objects.filter(admin=current_pf_user).first()
        teams_to_show = list(contract.teams.all()) if contract else []
        for t in teams_to_show:
            visible_ids = ContentVisibility.objects.filter(team=t).values_list("content_id", flat=True)
            team_visibility_summary.append({"team": t, "visible_contents": list(Content.objects.filter(id__in=visible_ids))})

    content_permission_matrix = _build_content_permission_matrix(all_contents)
    contract_permission_matrix = _build_contract_permission_matrix(all_contracts)
    team_permission_matrix = _build_team_permission_matrix(all_teams)
    tuples = _build_tuples()
    schema_text = ""
    try:
        from pathlib import Path
        from django.conf import settings as djsettings
        schema_text = (Path(djsettings.BASE_DIR) / "schema.zed").read_text()
    except Exception:
        pass

    return render(request, "core/dashboard.html", {
        "current_user": current_user, "all_users": all_users, "all_contents": all_contents,
        "all_teams": all_teams, "all_contracts": all_contracts, "messages": messages,
        "admin_content_list": admin_content_list, "admin_contract": admin_contract,
        "contract_admin_teams": contract_admin_teams, "team_visibility_summary": team_visibility_summary,
        "team_admin_content_list": team_admin_content_list, "team_admin_features": team_admin_features,
        "member_visible_contents": member_visible_contents, "viewable_contents": viewable_contents,
        "content_permission_matrix": content_permission_matrix, "contract_permission_matrix": contract_permission_matrix,
        "team_permission_matrix": team_permission_matrix,
        "tuples": tuples, "current_team": current_team, "schema_text": schema_text,
    })


def grant_content(request):
    if request.method != "POST":
        return HttpResponseRedirect(reverse("dashboard"))
    username = request.POST.get("user")
    content_id = request.POST.get("content_id")
    contract_id = request.POST.get("contract_id")
    try:
        user = PFUser.objects.get(username=username)
        content = Content.objects.get(id=content_id)
        contract = Contract.objects.get(id=contract_id)
        if not spicedb.check_permission("contract", str(contract.id), "publish_content", "user", user.username):
            return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg=権限がありません (publish_content: DENIED)&level=error")
        ContentGrant.objects.get_or_create(content=content, contract=contract)
        spicedb.write_relationship("content", str(content.id), "published_to", "contract", str(contract.id))
        return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg={content.title} を {contract.name} に公開許可しました&level=success")
    except Exception as e:
        return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg=エラー: {e}&level=error")


def ungrant_content(request):
    if request.method != "POST":
        return HttpResponseRedirect(reverse("dashboard"))
    username = request.POST.get("user")
    content_id = request.POST.get("content_id")
    contract_id = request.POST.get("contract_id")
    try:
        user = PFUser.objects.get(username=username)
        content = Content.objects.get(id=content_id)
        contract = Contract.objects.get(id=contract_id)
        if not spicedb.check_permission("contract", str(contract.id), "publish_content", "user", user.username):
            return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg=権限がありません (publish_content: DENIED)&level=error")
        ContentGrant.objects.filter(content=content, contract=contract).delete()
        spicedb.delete_relationship("content", str(content.id), "published_to", "contract", str(contract.id))
        for t in contract.teams.all():
            ContentVisibility.objects.filter(content=content, team=t).delete()
            try:
                spicedb.delete_relationship("content", str(content.id), "displayed_in", "team", str(t.id))
            except Exception:
                pass
        return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg={content.title} の {contract.name} への公開許可を取り消しました&level=success")
    except Exception as e:
        return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg=エラー: {e}&level=error")


def show_content(request):
    if request.method != "POST":
        return HttpResponseRedirect(reverse("dashboard"))
    username = request.POST.get("user")
    content_id = request.POST.get("content_id")
    team_id = request.POST.get("team_id")
    try:
        user = PFUser.objects.get(username=username)
        content = Content.objects.get(id=content_id)
        if not spicedb.check_permission("content", str(content.id), "can_toggle", "user", user.username):
            return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg=権限がありません (can_toggle: DENIED)&level=error")
        if team_id:
            team = Team.objects.get(id=team_id)
        else:
            membership = TeamMembership.objects.filter(user=user, role="team_admin").select_related("team").first()
            if not membership:
                return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg=チーム所属がありません&level=error")
            team = membership.team
        ContentVisibility.objects.get_or_create(content=content, team=team)
        spicedb.write_relationship("content", str(content.id), "displayed_in", "team", str(team.id))
        return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg={content.title} を {team.name} に表示設定しました&level=success")
    except Exception as e:
        return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg=エラー: {e}&level=error")


def hide_content(request):
    if request.method != "POST":
        return HttpResponseRedirect(reverse("dashboard"))
    username = request.POST.get("user")
    content_id = request.POST.get("content_id")
    team_id = request.POST.get("team_id")
    try:
        user = PFUser.objects.get(username=username)
        content = Content.objects.get(id=content_id)
        if not spicedb.check_permission("content", str(content.id), "can_toggle", "user", user.username):
            return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg=権限がありません (can_toggle: DENIED)&level=error")
        if team_id:
            team = Team.objects.get(id=team_id)
        else:
            membership = TeamMembership.objects.filter(user=user, role="team_admin").select_related("team").first()
            if not membership:
                return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg=チーム所属がありません&level=error")
            team = membership.team
        ContentVisibility.objects.filter(content=content, team=team).delete()
        spicedb.delete_relationship("content", str(content.id), "displayed_in", "team", str(team.id))
        return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg={content.title} を {team.name} から非表示にしました&level=success")
    except Exception as e:
        return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg=エラー: {e}&level=error")


def enable_feature(request):
    if request.method != "POST":
        return HttpResponseRedirect(reverse("dashboard"))
    username = request.POST.get("user")
    team_id = request.POST.get("team_id")
    feature = request.POST.get("feature")
    try:
        user = PFUser.objects.get(username=username)
        team = Team.objects.get(id=team_id)
        if not spicedb.check_permission("team", str(team.id), "configure_features", "user", user.username):
            return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg=権限がありません (configure_features: DENIED)&level=error")
        TeamFeatureConfig.objects.get_or_create(team=team, feature=feature)
        rel = {"peek": "peek_enabled", "advice_history": "advice_history_enabled"}.get(feature)
        if rel:
            spicedb.write_relationship("team", str(team.id), rel, "user", "*")
        fl = {"peek": "Peek (画面閲覧)", "advice_history": "アドバイス履歴閲覧"}.get(feature, feature)
        return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg={team.name} の {fl} を有効にしました&level=success")
    except Exception as e:
        return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg=エラー: {e}&level=error")


def disable_feature(request):
    if request.method != "POST":
        return HttpResponseRedirect(reverse("dashboard"))
    username = request.POST.get("user")
    team_id = request.POST.get("team_id")
    feature = request.POST.get("feature")
    try:
        user = PFUser.objects.get(username=username)
        team = Team.objects.get(id=team_id)
        if not spicedb.check_permission("team", str(team.id), "configure_features", "user", user.username):
            return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg=権限がありません (configure_features: DENIED)&level=error")
        TeamFeatureConfig.objects.filter(team=team, feature=feature).delete()
        rel = {"peek": "peek_enabled", "advice_history": "advice_history_enabled"}.get(feature)
        if rel:
            spicedb.delete_relationship("team", str(team.id), rel, "user", "*")
        fl = {"peek": "Peek (画面閲覧)", "advice_history": "アドバイス履歴閲覧"}.get(feature, feature)
        return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg={team.name} の {fl} を無効にしました&level=success")
    except Exception as e:
        return HttpResponseRedirect(reverse("dashboard") + f"?user={username}&msg=エラー: {e}&level=error")
