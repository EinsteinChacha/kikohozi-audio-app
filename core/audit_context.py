import threading

_local = threading.local()

def set_actor(user):
    _local.actor = user

def get_actor():
    return getattr(_local, "actor", None)
