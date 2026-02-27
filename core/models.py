from django.db import models


class PFUser(models.Model):
    username = models.CharField(max_length=100, unique=True)
    display_name = models.CharField(max_length=100)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.display_name} ({self.username})"


class Contract(models.Model):
    name = models.CharField(max_length=100)
    admin = models.ForeignKey(
        PFUser, on_delete=models.CASCADE, related_name="admin_contracts"
    )

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class Team(models.Model):
    name = models.CharField(max_length=100)
    parent_contract = models.ForeignKey(
        Contract, on_delete=models.CASCADE, related_name="teams"
    )

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class TeamMembership(models.Model):
    ROLE_CHOICES = [
        ("team_admin", "Team Admin"),
        ("member", "Member"),
    ]
    user = models.ForeignKey(
        PFUser, on_delete=models.CASCADE, related_name="team_memberships"
    )
    team = models.ForeignKey(
        Team, on_delete=models.CASCADE, related_name="memberships"
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)

    class Meta:
        unique_together = ["user", "team"]
        ordering = ["id"]

    def __str__(self):
        return f"{self.user.display_name} -> {self.team.name} ({self.role})"


class Content(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.title


class ContentGrant(models.Model):
    content = models.ForeignKey(
        Content, on_delete=models.CASCADE, related_name="grants"
    )
    contract = models.ForeignKey(
        Contract, on_delete=models.CASCADE, related_name="content_grants"
    )

    class Meta:
        unique_together = ["content", "contract"]
        ordering = ["id"]

    def __str__(self):
        return f"{self.content.title} -> {self.contract.name}"


class ContentVisibility(models.Model):
    content = models.ForeignKey(
        Content, on_delete=models.CASCADE, related_name="visibilities"
    )
    team = models.ForeignKey(
        Team, on_delete=models.CASCADE, related_name="content_visibilities"
    )

    class Meta:
        unique_together = ["content", "team"]
        ordering = ["id"]

    def __str__(self):
        return f"{self.content.title} -> {self.team.name}"


class TeamFeatureConfig(models.Model):
    FEATURE_CHOICES = [
        ("peek", "Peek"),
        ("advice_history", "Advice History"),
    ]
    team = models.ForeignKey(
        Team, on_delete=models.CASCADE, related_name="feature_configs"
    )
    feature = models.CharField(max_length=50, choices=FEATURE_CHOICES)

    class Meta:
        unique_together = ["team", "feature"]
        ordering = ["id"]

    def __str__(self):
        return f"{self.team.name} - {self.feature}"
