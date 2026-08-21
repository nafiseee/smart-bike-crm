import pytest
from validators.validators import (
    name_validate, 
    phone_validate, 
    capacity_validate, 
    id_validate
)

def test_name_validate():
    # Позитивные сценарии
    assert name_validate("Иванов Иван") is True
    assert name_validate("Салтыков Щедрин") is True
    
    # Негативные сценарии (должно возвращать False)
    assert name_validate("иванов иван") is False  # С маленькой буквы
    assert name_validate("ИвановИван") is False   # Без пробела
    assert name_validate("Иван") is False         # Только одно слово
    assert name_validate("Ivanov Ivan") is False  # Латиница

def test_phone_validate():
    # Позитивные сценарии
    assert phone_validate("+79274262645") is True
    assert phone_validate("89274262645") is True
    
    # Негативные сценарии
    assert phone_validate("9274262645") is False    # Без префикса
    assert phone_validate("+792742626451") is False # Лишняя цифра
    assert phone_validate("номер8927426") is False  # Буквы в строке

def test_capacity_validate():
    # Позитивные сценарии
    assert capacity_validate("15") is True
    assert capacity_validate("15.5") is True
    assert capacity_validate("0.5") is True
    
    # Негативные сценарии
    assert capacity_validate("abc") is False
    assert capacity_validate("15,5") is False       # Запятая вместо точки
    assert capacity_validate("-5.5") is False       # Отрицательное число

def test_id_validate():
    # Позитивные сценарии
    assert id_validate("12345") is True
    assert id_validate("1") is True
    
    # Негативные сценарии
    assert id_validate("01234") is False  # Начинается с нуля
    assert id_validate("0") is False      # Просто ноль
    assert id_validate("abc") is False    # Буквы