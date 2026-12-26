from wagtail import hooks
from wagtail.admin.ui.components import Component

from practice.admin_setup import is_practice_lead

from .status import problems


class SystemStatusPanel(Component):
    """Home page notice about technical problems; not shown while everything works."""

    name = "system_status"
    order = 2
    template_name = "operations/admin/system_status.html"

    def __init__(self, found):
        self.found = found

    def get_context_data(self, parent_context):
        return {"problems": self.found}


@hooks.register("construct_homepage_panels")
def add_system_status_panel(request, panels):
    if (request.user.is_superuser or is_practice_lead(request.user)) and (found := problems()):
        panels.insert(0, SystemStatusPanel(found))
