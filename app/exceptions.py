# app/exceptions.py – власні винятки програми.


class ReportError(Exception):
    """Базова помилка асистента торгового представника."""


class DataFileError(ReportError):
    """Проблема з файлом даних: файлу немає або в ньому бракує стовпців."""
