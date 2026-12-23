#from __future__ import annotations


def example_function(): 
  class LocalType:
    value: int = 1

  class MyClass:
    item: LocalType

  import typing
  hints = typing.get_type_hints(MyClass)
  print(hints)
  
example_function()

from typing import get_type_hints


def test_get_type_hints():
    
    class A:
        a: str
    
    class B:
        a: A
        
    annos = get_type_hints(B)
    print(annos)
        
        
if __name__ == '__main__':
    test_get_type_hints()