"""
Статистика
"""

from django.db.models import Sum, Avg, Count, Q
from datetime import datetime
from typing import Optional, Dict, Any
from django.contrib.auth import get_user_model

User = get_user_model()

class UserStatistics:
    pass

class StatisticsService:
    """
    Расчет статистики.
    
    Объекты с периодами должны получаться **ПО НАЧАЛЬНОЙ ДАТЕ**
    """
    pass

    @classmethod
    def test(cls):
        pass
