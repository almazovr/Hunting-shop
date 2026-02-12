from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Получает значение из словаря по ключу"""
    return dictionary.get(key, '')

@register.filter
def attr_label(attr_name):
    """Преобразует имя атрибута в человекочитаемый формат"""
    labels = {
        'caliber': 'Калибр',
        'barrel_length': 'Длина ствола',
        'type': 'Тип',
        'subtype': 'Подтип',
        'country': 'Страна',
        'country_of_origin': 'Страна происхождения',
        'steel_grade': 'Марка стали',
        'muzzle_energy_joules': 'Энергия',
        'material': 'Материал',
        'weight': 'Вес',
        'length': 'Длина',
        'capacity': 'Емкость магазина',
    }
    return labels.get(attr_name, attr_name.replace('_', ' ').capitalize())