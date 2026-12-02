# app/exceptions.py – власні винятки програми.

class ReportError(Exception):
    """Базова помилка програми зіставлення товарів."""
    pass

class DataFileError(ReportError):
    """Коли виникає помилка з файлом даних."""
  
class InvalidRowError(ReportError):
    """Коли виникає помилка з рядком даних."""