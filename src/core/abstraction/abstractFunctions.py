def get_object_or_none(klass, *args, **kwargs):
    try:
        return klass._default_manager.get(*args, **kwargs)
    except klass.DoesNotExist:
        return None


def calculate_total_affiliation(authors, count_foreign_work: int) -> float:
    """Высчитывание `float` аффиляции

    Returns:
        float: Настоящая аффиляция объекта
    """
    authors_count = len(authors)

    sum_authors = sum(1 / author.int_affiliation for author in authors)
    result = sum_authors / (authors_count + count_foreign_work)

    return result
