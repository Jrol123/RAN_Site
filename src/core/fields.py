from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Uint1Field(models.PositiveSmallIntegerField):
    description = "Unsigned 1-byte integer (0 to 255)"

    def __init__(self, *args, **kwargs):
        kwargs['validators'] = [MinValueValidator(0), MaxValueValidator(255)]
        super().__init__(*args, **kwargs)

class Uint2Field(models.PositiveIntegerField):
    description = "Unsigned 2-byte integer (0 to 65535)"

    def __init__(self, *args, **kwargs):
        kwargs['validators'] = [MinValueValidator(0), MaxValueValidator(65535)]
        super().__init__(*args, **kwargs)

class Uint4Field(models.PositiveBigIntegerField):
    description = "Unsigned 4-byte integer (0 to 4294967295)"

    def __init__(self, *args, **kwargs):
        kwargs['validators'] = [MinValueValidator(0), MaxValueValidator(4294967295)]
        super().__init__(*args, **kwargs)
