
class Clitic:

    def __str__(self) -> str:
        raise NotImplementedError()


class Enclitic(Clitic):

    def __radd__(self, phrase: tuple) -> tuple:
        *init, last = phrase
        return tuple((*init, f'{last}{self}'))


class Ordinal(Enclitic):
    ''' An abstraction of the ordinal clitic,
        which usually takes the form 'th'.
    '''

    def __str__(self) -> str:
        return str(th())

    def __radd__(self, phrase: tuple[str]) -> tuple[str]:

        assert isinstance(phrase, tuple), phrase
        assert all(isinstance(x, str) for x in phrase), phrase
        *init, last = phrase

        if last.endswith('one'):
            return tuple((*init, f'{last.removesuffix('one')}first'))

        if last.endswith('two'):
            return tuple((*init, f'{last.removesuffix('two')}second'))

        if last.endswith('three'):
            return tuple((*init, f'{last.removesuffix('three')}third'))

        return tuple((*init, last + th()))


class th:
    ''' The usual surface form of the ordinal clitic.
    '''
    
    def __str__(self) -> str:
        return 'th'

    def __radd__(self, root: str) -> str:

        if root.endswith('ve'):
            # 'five' -> 'fifth'
            # 'twelve' -> 'twelfth'
            return f'{root.removesuffix('ve')}f{self}'

        if root.endswith('ne'):
            # 'nine' -> 'ninth'
            return f'{root.removesuffix('e')}{self}'

        if root.endswith('ght'):
            # 'eight' -> 'eighth'
            # 'nought' -> 'noughth'
            return f'{root.removesuffix('t')}{self}'

        if root.endswith('y'):
            # 'sixty' -> 'sixtieth'
            return f'{root.removesuffix('y')}ie{self}'

        return f'{root}{self}'