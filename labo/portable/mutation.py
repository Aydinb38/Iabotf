"""Contre-epreuves : charge une copie d'un module dont une operation est changee expres (jamais dans le fichier)."""
from __future__ import annotations

import itertools
import types
from pathlib import Path

_numero = itertools.count()


def module(origine, avant: str, apres: str):
    texte = Path(origine.__file__).read_text(encoding="utf-8")
    if texte.count(avant) != 1:
        raise ValueError(f"contre-epreuve : « {avant} » trouve {texte.count(avant)} fois dans {Path(origine.__file__).name}")
    m = types.ModuleType(f"{origine.__name__}_change_{next(_numero)}")
    m.__file__, m.__package__ = origine.__file__, origine.__package__
    exec(compile(texte.replace(avant, apres), f"{origine.__file__} (change expres)", "exec"), m.__dict__)
    return m
