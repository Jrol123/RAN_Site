from django.db import migrations
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
# from users.models import   # Импортируйте ваши модели, если нужно

def create_groups(apps, schema_editor):
    # Создаем группы
    groups = [
        'Сотрудник',
        'Руководитель отдела',
        'Руководитель темы гос. задания',
        'Секретарь',
        'Администратор'
    ]
    
    for group_name in groups:
        Group.objects.get_or_create(name=group_name)

    # Опционально: добавляем права к группам
    # Пример: найдем все права на добавление, изменение и удаление для какой-либо модели
    # content_type = ContentType.objects.get_for_model(YourModel)
    # permissions = Permission.objects.filter(content_type=content_type)
    # 
    # group = Group.objects.get(name='Руководитель отдела')
    # group.permissions.add(*permissions)

class Migration(migrations.Migration):
    dependencies = [
        ('users', '0001_initial'),  # Зависимость от вашей первой миграции
    ]

    operations = [
        migrations.RunPython(create_groups),
    ]