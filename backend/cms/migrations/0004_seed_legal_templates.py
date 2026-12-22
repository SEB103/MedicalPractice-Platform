"""Create the legal pages that do not exist yet from the built-in templates (never overwrites)."""

from django.db import migrations


def seed(apps, schema_editor):
    from cms.legal_templates import TEMPLATES, stream_value

    LegalPage = apps.get_model("cms", "LegalPage")
    existing = set(LegalPage.objects.values_list("slug", flat=True))
    for slug, template in TEMPLATES.items():
        if slug not in existing:
            LegalPage.objects.create(
                slug=slug,
                title=template["title"],
                intro=template["intro"],
                sections=stream_value(slug),
            )


class Migration(migrations.Migration):
    dependencies = [("cms", "0003_legalpage_review"), ("patients", "0005_privacy_notice")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
