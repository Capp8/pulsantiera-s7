"""Thread per le chiamate COM, che non amano cambiarlo: uno per ogni argomento."""

import functools
from concurrent.futures import ThreadPoolExecutor

import comtypes


def thread_com(nome: str):
    """Crea un thread e restituisce il decoratore che vi esegue le funzioni, attendendole."""
    thread = ThreadPoolExecutor(1, thread_name_prefix=nome, initializer=comtypes.CoInitialize)

    def nel_thread(funzione):
        @functools.wraps(funzione)
        def chiamata(*argomenti, **opzioni):
            return thread.submit(funzione, *argomenti, **opzioni).result(timeout=15)

        return chiamata

    return nel_thread


nel_thread_com = thread_com("com")  # audio e icone
