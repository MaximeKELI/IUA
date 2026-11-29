from django.db import migrations, models
from django.utils.text import slugify


def backfill_slugs(apps, schema_editor):
    Program = apps.get_model("academic", "Program")
    for p in Program.objects.all():
        if p.slug:
            continue
        base = slugify(f"{p.degree_level}-{p.code}-{p.name}")[:260] or slugify(p.code) or str(p.id)[:8]
        slug = base
        n = 2
        while Program.objects.filter(slug=slug).exclude(pk=p.pk).exists():
            slug = f"{base}-{n}"
            n += 1
        p.slug = slug
        p.save(update_fields=["slug"])


class Migration(migrations.Migration):
    dependencies = [
        ("academic", "0007_teacher_workspace_v1"),
    ]

    operations = [
        migrations.AddField(
            model_name="program",
            name="slug",
            field=models.SlugField(blank=True, max_length=280),
        ),
        migrations.AddField(
            model_name="program",
            name="is_public",
            field=models.BooleanField(db_index=True, default=False),
        ),
        migrations.AddField(
            model_name="program",
            name="entry_level",
            field=models.CharField(blank=True, help_text="Ex. BAC+3", max_length=64),
        ),
        migrations.AddField(
            model_name="program",
            name="study_modes",
            field=models.CharField(blank=True, help_text="Ex. Initial, Continu", max_length=128),
        ),
        migrations.AddField(
            model_name="program",
            name="internship_required",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="program",
            name="campus_location",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="program",
            name="sector",
            field=models.CharField(blank=True, max_length=128),
        ),
        migrations.AddField(
            model_name="program",
            name="presentation",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="program",
            name="admission_conditions",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="program",
            name="careers",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="program",
            name="contact_info",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="program",
            name="keywords",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="program",
            name="director_name",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AlterModelOptions(
            name="program",
            options={"ordering": ["degree_level", "name"]},
        ),
        migrations.RunPython(backfill_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="program",
            name="slug",
            field=models.SlugField(blank=True, max_length=280, unique=True),
        ),
    ]
