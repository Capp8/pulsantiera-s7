"""Lo schermo aggiuntivo su macOS non c'è ancora: il telefono propone solo di duplicare i monitor."""

from contextlib import asynccontextmanager


def nome() -> str | None:
    return None


@asynccontextmanager
async def acceso():
    raise OSError("su Mac lo schermo aggiuntivo non c'è")
    yield


def spegni_se_serve() -> None:
    pass
