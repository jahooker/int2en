class Suffix:

    def __str__(self) -> str:
        raise NotImplementedError()

    def __radd__(self, root) -> str:
        return f'{root}{self}'


class teen(Suffix):

    def __str__(self) -> str:
        return 'teen'

    def __radd__(teen, root: str) -> str:

        if root.endswith('ve'):
            # 'five' -> 'fifteen'
            return f'{root.removesuffix("ve")}f{teen}'

        if root.endswith('ght'):
            # 'eight' -> 'eighteen'
            return f'{root.removesuffix("t")}{teen}'

        return super().__radd__(root)


class ty(Suffix):

    def __str__(self) -> str:
        return 'ty'

    def __radd__(ty, root) -> str:

        if root.endswith('ve'):
            # 'five' -> 'fifty'
            return f'{root.removesuffix("ve")}f{ty}'

        if root.endswith('ght'):
            # 'eight' -> 'eighty'
            return f'{root.removesuffix("t")}{ty}'

        return super().__radd__(root)
