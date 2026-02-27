from django.contrib import admin
from core.models import (
    PFUser,
    Contract,
    Team,
    TeamMembership,
    Content,
    ContentGrant,
    ContentVisibility,
)

admin.site.register(PFUser)
admin.site.register(Contract)
admin.site.register(Team)
admin.site.register(TeamMembership)
admin.site.register(Content)
admin.site.register(ContentGrant)
admin.site.register(ContentVisibility)
