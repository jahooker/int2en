from .suffixes import Suffix


class Clitic:

    def __str__(self) -> str:
        raise NotImplementedError()


class Enclitic(Clitic):

    def __radd__(self, phrase: tuple[str, ...]) -> tuple[str, ...]:
        *init, last = phrase
        return (*init, f'{last}{self}')


class Ordinal(Enclitic):
    ''' An abstraction of the ordinal clitic,
        which usually takes the form 'th'.
    '''

    def __str__(self) -> str:
        return str(th())

    def __radd__(self, phrase: tuple[str, ...]) -> tuple[str, ...]:

        assert isinstance(phrase, tuple), phrase
        assert all(isinstance(x, str) for x in phrase), phrase
        *init, last = phrase

        special_cases = {
            'one':  f'fir{st()}',
            'two':   'second',
            'three': 'third',
        }

        for cardinal, ordinal in special_cases.items():
            if last.endswith(cardinal):
                return (*init, last.removesuffix(cardinal) + ordinal)

        return (*init, last + th())


class th(Suffix):
    ''' The usual surface form of the ordinal clitic.
    '''

    def __str__(self) -> str:
        return 'th'
    
    def epenthetic(self) -> str:
        return f'e{self}'

    def __radd__(self, root: str) -> str:

        if root.endswith('ve'):
            # 'five' -> 'fifth'
            # 'twelve' -> 'twelfth'
            return f'{root.removesuffix("ve")}f{self}'

        if root.endswith('ne'):
            # 'nine' -> 'ninth'
            return f'{root.removesuffix("e")}{self}'

        if root.endswith('ght'):
            # 'eight' -> 'eighth'
            # 'nought' -> 'noughth'
            return f'{root.removesuffix("t")}{self}'

        if root.endswith('y'):
            # 'sixty' -> 'sixtieth'
            return f'{root.removesuffix("y")}i{self.epenthetic()}'

        if root.endswith('o'):
            # NOTE This is a customisation point
            # https://en.wiktionary.org/wiki/zeroth#English
            # https://en.wiktionary.org/wiki/zeroeth#English
            # 'zero' -> 'zeroth'
            return f'{root}{self.epenthetic()}'

        return super().__radd__(root)


class st(Suffix):
    ''' The form that the ordinal clitic adopts in 'first'.
    '''

    def __str__(self) -> str:
        return 'st'
