class Suffix:

    def __str__(self) -> str:
        raise NotImplementedError()

    def __radd__(self, root) -> str:
        return f'{root}{self}'
