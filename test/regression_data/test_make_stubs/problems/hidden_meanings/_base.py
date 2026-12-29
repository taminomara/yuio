import os
import yuio._typing_ext as _tx
from pkg._star import *

class Child(FromStar): ...

if os.name == "nt":
    class Windows: ...

class Posix: ...

class Replaced: ...

if os.name == "nt":
    Replaced = Posix

Renamed = Posix
