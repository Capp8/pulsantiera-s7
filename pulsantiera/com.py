"""Thread per le chiamate COM, che non amano cambiarlo: uno per ogni argomento.

Su macOS COM non c'è: resta solo il thread, che mette in fila i lavori.
"""

import functools
from concurrent.futures import ThreadPoolExecutor

from . import MAC

if MAC:
    _prepara = None
else:
    from comtypes import CoInitialize as _prepara


def thread_com(nome: str):
    """Crea un thread e restituisce il decoratore che vi esegue le funzioni, attendendole."""
    thread = ThreadPoolExecutor(1, thread_name_prefix=nome, initializer=_prepara)

    def nel_thread(funzione):
        @functools.wraps(funzione)
        def chiamata(*argomenti, **opzioni):
            return thread.submit(funzione, *argomenti, **opzioni).result(timeout=15)

        return chiamata

    return nel_thread


nel_thread_com = thread_com("com")  # audio e icone
