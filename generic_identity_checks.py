import unittest
from typing import Generic,TypeVar
from pydantic import BaseModel,create_model
from generic_identity import GenericIdentityRegistry

class NativeRegistryTest(unittest.TestCase):
    def test_declared_identity(self):
        T=TypeVar('T')
        class Page(BaseModel,Generic[T]):value:T
        reg=GenericIdentityRegistry();cls=reg.declare('page',Page,(int|None,))
        obj=reg.resolve('page')(value=1)
        holder=create_model('Holder',page=(cls,...))
        self.assertIs(holder(page=reg.require_instance('page',obj)).page,obj)
        with self.assertRaises(ValueError):reg.declare('page',Page,(str,))
        with self.assertRaises(ValueError):reg.require_instance('page',Page[str](value='1'))

    def test_only_explicit_final_types(self):
        T=TypeVar('T')
        class Page(BaseModel,Generic[T]):value:T
        reg=GenericIdentityRegistry()
        for arg in (None,T,list[T],'int'):
            with self.assertRaises(ValueError):reg.declare('page',Page,(arg,))
        self.assertIs(reg.declare('page',Page,(type(None),)),reg.resolve('page'))
        with self.assertRaises(ValueError):reg.resolve('unknown')
