#!python3
import random
import time

def parenthesised(s: str) -> str:
    return f'({s})'

def init(l: list) -> list:
    match l:
        case []:
            raise Exception([])
        case (*xs, _):
            return xs

def tail(l: list) -> list:
    match l:
        case []:
            raise Exception([])
        case (_, *xs):
            return xs

def head(l: list):
    match l:
        case []:
            raise Exception([])
        case (x, *_):
            return x

def last(l: list):
    match l:
        case []:
            raise Exception([])
        case (*_, x):
            return x

def decompose_to_list(y: int) -> list[int]:
    # y = a × 10 + b
    assert y >= 0
    if y < 10: return [y]
    a, b = divmod(y, 10)
    return [*decompose_to_list(a), b]

def decompose_to_dict(y: int) -> dict[int, int]:
    # y = a × 10 + b
    assert y >= 0
    if y < 10: return {1: y}
    a, b = divmod(y, 10)
    return {k * 10: v for k, v in decompose_to_dict(a).items()} | {1: b}

def present_list(decomposition: list[int]) -> str:
    match decomposition:
        case [int(a)]:
            return str(a)
        case [int(a), int(b)]:
            return f'{a} × 10 + {b}'
        case [*a, int(b), int(c)]:
            return f'({present_list([*a, b])}) × 10 + {c}'

def present_list_v2(decomposition: list[int], *, x: int = 10) -> str:
    match decomposition:
        case [int(a)]:
            return str(a)
        case [*a, int(b)]:
            return f'{present_list_v2(a, x=x*10)} × {x} + {b}'


class Recursion:

    class LTR:

        class InitLast:
            '''
                [1,2,3,4] -> (((((), 1), 2), 3), 4)
            '''

            @classmethod
            def from_list(cls, l: list) -> tuple:
                match l:
                    case []:
                        return ()
                    case (*xs, x):
                        return cls.from_list(xs), x

            @classmethod
            def to_list(cls, t: tuple) -> list:
                match t:
                    case ():
                        return []
                    case (xs, x):
                        return [*cls.to_list(xs), x]
                    case _:
                        raise Exception(t)

            @staticmethod
            def just(x) -> tuple:
                return ((), x)

            @classmethod
            def head(cls, t: tuple) -> tuple:
                match t:
                    case ():
                        raise Exception(())
                    case ((), x):
                        return x
                    case (xs, _):
                        return cls.head(xs)

            @classmethod
            def tail(cls, t: tuple) -> tuple:
                match t:
                    case ():
                        raise Exception(())
                    case ((), _):
                        return ()
                    case (xs, x):
                        return cls.tail(xs), x

            @classmethod
            def init(cls, t: tuple) -> tuple:
                match t:
                    case ():
                        raise Exception(())
                    case (xs, x):
                        return xs

            @classmethod
            def last(cls, t: tuple):
                match t:
                    case ():
                        raise Exception(())
                    case (xs, x):
                        return x

            @classmethod
            def isvalid(cls, t: tuple) -> bool:
                match t:
                    case ():
                        return True
                    case (xs, x):
                        return cls.isvalid(xs)
                    case _:
                        return False

            @classmethod
            def decompose(cls, y: int) -> tuple:
                # y = a × 10 + b
                assert y >= 0
                if y < 10: return cls.just(y)
                a, b = divmod(y, 10)
                return cls.append(cls.decompose(a), b)

            @classmethod
            def append(cls, x, y):
                return x, y

            @classmethod
            def present(cls, decomposition: tuple) -> str:
                match decomposition:
                    case ():
                        return ''
                    case ((), a):
                        return str(a)
                    case (((), a), b):
                        return f'{a} × 10 + {b}'
                    case (xs, x):
                        return f'({cls.present(xs)}) × 10 + {x}'

            @classmethod
            def present_v2(cls, decomposition: tuple, *, x: int = 10) -> str:
                match decomposition:
                    case ():
                        return ''
                    case ((), a):
                        return str(a)
                    case (a, b):
                        return f'{cls.present_v2(a, x=x*10)} × {x} + {b}'

        class HeadTail:
            '''
                (1, (2, (3, (4, ()))))
            '''

            T = int | tuple

            @classmethod
            def from_list(cls, l: list) -> tuple:
                match l:
                    case []:
                        return ()
                    case [x, *xs]:
                        return (x, cls.from_list(xs))

            @classmethod
            def to_list(cls, t: tuple) -> list:
                match t:
                    case ():
                        return []
                    case (x, xs):
                        return [x, *cls.to_list(xs)]

            @classmethod
            def isvalid(cls, t: tuple) -> bool:
                match t:
                    case ():
                        return True
                    case (x, xs):
                        return cls.isvalid(xs)
                    case _:
                        return False

            @classmethod
            def decompose(cls, y: int) -> T:
                # y = a × 10 + b
                assert y >= 0
                if y < 10: return cls.just(y)
                a, b = divmod(y, 10)
                return cls.append(cls.decompose(a), b)

            @staticmethod
            def just(x) -> tuple:
                return (x, ())

            @staticmethod
            def empty() -> tuple:
                return ()

            @classmethod
            def prepend(cls, t: tuple, a) -> tuple:
                match t:
                    case ():
                        return cls.just(a)
                    case _:
                        return (a, t)

            @classmethod
            def append(cls, t: tuple, a) -> tuple:
                match t:
                    case ():
                        return cls.just(a)
                    case (x, xs):
                        return (x, cls.append(xs, a))

            @classmethod
            def present(cls, decomposition: tuple) -> str:
                match decomposition:
                    case ():
                        return str()
                    case (a, ()):
                        return str(a)
                    case (a, (b, ())):
                        return f'{a} × 10 + {b}'
                    case (int(a), b):
                        xs, x = cls.init(decomposition), cls.last(decomposition)
                        return f'({cls.present(xs)}) × 10 + {x}'

            # @classmethod
            # def initlast(cls, xs: T) -> T:
            #     match xs:
            #         case ():
            #             return (), ()
            #         case int(a):
            #             return (), a
            #         case (int(a), int(b)):
            #             return a, b
            #         case (int(a), b):
            #             i, l = cls.initlast(b)
            #             return (a, i), l

            @classmethod
            def head(cls, t: tuple):
                match t:
                    case ():
                        raise Exception(())
                    case (x, _):
                        return x

            @classmethod
            def tail(cls, t: tuple):
                match t:
                    case ():
                        raise Exception(())
                    case (_, xs):
                        return xs

            @classmethod
            def init(cls, t: tuple):
                match t:
                    case ():
                        raise Exception(())
                    case (_, ()):
                        return ()
                    case (x, xs):
                        return (x, cls.init(xs))

            @classmethod
            def last(cls, t: tuple) -> tuple:
                match t:
                    case ():
                        raise Exception(())
                    case (x, ()):
                        return x
                    case (_, xs):
                        return cls.last(xs)

            @classmethod
            def present_v2(cls, decomposition: tuple) -> str:
                match decomposition:
                    case ():
                        return str()
                    case (x, ()):
                        return str(x)
                    case (x, xs):
                        n = cls.size(xs)
                        return f'{x} × {10**n} + {cls.present_v2(xs)}'

            @classmethod
            def size(cls, t: tuple) -> int:
                match t:
                    case ():
                        return 0
                    case (_, xs):
                        return 1 + cls.size(xs)




def main():

    l = [1, 2, 3, 4]
    assert head(l) == 1
    assert tail(l) == [2, 3, 4]
    assert init(l) == [1, 2, 3]
    assert last(l) == 4

    def check(cls, *, x, fx):

        assert cls.isvalid(fx)

        assert cls.from_list(x) == fx
        assert cls.to_list(fx) == x

        assert cls.to_list(cls.just(1)) == [1]

        assert cls.to_list(cls.init(fx)) == init(x)
        assert             cls.last(fx)  == last(x)
        assert             cls.head(fx)  == head(x)
        assert cls.to_list(cls.tail(fx)) == tail(x)

    til = (((((), 1), 2), 3), 4)
    check(Recursion.LTR.InitLast, x=l, fx=til)

    tht = (1, (2, (3, (4, ()))))
    check(Recursion.LTR.HeadTail, x=l, fx=tht)

    for _ in range(10):
        i = random.randint(0, 100_000)
        xs = decompose_to_list(i)
        print(f'{i} decomposes to {xs}\n'
              f' = {present_list(xs)}\n'
              f' = {present_list_v2(xs)}'
              f' = {decompose_to_dict(i)}')
        # print(Recursion.decompose_to_head_init(i))


def time_routine(routine, n=1_000_000):
    t = []
    for _ in range(n):
        t0 = time.time()
        routine()
        t1 = time.time()
        t.append(t1 - t0)
    print(f'{sum(t) / n}')


if __name__ == '__main__':
    main()
