from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [("tracker", "0002_modelado"), ("incidents", "0001_initial")]
    operations = [
        migrations.AddField(model_name="thermalalert", name="incident", field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="alerts", to="incidents.incident")),
    ]
