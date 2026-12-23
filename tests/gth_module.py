from typing import get_type_hints


def describe(clz):
    
    annos = get_type_hints(clz)
    print(annos)
    return clz
