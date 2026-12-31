import os
from typing import Any, Self, Type, Union

from . import configio
from . import spec
from . import validators
from .json import JsonWriter
from .toml import TomlWriter


def autoloaded[T: "ConfigSpec"](cls: type[T]) -> T:
    """Acts as a temporary fix to issues with autoloaded configuration classes in
    certain type checkers. This was originally intended to fix mypy typechecking,
    but mypy doesn't actually check class decorators."""
    if not cls._AUTO_LOAD:
        raise ValueError("Decorator expects an autoloaded configuration class.")
    if cls._INST is None:
        raise ValueError("Instance was not loaded somehow.")
    return cls


class _ConfigSpecMeta(spec.ConfigSectionMeta):
    """handles getting of attributes"""

    _WRITER: Type[configio.ConfigurationWriter] | None
    _DEFAULT_FILE: str | None
    _AUTO_LOAD: bool
    _CREATE_FILE: bool
    _INST: Union["ConfigSpec", None]

    def __new__(
        cls,
        name,
        bases,
        namespace,
        default_file: str | None = None,  # automatically load a specific file
        writer=None,
        create_file: bool = False,  # create the default file if not exists
        auto_load: bool = True,
        **kwargs,
    ):
        namespace["_INST"] = None
        namespace["_DEFAULT_FILE"] = default_file
        namespace["_WRITER"] = writer
        namespace["_CREATE_FILE"] = create_file
        namespace["_AUTO_LOAD"] = auto_load

        return super().__new__(cls, name, bases, namespace)

    def __getattribute__(self, name):
        """get attributes from active instance if available"""
        inst = object.__getattribute__(self, "_INST")
        if inst is not None and name in inst._ALL_FIELDS.keys():
            return inst.__getattribute__(name)

        return super().__getattribute__(name)

    def __setattr__(self, name, value):
        """set attributes from active instance if available"""
        inst = object.__getattribute__(self, "_INST")
        if inst is not None and name in inst._ALL_FIELDS.keys():
            return inst.__setattr__(name, value)

        return super().__setattr__(name, value)


class ConfigSpec(spec.Section, metaclass=_ConfigSpecMeta):

    @classmethod
    def __init_subclass__(
        cls,
        **kwargs,
    ):
        super().__init_subclass__(**kwargs)
        if not cls._AUTO_LOAD:
            return

        if cls._WRITER is None or cls._DEFAULT_FILE is None:
            raise ValueError("config writer is not specified")

        exists = os.path.exists(cls._DEFAULT_FILE)
        if exists and not os.path.isfile(cls._DEFAULT_FILE):
            raise Exception(f"configuration file: {cls._DEFAULT_FILE} is not a file")

        if exists:
            cls._INST = cls(cls._WRITER.load(cls._DEFAULT_FILE))
        if not exists and cls._CREATE_FILE:
            default = cls()
            cls._WRITER.dump(cls._DEFAULT_FILE, default)
            cls._INST = default
        if not exists and not cls._CREATE_FILE:
            raise FileNotFoundError(cls._DEFAULT_FILE)

    def __init__(self, value: dict[str, Any] | None = None, /):
        if value is None and not self._has_default:
            raise Exception("Configuration does not have a full default value")

        super().__init__(value or self._default_value)

    @classmethod
    def load(cls, file=None, writer=None, /, create_file: bool = False) -> Self:
        file = file or cls._DEFAULT_FILE
        writer = writer or cls._WRITER

        if writer is None:
            raise ValueError("no writer specified")
        if file is None:
            raise Exception("No file specified")

        if cls._CREATE_FILE or create_file:
            exists = os.path.exists(file)
            if not exists:
                inst = cls()
                writer.dump(file, inst)
                return inst

        return cls(writer.load(file))

    def save(
        self, file=None, writer: Type[configio.ConfigurationWriter] | None = None, /
    ):
        file = file or self._DEFAULT_FILE
        writer = writer or self._WRITER

        if writer is None:
            raise ValueError("no writer specified")
        if file is None:
            raise Exception("No file specified")

        writer.dump(file, self)

    def reset(self):
        """This does not work on auto loaded config"""
        if not self._has_default:
            raise Exception("Configuration does not have a full default value")
        self._value = {
            self._FIELD_NAME_MAP[name]: self._ALL_FIELDS[self._FIELD_NAME_MAP[name]](
                val
            )
            for name, val in self._default_value.items()
        }

    @classmethod
    def reset_global(cls):
        """reset config on auto loaded config"""
        if cls._INST is None:
            return

        if not cls._has_default:
            raise Exception("Configuration does not have a full default value")
        cls._INST._value = {
            cls._FIELD_NAME_MAP[name]: cls._ALL_FIELDS[cls._FIELD_NAME_MAP[name]](val)
            for name, val in cls._default_value.items()
        }


__all__ = [
    "ConfigSpec",
    "_ConfigSpecMeta",
    "spec",
    "validators",
    "configio",
    "JsonWriter",
    "TomlWriter",
]
