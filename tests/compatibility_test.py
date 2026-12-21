"""Exercise XDataTrees against the updated DataTrees parameter boundary."""
import dataclasses as dc
import inspect
import weakref
from typing import Optional

import pytest
from lxml import etree

from datatrees import field_docs
from xdatatrees import Attribute, TextContent, TextElement, XmlSerializationSpec, xdatatree, xfield


@pytest.mark.parametrize("options", [{"repr_": False}, {"repr": False}])
def test_representation_option_and_legacy_keyword(options):
    @xdatatree(**options)
    class Model:
        value: int = xfield(default=3, ftype=Attribute)

    assert Model.__repr__ is object.__repr__
    assert Model().value == 3


@pytest.mark.parametrize("frozen", [False, True])
def test_slotted_keyword_only_xml_roundtrip(frozen):
    @xdatatree(slots=True, frozen=frozen, kw_only=True, match_args=False)
    class Model:
        value: int = xfield(default=3, ftype=Attribute, doc="Number of items")

    original = Model(value=8)
    assert not hasattr(original, "__dict__")
    assert not hasattr(Model, "__match_args__")
    with pytest.raises(TypeError):
        Model(8)
    spec = XmlSerializationSpec(Model, "model")
    element = spec.serialize(original)
    assert etree.tostring(element) == b'<model value="8"/>'
    restored, status = spec.deserialize(element)
    assert restored == original
    assert restored.value == 8
    assert not status.contains_unknown_attributes
    assert field_docs(Model, "value") == "Number of items"
    if "doc" in inspect.signature(dc.field).parameters:
        assert next(f for f in dc.fields(Model) if f.name == "value").doc == "Number of items"
    if frozen:
        with pytest.raises(dc.FrozenInstanceError):
            original.value = 9


def test_weakref_slot_runtime_support():
    class Definition:
        value: int = xfield(default=3, ftype=Attribute)

    if "weakref_slot" not in inspect.signature(dc.dataclass).parameters:
        with pytest.raises(TypeError, match="weakref_slot"):
            xdatatree(slots=True, weakref_slot=True)(Definition)
        return
    model = xdatatree(slots=True, weakref_slot=True)(Definition)
    instance = model()
    assert weakref.ref(instance)() is instance


@pytest.mark.parametrize("annotation", [Optional[str], str | None])
def test_optional_text_xml_roundtrip(annotation):
    class Definition:
        __annotations__ = {"text": annotation}
        text = xfield(ftype=TextContent)

    model = xdatatree(Definition)
    spec = XmlSerializationSpec(model, "message")
    original = model(text="hello")
    xml = spec.serialize(original)
    restored, _ = spec.deserialize(xml)
    assert restored.text == "hello"
    assert etree.tostring(xml) == b'<message>hello</message>'


def test_unknown_decorator_option_is_rejected():
    with pytest.raises(TypeError, match="unexpected"):
        xdatatree(unknown_option=True)


@pytest.mark.parametrize("annotation,expected", [
    (Optional[list[str]], ["a", "b"]),
    (list[str] | None, ["a", "b"]),
    (Optional[tuple[str, ...]], ("a", "b")),
    (tuple[str, ...] | None, ("a", "b")),
])
def test_optional_collection_xml_roundtrip(annotation, expected):
    class Definition:
        __annotations__ = {"items": annotation}
        items = xfield(default=None, ftype=TextElement, ename="item")

    model = xdatatree(Definition)
    spec = XmlSerializationSpec(model, "items")
    xml = etree.fromstring(b'<items><item>a</item><item>b</item></items>')
    restored, _ = spec.deserialize(xml)
    assert restored.items == expected
    assert etree.tostring(spec.serialize(restored)) == etree.tostring(xml)
    empty_xml = spec.serialize(model(items=None))
    assert etree.tostring(empty_xml) == b'<items/>'
    empty, _ = spec.deserialize(empty_xml)
    assert empty.items is None


@pytest.mark.skipif("decorator" not in inspect.signature(dc.make_dataclass).parameters,
                    reason="make_dataclass(decorator=) requires Python 3.14+")
def test_native_factory_accepts_xdatatree_directly():
    model = dc.make_dataclass(
        "Model", [("value", int, xfield(default=3, ftype=Attribute))],
        decorator=xdatatree, repr=False, slots=True, kw_only=True,
    )
    original = model(value=8)
    assert model.__repr__ is object.__repr__
    assert not hasattr(original, "__dict__")
    spec = XmlSerializationSpec(model, "model")
    restored, _ = spec.deserialize(spec.serialize(original))
    assert restored.value == 8
