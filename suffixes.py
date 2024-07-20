

class Suffix:

    def __str__(self) -> str:
        raise NotImplementedError()

    def __radd__(self, root) -> str:
        return f'{root}{self}'


class st(Suffix):
    ''' The ordinal suffix 'st', which occurs only in 'first'.
    '''

    def __str__(self) -> str:
        return 'st'

class th(Suffix):
    ''' The ordinal suffix 'th'.
    '''

    def __str__(self) -> str:
        return 'th'

    def __radd__(th, root) -> str:

        if root.endswith('ve'):
            # 'five' -> 'fifth'
            # 'twelve' -> 'twelfth'
            return f'{root.removesuffix('ve')}f{th}'

        if root.endswith('ne'):
            # 'nine' -> 'ninth'
            return f'{root.removesuffix('e')}{th}'

        if root.endswith('ght'):
            # 'eight' -> 'eighth'
            return f'{root.removesuffix('t')}{th}'

        if root.endswith('y'):
            # 'sixty' -> 'sixtieth'
            return f'{root.removesuffix('y')}ie{th}'

        return super().__radd__(root)


class teen(Suffix):

    def __str__(self) -> str:
        return 'teen'

    def __radd__(teen, root) -> str:

        if root.endswith('ve'):
            # 'five' -> 'fifteen'
            return f'{root.removesuffix('ve')}f{teen}'

        if root.endswith('ght'):
            # 'eight' -> 'eighteen'
            return f'{root.removesuffix('t')}{teen}'

        return super().__radd__(root)


class ty(Suffix):

    def __str__(self) -> str:
        return 'ty'

    def __radd__(ty, root) -> str:

        if root.endswith('ve'):
            # 'five' -> 'fifty'
            return f'{root.removesuffix('ve')}f{ty}'

        if root.endswith('ght'):
            # 'eight' -> 'eighty'
            return f'{root.removesuffix('t')}{ty}'

        return super().__radd__(root)
