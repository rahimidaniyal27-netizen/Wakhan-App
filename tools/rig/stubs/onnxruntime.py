"""Empty stand-in: the rig never runs a model."""
class _Any:
    def __init__(s,*a,**k): pass
    def __call__(s,*a,**k): return _Any()
    def __getattr__(s,n): return _Any()
def __getattr__(n): return _Any
