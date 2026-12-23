#!/usr/bin/env python3
"""Programs with known results, assembled directly as ZX01 images.

Each program states what every conforming runner prints and how it ends. No
compiler or runner takes part in building them."""
import struct

from ssa_fixtures import envelope, function_record, op, text, words

NONE = 0xffffffff
VOID, BOOL, I32, I64, F32, F64, DYN, TEXT, FN, CELL = 0, 1, 4, 5, 6, 7, 8, 9, 11, 12
LOAD = dict(u8=(0, I32), s8=(1, I32), u16=(2, I32), s16=(3, I32), i32=(4, I32),
            i64=(5, I64), f32=(6, F32), f64=(7, F64), pointer=(8, I32), dyn=(9, DYN))
STORE = dict(i8=0, i16=1, i32=2, i64=3, f32=4, f64=5, pointer=6, dyn=7)
MEMORY = {name: (index, result) for index, (name, result) in enumerate((
    ('alloc', I32), ('free', VOID), ('resize', I32), ('copy', VOID), ('fill', VOID),
    ('compare', I32), ('zeroed', I32), ('text', DYN), ('enter', I32), ('leave', VOID),
    ('length', I32), ('data', VOID), ('utf8', I32), ('text_bytes', DYN), ('array', DYN),
    ('bytes', DYN), ('units', DYN), ('unit_data', I32), ('tree_data', I32),
    ('tree', DYN)))}
BUILTIN = dict(PRINT=0, STRING=2, SAME_VALUE=206, VALUE_TYPE=218, LENGTH_OF=227, UNIT_AT=228,
               UNITS=229, JOIN=230, UNIT_STRING=231, ITEMS_APPEND=232, ITEMS_SPLICE=233,
               ITEMS_RANGE=234, ITEMS_FIND=235, UNITS_FIND=236, OWN_KEYS=237, PROTECT=64,
               FIBER_NEW=263, FIBER_RESUME=264, FIBER_YIELD=265, FIBER_STATE=266,
               FIBER_CURRENT=267, HANDLE_CALL=268, RESULT_TYPE=269, DELAY=196,
               INVOKE_VALUES=213, GC_COLLECT=245,
               GC_AUTOMATIC=247, BYTES_OF=211, IS_BYTES=220, IS_CLOSURE=215, AWAITABLE_INFO=62,
               FROM_CHAR_CODE=22, FLOOR=5, CEIL=6, MINIMUM=10, MAXIMUM=11, POW=38, ROUND=43,
               SIGN=44, HYPOT=46, CLZ32=69, IMUL=77, IS_FINITE=79, IS_NAN=81,
               AWAITABLE_NEW=270, AWAITABLE_SETTLE=271, AWAITABLE_REACT=272,
               AWAITABLE_PARENT=273, JOB_ENQUEUE=274, TASK_FINISH=275,
               STATE_SET=276, STATE_GET=277, TEXT_HASH=278, TABLE_CHANGES=279,
               MAP=105, CONSTRUCT=257, METHOD_DEFINE=287,
               CALL_THIS=256, ERROR_TEXT=291)


def settled(function, value):
    """An awaitable that has VALUE already."""
    awaitable = function.builtin('AWAITABLE_NEW')
    function.builtin('AWAITABLE_SETTLE', awaitable, value, function.number(0))
    return awaitable


class Function:
    """One function body. Every method returns the SSA value it defines."""

    def __init__(self, program, parameters=(), result=VOID, convention=0, captures=0,
                 module=0):
        self.program, self.parameters, self.result = program, list(parameters), result
        self.convention, self.captures, self.module = convention, captures, module
        self.blocks, self.count = [], 0
        self.block(*parameters)

    def block(self, *parameters):
        first = self.count
        self.blocks.append((list(parameters), []))
        self.count += len(parameters)
        self.values = list(range(first, self.count))
        return len(self.blocks) - 1

    def emit(self, code, result=VOID, *operands):
        self.blocks[-1][1].append(op(code, result, *(v & NONE for v in operands)))
        if result == VOID:
            return None
        self.count += 1
        return self.count - 1

    # Constants
    def i32(self, value): return self.emit(1, I32, value)
    def i64(self, value): return self.emit(1, I64, value, value >> 32)
    def bool(self, value): return self.emit(1, BOOL, int(value))
    def f32(self, value): return self.emit(1, F32, struct.unpack('<I', struct.pack('<f', value))[0])
    def f64(self, value): return self.emit(1, F64, *struct.unpack('<II', struct.pack('<d', value)))
    def undefined(self): return self.emit(4, DYN)
    def null(self): return self.emit(5, DYN)
    def string(self, value): return self.box(self.emit(2, TEXT, self.program.text(value)))
    def number(self, value): return self.box(self.f64(value))

    # Values
    def box(self, x): return self.emit(6, DYN, x)
    def unbox(self, type, x): return self.emit(7, type, x)
    def convert(self, type, mode, x): return self.emit(9, type, mode, x)
    def bits(self, type, x): return self.emit(10, type, x)
    def math(self, type, name, x, y):
        return self.emit(12 + 'add sub mul sdiv udiv srem urem fdiv frem and or xor shl lshr '
                         'ashr'.split().index(name), type, x, y)
    def compare(self, predicate, x, y): return self.emit(27, BOOL, predicate, x, y)

    # Memory
    def load(self, kind, address): return self.emit(47, LOAD[kind][1], LOAD[kind][0], address)
    def store(self, kind, address, value): self.emit(48, VOID, STORE[kind], address, value)
    def memory(self, name, *operands):
        return self.emit(65, MEMORY[name][1], MEMORY[name][0], *operands)

    # Calls
    def intrinsic(self, *operands, result=DYN): return self.emit(41, result, *operands)
    def invoke(self, function, *arguments): return self.intrinsic(17, function, *arguments)
    def builtin(self, name, *arguments):
        return self.invoke(self.intrinsic(24, BUILTIN[name]), *arguments)
    def print(self, *values): return self.builtin('PRINT', *values)
    def say(self, *texts): return self.print(*(self.string(t) for t in texts))
    def show(self, x): return self.print(self.box(x))
    def closure(self, function, *cells):
        return self.box(self.emit(36, FN, self.program.index(function), *cells))
    def call(self, function, *arguments):
        return self.emit(37, function.result, self.program.index(function), *arguments)
    def array(self, *values): return self.intrinsic(20, *values)
    def item(self, array, index): return self.intrinsic(22, array, self.number(index))

    # Ends
    def jump(self, block, *values): self.emit(80, VOID, block, len(values), *values)
    def branch(self, condition, yes, no, a=(), b=()):
        self.emit(81, VOID, condition, yes, len(a), *a, no, len(b), *b)
    def ret(self, *value): self.emit(82, VOID, *value)
    def throw(self, x): self.emit(83, VOID, x)


class Program:
    def __init__(self, modules=1):
        self.texts, self.functions = [], []
        self.modules = [dict(name=self.text(f'm{i}' if i else 'm'), needs=[], slots=[], exports=[])
                        for i in range(modules)]
        self.entry = NONE
        for i in range(modules):
            self.modules[i]['main'] = self.function(module=i)
        self.main = self.modules[0]['main']

    def text(self, value):
        if value not in self.texts:
            self.texts.append(value)
        return self.texts.index(value)

    def function(self, *arguments, **options):
        made = Function(self, *arguments, **options)
        self.functions.append(made)
        return made

    def index(self, function): return self.functions.index(function)

    def image(self):
        signatures, name = [], self.modules[0]['name']
        for f in self.functions:
            signature = (tuple(f.parameters), f.result, f.convention)
            if signature not in signatures:
                signatures.append(signature)
            f.signature = signatures.index(signature)
        body = words(len(self.texts)) + b''.join(text(t) for t in self.texts)
        body += words(0, len(signatures))
        for parameters, result, convention in signatures:
            body += words(len(parameters), *parameters, result, convention)
        body += words(0, len(self.modules))
        for m in self.modules:
            body += words(m['name'], self.index(m['main']), len(m['needs']), *m['needs'],
                          len(m['slots']), *m['slots'], len(m['exports']))
            for name_index, slot in m['exports']:
                body += words(name_index, slot, NONE)
        body += words(len(self.functions))
        for f in self.functions:
            record = bytearray(function_record(f.signature, f.captures, f.blocks))
            struct.pack_into('<II', record, 4, f.module, name)
            body += record
        root = len(self.modules) - 1 if len(self.modules) > 1 else 0
        body += words(0, root, self.entry, NONE, 0)
        return envelope(1, body)


PROGRAMS = []


def program(ends='normally', modules=1):
    """Register a program: its expected output is the builder's docstring."""
    def register(build):
        p = Program(modules)
        build(p)
        lines = [line.strip() for line in (build.__doc__ or '').strip().splitlines()]
        PROGRAMS.append((build.__name__.replace('_', '-'), p.image(),
                         ''.join(line + '\n' for line in lines), ends))
        return build
    return register


# A boxed i32 is its unsigned value. Wider values print as two such words, high
# word first, so no number format takes part.
def show64(f, x):
    f.print(f.box(f.convert(I32, 0, f.math(I64, 'lshr', x, f.i64(32)))),
            f.box(f.convert(I32, 0, x)))


@program()
def text_output(p):
    """
    plain two words
    é 漢 😀
    """
    f = p.main
    f.print(f.string('plain'), f.string('two words'))
    f.say('é', '漢', '😀')
    f.ret()


@program()
def boxed_scalars(p):
    """
    4294967295
    2147483647
    2147483648
    true
    false
    undefined
    null
    0.5
    0
    """
    f = p.main
    for value in (-1, 0x7fffffff, 0x80000000):
        f.show(f.i32(value))
    f.show(f.bool(True))
    f.show(f.bool(False))
    f.print(f.undefined())
    f.print(f.null())
    f.show(f.f32(0.5))
    f.show(f.f64(-0.0))
    f.ret()


@program()
def integer_arithmetic(p):
    """
    2147483648
    4294967294
    1
    4294967293
    4294967295
    1431655764
    0
    2147483648
    0
    2
    1
    4294967295
    4294967295 4294967295
    0 1
    2147483648 0
    0 0
    0 0
    """
    f = p.main
    show, i32, m = f.show, f.i32, lambda *a: f.math(I32, *a)
    show(m('add', i32(0x7fffffff), i32(1)))
    show(m('mul', i32(0x7fffffff), i32(2)))
    show(m('mul', i32(-1), i32(-1)))
    show(m('sdiv', i32(-7), i32(2)))
    show(m('srem', i32(-7), i32(2)))
    show(m('udiv', i32(-4), i32(3)))
    show(m('urem', i32(-7), i32(3)))
    show(m('sdiv', i32(0x80000000), i32(-1)))
    show(m('srem', i32(0x80000000), i32(-1)))
    show(m('shl', i32(1), i32(33)))
    show(m('lshr', i32(-1), i32(31)))
    show(m('ashr', i32(-1), i32(31)))
    i64, w = f.i64, lambda *a: show64(f, f.math(I64, *a))
    w('sub', i64(0), i64(1))
    w('shl', i64(1), i64(64))
    w('sdiv', i64(1 << 63), i64(-1))
    w('srem', i64(1 << 63), i64(-1))
    w('udiv', i64(-4), i64(-2))
    f.ret()


@program()
def comparisons(p):
    """
    true false
    false true
    false true false false
    true
    """
    f = p.main
    c = lambda n, x, y: f.box(f.compare(n, x, y))
    f.print(c(2, f.i32(-1), f.i32(1)), c(6, f.i32(-1), f.i32(1)))
    f.print(c(2, f.i64(1), f.i64(-1)), c(6, f.i64(1), f.i64(-1)))
    nan = f.math(F64, 'fdiv', f.f64(0.0), f.f64(0.0))
    f.print(c(0, nan, nan), c(1, nan, nan), c(10, nan, f.f64(1.0)), c(13, nan, f.f64(1.0)))
    f.print(c(0, f.f64(0.0), f.f64(-0.0)))
    f.ret()


@program()
def float_arithmetic(p):
    """
    1036831949
    1069128089 2576980378
    2146435072 0
    4293918720 0
    2147483648 0
    3220176896 0
    1
    """
    f = p.main
    f.show(f.bits(I32, f.convert(F32, 8, f.f64(0.1))))
    show64(f, f.bits(I64, f.f64(0.1)))
    show64(f, f.bits(I64, f.math(F64, 'fdiv', f.f64(1.0), f.f64(0.0))))
    show64(f, f.bits(I64, f.math(F64, 'fdiv', f.f64(1.0), f.f64(-0.0))))
    show64(f, f.bits(I64, f.math(F64, 'frem', f.f64(-4.0), f.f64(2.0))))
    show64(f, f.bits(I64, f.math(F64, 'frem', f.f64(-7.0), f.f64(3.0))))
    tiny = f.bits(F32, f.i32(1))
    f.show(f.bits(I32, f.math(F32, 'mul', tiny, f.f32(1.0))))
    f.ret()


@program()
def conversions(p):
    """
    4294967295
    0 4294967295
    4294967295 4294967295
    3212836864
    1333788672
    4294967293
    4294967293
    3000000000
    """
    f = p.main
    f.show(f.convert(I32, 0, f.i64(0x1ffffffff)))
    show64(f, f.convert(I64, 2, f.i32(-1)))
    show64(f, f.convert(I64, 1, f.i32(-1)))
    f.show(f.bits(I32, f.convert(F32, 3, f.i32(-1))))
    f.show(f.bits(I32, f.convert(F32, 4, f.i32(-1))))
    f.show(f.convert(I32, 5, f.f64(-3.99)))
    f.show(f.convert(I32, 5, f.f32(-3.5)))
    f.show(f.convert(I32, 6, f.f64(3e9)))
    f.ret()


@program()
def number_to_word(p):
    """
    1
    2147483647
    3000000000
    0
    4294967293
    4294967293
    2
    1661992960
    0
    0
    0
    """
    f = p.main
    for value in (4294967297.5, -2147483649.0, 3e9, -0.5, -3.99):
        f.show(f.convert(I32, 10, f.f64(value)))
    f.show(f.convert(I32, 10, f.f32(-3.5)))
    for value in (2.0**53 + 2, 1e20, 2.0**84):
        f.show(f.convert(I32, 10, f.f64(value)))
    infinity = f.math(F64, 'fdiv', f.f64(1.0), f.f64(0.0))
    f.show(f.convert(I32, 10, infinity))
    f.show(f.convert(I32, 10, f.math(F64, 'sub', infinity, infinity)))
    f.ret()


@program()
def edges_assign_together(p):
    """
    2 1
    1 2
    2 1
    """
    f = p.main
    f.jump(1, f.i32(1), f.i32(2), f.i32(3))
    f.block(I32, I32, I32)
    a, b, n = f.values
    f.print(f.box(b), f.box(a))
    left = f.math(I32, 'sub', n, f.i32(1))
    f.branch(f.compare(1, left, f.i32(0)), 1, 2, (b, a, left), ())
    f.block()
    f.ret()


@program(modules=2)
def modules_start_in_order(p):
    """
    undefined 0
    first
    second
    7
    """
    a, b = p.modules
    a['slots'], b['slots'], b['needs'] = [DYN, I32], [DYN], [0]
    a['exports'] = [(p.text('value'), 0)]
    f = a['main']
    f.print(f.emit(30, DYN, 0, 0), f.box(f.emit(30, I32, 0, 1)))
    f.say('first')
    f.emit(31, VOID, 0, 0, f.number(7))
    f.ret()
    f = b['main']
    f.say('second')
    f.print(f.emit(30, DYN, 0, 0))
    f.ret()


@program()
def cells_are_shared(p):
    """
    2
    2
    9
    """
    bump = p.function([], DYN, captures=1)
    cell = bump.emit(35, CELL, 0)
    bump.emit(34, VOID, cell, bump.number(2))
    bump.ret(bump.emit(33, DYN, cell))
    f = p.main
    c = f.emit(32, CELL, f.number(1))
    fn = f.closure(bump, c)
    f.print(f.invoke(fn))
    f.print(f.emit(33, DYN, c))
    f.emit(56, VOID, c, f.number(9))
    f.invoke(fn)
    f.print(f.emit(33, DYN, c))
    f.ret()


@program()
def argument_packs(p):
    """
    first undefined
    0 3
    undefined undefined
    0 0
    """
    v = p.function([DYN], DYN, convention=1)
    v.print(v.emit(54, DYN, 0, 0), v.emit(54, DYN, 0, 5))
    v.print(v.number(0), v.builtin('LENGTH_OF', v.emit(55, DYN, 0, 0)))
    v.ret(v.undefined())
    f = p.main
    fn = f.closure(v)
    f.invoke(fn, f.string('first'), f.number(1), f.number(2))
    f.invoke(fn)
    f.ret()


@program()
def missing_arguments(p):
    """
    1 2
    1 undefined
    undefined undefined
    3 undefined
    """
    pair = p.function([DYN, DYN], DYN)
    pair.print(0, 1)
    pair.ret(pair.undefined())
    f = p.main
    fn, n = f.closure(pair), f.number
    f.invoke(fn, n(1), n(2), n(9))
    f.invoke(fn, n(1))
    f.invoke(fn)
    f.builtin('CALL_THIS', fn, f.undefined(), f.array(n(3)))
    f.ret()


@program()
def errors_are_values(p):
    """
    body
    handler 7
    finish
    5 done
    """
    body, handler, finish = (p.function([], DYN), p.function([DYN], DYN), p.function([], DYN))
    body.say('body')
    body.throw(body.number(7))
    handler.print(handler.string('handler'), 0)
    handler.ret(handler.string('done'))
    finish.say('finish')
    finish.ret(finish.undefined())
    f = p.main
    result = f.intrinsic(66, f.closure(body), f.closure(handler), f.closure(finish))
    f.print(f.item(result, 0), f.item(result, 1))
    f.ret()


@program()
def finally_always_runs(p):
    """
    finish
    0 ok
    finish
    true undefined
    finish
    false body
    finish
    false handler
    last
    false finish
    last
    false finish
    """
    ok, throws = p.function([], DYN), p.function([], DYN)
    handles, fails = p.function([DYN], DYN), p.function([DYN], DYN)
    finish, last = p.function([], DYN), p.function([], DYN)
    ok.ret(ok.string('ok'))
    throws.throw(throws.string('body'))
    handles.ret(handles.undefined())
    fails.throw(fails.string('handler'))
    finish.say('finish')
    finish.ret(finish.string('unused'))
    last.say('last')
    last.throw(last.string('finish'))
    f = p.main
    r = f.intrinsic(66, f.closure(ok), f.undefined(), f.closure(finish))
    f.print(f.item(r, 0), f.item(r, 1))
    for body, handler, final in ((throws, handles, finish), (throws, None, finish),
                                 (throws, fails, finish), (ok, None, last),
                                 (throws, handles, last)):
        w = p.function([], DYN)
        w.intrinsic(66, w.closure(body), w.closure(handler) if handler else w.undefined(),
                    w.closure(final))
        w.ret(w.undefined())
        r = f.builtin('PROTECT', f.closure(w))
        f.print(f.item(r, 0), f.item(r, 1))
    f.ret()


@program()
def transfers_cross_a_try(p):
    """
    2 7
    2 8
    """
    returns, throws, handler = p.function([], DYN), p.function([], DYN), p.function([DYN], DYN)
    returns.ret(returns.array(*(returns.number(n) for n in (2, 7, 0x7a595452))))
    throws.throw(throws.undefined())
    handler.ret(handler.array(*(handler.number(n) for n in (2, 8, 0x7a595452))))
    f = p.main
    for body in (returns, throws):
        r = f.intrinsic(66, f.closure(body), f.closure(handler), f.undefined())
        f.print(f.item(r, 0), f.item(r, 1))
    f.ret()


@program()
def values_survive_collection(p):
    """
    kept by a try
    kept by a handler
    kept in memory
    kept by a cell
    """
    def fresh(f, *words):
        return f.builtin('JOIN', f.string(words[0]), f.string(words[1]))

    body, throws, handler = p.function([], DYN), p.function([], DYN), p.function([DYN], DYN)
    collect = p.function([], DYN)
    body.ret(fresh(body, 'kept by ', 'a try'))
    throws.throw(fresh(throws, 'kept by ', 'a handler'))
    handler.builtin('GC_COLLECT')
    handler.ret(0)
    for _ in range(3):
        collect.builtin('GC_COLLECT')
        fresh(collect, 'over', 'write')
    collect.ret(collect.undefined())
    f = p.main
    for work in (body, throws):
        r = f.intrinsic(66, f.closure(work), f.closure(handler), f.closure(collect))
        f.print(f.item(r, 1))
    at = f.memory('alloc', f.i32(8))
    f.store('dyn', at, fresh(f, 'kept in ', 'memory'))
    cell = f.emit(32, CELL, fresh(f, 'kept by ', 'a cell'))
    f.invoke(f.closure(collect))
    f.print(f.load('dyn', at))
    f.print(f.emit(33, DYN, cell))
    f.ret()


@program()
def handler_runs_before_unwinding(p):
    """
    handler e
    false h
    true ok
    false second
    """
    good, bad, handler, again = (p.function([], DYN), p.function([], DYN),
                                 p.function([DYN], DYN), p.function([DYN], DYN))
    good.ret(good.string('ok'))
    bad.throw(bad.string('e'))
    handler.print(handler.string('handler'), 0)
    handler.ret(handler.string('h'))
    again.throw(again.string('second'))
    f = p.main
    for body, h in ((bad, handler), (good, handler), (bad, again)):
        r = f.builtin('HANDLE_CALL', f.closure(body), f.closure(h))
        f.print(f.item(r, 0), f.item(r, 1))
    f.ret()


@program(ends='with an error')
def uncaught_error(p):
    """
    before
    """
    f = p.main
    f.say('before')
    f.throw(f.string('gone'))


@program(ends='with an error')
def programs_describe_uncaught_errors(p):
    """
    first gone
    second gone
    """
    first, second, third = (p.function([DYN], DYN) for _ in range(3))
    for f, name in ((first, 'first'), (second, 'second'), (third, 'third')):
        f.print(f.string(name), f.values[0])
    first.throw(first.string('no answer'))
    second.ret(second.string('described'))
    third.ret(third.undefined())
    f = p.main
    for g in (first, second, first, third):
        f.builtin('ERROR_TEXT', f.closure(g))
    f.throw(f.string('gone'))


def catches(p, build, result=DYN):
    """Run BUILD's body under TRY and print whether its handler ran."""
    body, handler = p.function([], DYN), p.function([DYN], DYN)
    build(body)
    body.ret(body.undefined())
    handler.say('caught')
    handler.ret(handler.undefined())
    f = p.main
    f.intrinsic(66, f.closure(body), f.closure(handler), f.undefined())
    f.say('after')


@program()
def engine_errors_are_caught(p):
    """
    caught
    after
    caught
    after
    caught
    after
    caught
    after
    caught
    after
    """
    catches(p, lambda f: f.show(f.math(I32, 'sdiv', f.i32(1), f.i32(0))))
    catches(p, lambda f: f.show(f.math(I32, 'urem', f.i32(1), f.i32(0))))
    catches(p, lambda f: show64(f, f.math(I64, 'udiv', f.i64(1), f.i64(0))))
    catches(p, lambda f: f.show(f.convert(I32, 5, f.f64(2147483648.0))))
    catches(p, lambda f: f.show(f.convert(I32, 6, f.f64(float('nan')))))
    p.main.ret()


@program()
def endless_recursion_is_caught(p):
    """
    caught
    after
    """
    again = p.function([], DYN)
    again.ret(again.invoke(again.closure(again)))
    catches(p, lambda f: f.invoke(f.closure(again)))
    p.main.ret()


@program()
def memory_round_trip(p):
    """
    true
    0
    4294967294 254 4294967294
    65534 4294967294
    1
    4294967295
    305419896 0
    hello
    """
    f = p.main
    a = f.memory('zeroed', f.i32(8), f.i32(8))
    at = lambda n: f.math(I32, 'add', a, f.i32(n))
    f.show(f.compare(9, a, f.i32(16)))
    f.show(f.load('i32', at(56)))
    f.store('i32', at(1), f.i32(-2))
    f.print(f.box(f.load('i32', at(1))), f.box(f.load('u8', at(1))), f.box(f.load('s8', at(1))))
    f.print(f.box(f.load('u16', at(1))), f.box(f.load('s16', at(1))))
    f.memory('copy', at(16), at(1), f.i32(4))
    f.show(f.math(I32, 'add', f.memory('compare', at(16), at(1), f.i32(4)), f.i32(1)))
    f.memory('fill', at(16), f.i32(0x1ff), f.i32(4))
    f.show(f.load('i32', at(16)))
    f.store('pointer', at(24), f.i32(0x12345678))
    f.print(f.box(f.load('pointer', at(24))), f.box(f.load('i32', at(28))))
    f.print(f.memory('text', f.memory('utf8', f.string('hello'))))
    f.ret()


@program()
def memory_holds_values(p):
    """
    kept
    0
    kept
    0
    """
    f = p.main
    a = f.memory('zeroed', f.i32(1), f.i32(64))
    b = f.math(I32, 'add', a, f.i32(16))
    f.store('dyn', a, f.string('kept'))
    f.print(f.load('dyn', a))
    f.print(f.load('dyn', b))
    f.memory('copy', b, a, f.i32(4))
    f.print(f.load('dyn', b))
    f.store('i8', b, f.i32(1))
    f.print(f.load('dyn', b))
    f.ret()


@program()
def memory_edges(p):
    """
    0
    0
    0
    0
    """
    # A count of zero touches nothing, wherever the address points. A block
    # no 32-bit memory can hold fails with the null address.
    f = p.main
    far, none = f.i32(-16), f.i32(0)
    f.memory('fill', far, none, none)
    f.memory('copy', far, far, none)
    f.show(f.memory('compare', far, far, none))
    f.show(f.memory('alloc', f.i32(-1)))
    f.show(f.memory('zeroed', f.i32(65536), f.i32(65536)))
    f.print(f.builtin('LENGTH_OF', f.memory('text_bytes', far, none)))
    f.memory('free', none)
    f.ret()


def traps(name, touch):
    def build(p):
        """before"""
        p.main.say('before')
        catches(p, touch)
        p.main.ret()
    build.__name__ = 'trap_' + name
    program(ends='with a trap')(build)


far = lambda f: f.i32(0xfffffff0)
traps('load', lambda f: f.show(f.load('i32', far(f))))
traps('load_across_the_end', lambda f: show64(f, f.load('i64', f.i32(0xfffffffc))))
traps('load_value', lambda f: f.print(f.load('dyn', far(f))))
traps('store', lambda f: f.store('i32', far(f), f.i32(1)))
traps('store_value', lambda f: f.store('dyn', far(f), f.string('x')))
traps('copy', lambda f: f.memory('copy', f.memory('alloc', f.i32(8)), far(f), f.i32(1)))
traps('fill', lambda f: f.memory('fill', far(f), f.i32(1), f.i32(1)))
traps('compare', lambda f: f.show(f.memory('compare', far(f), far(f), f.i32(1))))
traps('text', lambda f: f.print(f.memory('text', far(f))))
traps('length', lambda f: f.show(f.memory('length', far(f))))
traps('text_bytes', lambda f: f.print(f.memory('text_bytes', far(f), f.i32(1))))
traps('array', lambda f: f.print(f.memory('array', far(f), f.i32(1))))
traps('bytes', lambda f: f.print(f.memory('bytes', far(f), f.i32(1))))
traps('units', lambda f: f.print(f.memory('units', far(f), f.i32(1))))
traps('data', lambda f: f.memory('data', far(f), f.string('x')))
traps('unit_data', lambda f: f.show(f.memory('unit_data', far(f), f.string('x'), f.i32(1))))
traps('tree_data', lambda f: f.show(f.memory('tree_data', far(f), f.string('x'), f.i32(1))))
traps('tree', lambda f: f.print(f.memory('tree', far(f), f.i32(1))))


@program()
def typed_functions(p):
    """
    4950
    2147483647
    1072693248 0
    """
    # Only typed values, so a compiler can keep every one in a register.
    total = p.function([I32, I32], I32)
    at, count = total.values
    zero = total.i32(0)
    total.jump(1, zero)
    total.block(I32)
    i = total.values[0]
    total.store('i32', total.math(I32, 'add', at, total.math(I32, 'mul', i, total.i32(4))), i)
    more = total.math(I32, 'add', i, total.i32(1))
    total.branch(total.compare(6, more, count), 1, 2, (more,), (zero, zero))
    total.block(I32, I32)
    i, acc = total.values
    word = total.load('i32', total.math(I32, 'add', at, total.math(I32, 'mul', i, total.i32(4))))
    acc = total.math(I32, 'add', acc, word)
    more = total.math(I32, 'add', i, total.i32(1))
    total.branch(total.compare(6, more, count), 2, 3, (more, acc))
    total.block()
    total.ret(acc)
    low = p.function([I64], I32)
    low.ret(low.convert(I32, 0, low.math(I64, 'lshr', 0, low.i64(33))))
    third = p.function([F64], F64)
    third.ret(third.math(F64, 'fdiv', third.math(F64, 'mul', 0, third.f64(3.0)), third.f64(3.0)))
    f = p.main
    f.show(f.call(total, f.memory('alloc', f.i32(400)), f.i32(100)))
    f.show(f.call(low, f.i64(-1)))
    show64(f, f.bits(I64, f.call(third, f.f64(1.0))))
    f.ret()


def typed_traps(name, address, touch):
    @program(ends='with a trap')
    def build(p):
        """before"""
        reach = p.function([I32], I32)
        reach.ret(touch(reach))
        p.main.say('before')
        catches(p, lambda f: f.show(f.call(reach, f.i32(address))))
        p.main.ret()
    PROGRAMS[-1] = ('trap-typed-' + name, *PROGRAMS[-1][1:])


def stores(f):
    f.store('i32', 0, f.i32(1))
    return f.i32(0)


typed_traps('load', 0xfffffff0, lambda f: f.load('i32', 0))
typed_traps('load-at-the-end', 0xfffffffd, lambda f: f.load('i32', 0))
typed_traps('load-before-any-block', 64, lambda f: f.load('i32', 0))
typed_traps('store', 0xfffffff0, stores)
typed_traps('store-before-any-block', 64, stores)


@program(ends='with a trap')
def trap_skips_every_handler(p):
    """
    before
    """
    body, handler, finish = (p.function([], DYN), p.function([DYN], DYN), p.function([], DYN))
    inner = p.function([DYN], DYN)
    inner.show(inner.load('i32', inner.i32(0xfffffff0)))
    inner.ret(inner.undefined())
    body.builtin('FIBER_RESUME', body.builtin('FIBER_NEW', body.closure(inner)), body.undefined())
    body.ret(body.undefined())
    for f, name in ((handler, 'handler'), (finish, 'finish')):
        f.say(name)
        f.ret(f.undefined())
    protected = p.function([], DYN)
    protected.ret(protected.intrinsic(66, protected.closure(body), protected.closure(handler),
                                      protected.closure(finish)))
    f = p.main
    f.say('before')
    f.builtin('HANDLE_CALL', f.closure(protected), f.closure(handler))
    f.builtin('PROTECT', f.closure(protected))
    f.say('after')
    f.ret()


@program()
def fibers_take_turns(p):
    """
    0
    in 1
    0 yielded
    0
    in 2
    1 returned
    3
    2 thrown
    """
    body, bad = p.function([DYN], DYN), p.function([DYN], DYN)
    body.print(body.string('in'), 0)
    body.print(body.string('in'), body.builtin('FIBER_YIELD', body.string('yielded')))
    body.ret(body.string('returned'))
    bad.throw(bad.string('thrown'))
    f = p.main
    fiber = f.builtin('FIBER_NEW', f.closure(body))
    for value in (1, 2):
        f.print(f.builtin('FIBER_STATE', fiber))
        r = f.builtin('FIBER_RESUME', fiber, f.number(value))
        f.print(f.item(r, 0), f.item(r, 1))
    f.print(f.builtin('FIBER_STATE', fiber))
    r = f.builtin('FIBER_RESUME', f.builtin('FIBER_NEW', f.closure(bad)), f.undefined())
    f.print(f.item(r, 0), f.item(r, 1))
    f.ret()


@program()
def tasks_run_in_order(p):
    """
    a starts
    b starts
    main ends
    a 1
    b 1
    a 2
    b 2
    """
    tasks = []
    for name in 'ab':
        t = p.function([], DYN, convention=3)
        t.say(name + ' starts')
        t.print(t.string(name), t.intrinsic(67, t.number(1)))
        t.print(t.string(name), t.intrinsic(67, settled(t, t.number(2))))
        t.ret(t.undefined())
        tasks.append(t)
    f = p.main
    for t in tasks:
        f.invoke(f.closure(t))
    f.say('main ends')
    f.ret()


@program()
def settled_values_are_awaited_anywhere(p):
    """
    1 2
    """
    f = p.main
    f.print(f.intrinsic(67, f.number(1)),
            f.intrinsic(67, settled(f, f.number(2))))
    f.ret()


@program()
def delays_run_by_deadline(p):
    """
    main ends
    short
    long
    """
    tasks = []
    for name, wait in (('long', 800), ('short', 1)):
        t = p.function([], DYN, convention=3)
        t.intrinsic(67, t.builtin('DELAY', t.number(wait)))
        t.say(name)
        t.ret(t.undefined())
        tasks.append(t)
    f = p.main
    for t in tasks:
        f.invoke(f.closure(t))
    f.say('main ends')
    f.ret()


@program()
def awaitables_settle_once(p):
    """
    waits
    1 0
    main ends
    2
    9
    """
    f, waits = p.main, p.function([DYN, DYN], DYN, convention=3)
    waits.say('waits')
    waits.print(waits.builtin('LENGTH_OF', waits.intrinsic(67, waits.values[0])))
    waits.print(waits.builtin('VALUE_TYPE', waits.intrinsic(67, waits.values[1])))
    waits.ret(waits.undefined())
    n, call = f.number, f.builtin
    first, second = call('AWAITABLE_NEW'), call('AWAITABLE_NEW')
    f.invoke(f.closure(waits), first, second)
    f.print(call('AWAITABLE_SETTLE', first, f.array(n(1), n(2)), n(0)),
            call('AWAITABLE_SETTLE', first, n(3), n(1)))
    # An open awaitable is a value like any other: nothing waits for it.
    call('AWAITABLE_SETTLE', second, call('AWAITABLE_NEW'), n(0))
    f.say('main ends')
    f.ret()


@program()
def reactions_and_jobs_share_the_queue(p):
    """
    main ends
    done early early
    job 1 2
    failed bad bad
    caught again again
    done open late
    """
    f = p.main
    n, call = f.number, f.builtin
    names = {}
    for name in ('done', 'failed', 'caught'):
        g = names[name] = p.function([DYN, DYN], DYN)
        g.print(g.string(name), *g.values)
        g.ret(g.undefined())
    job = p.function([DYN, DYN], DYN)
    job.print(job.string('job'), *job.values)
    job.ret(job.undefined())
    late = p.function([DYN], DYN)
    late.builtin('AWAITABLE_SETTLE', late.values[0], late.string('late'), late.number(0))
    late.ret(late.undefined())
    react = lambda a, state, no='failed': call(
        'AWAITABLE_REACT', a, f.closure(names['done']), f.closure(names[no]), f.string(state))
    early, open_one, bad = (call('AWAITABLE_NEW') for _ in range(3))
    react(open_one, 'open')
    call('AWAITABLE_SETTLE', early, f.string('early'), n(0))
    react(early, 'early')
    call('JOB_ENQUEUE', f.closure(job), f.array(n(1), n(2)))
    call('JOB_ENQUEUE', f.closure(late), f.array(open_one))
    react(bad, 'bad')
    call('AWAITABLE_SETTLE', bad, f.string('bad'), n(1))
    call('AWAITABLE_SETTLE', bad, f.string('ignored'), n(0))
    again = call('AWAITABLE_NEW')
    react(again, 'again', 'caught')
    call('AWAITABLE_SETTLE', again, f.string('again'), f.box(f.bool(True)))
    f.say('main ends')
    f.ret()


@program()
def bodies_can_name_who_settles_them(p):
    """
    finish result
    main ends
    changed
    refused
    thrown
    """
    f = p.main
    finish, refuse = (p.function([DYN, DYN], DYN) for _ in range(2))
    finish.print(finish.string('finish'), finish.values[1])
    finish.builtin('AWAITABLE_SETTLE', finish.values[0], finish.string('changed'), finish.number(0))
    finish.ret(finish.undefined())
    refuse.throw(refuse.string('refused'))
    body, refused, thrown = (p.function([], DYN, convention=3) for _ in range(3))
    for b, name in ((body, finish), (refused, refuse), (thrown, finish)):
        b.builtin('TASK_FINISH', b.closure(name))
    body.ret(body.string('result'))
    refused.ret(refused.undefined())
    thrown.throw(thrown.string('thrown'))
    show = p.function([DYN, DYN], DYN)
    show.print(show.values[1])
    show.ret(show.undefined())
    for b in (body, refused, thrown):
        f.builtin('AWAITABLE_REACT', f.invoke(f.closure(b)), f.closure(show), f.closure(show),
                  f.undefined())
    f.say('main ends')
    f.ret()


@program(modules=3)
def each_module_sees_its_own_members(p):
    """
    first
    undefined
    undefined
    first
    """
    helper, first, last = p.modules
    label = p.text('label')
    helper['slots'], first['slots'] = [DYN], [DYN, DYN, DYN]
    first['needs'], last['needs'] = [0], [1]
    helper['exports'] = [(p.text('shows'), 0)]
    first['exports'] = [(p.text('awaitable'), 0), (p.text('shows'), 1),
                        (p.text('through'), 2)]
    shows = p.function([DYN], DYN)
    shows.print(shows.intrinsic(22, shows.values[0], shows.string('label')))
    shows.ret(shows.undefined())
    f = helper['main']
    f.emit(31, VOID, 0, 0, f.closure(shows))
    f.ret()
    through = p.function([DYN], DYN, module=1)
    through.ret(through.invoke(through.emit(30, DYN, 0, 0), through.values[0]))
    f = first['main']
    f.builtin('AWAITABLE_PARENT', f.intrinsic(21, label, f.string('first')))
    awaitable = f.builtin('AWAITABLE_NEW')
    f.emit(31, VOID, 1, 0, awaitable)
    f.emit(31, VOID, 1, 1, f.emit(30, DYN, 0, 0))
    f.emit(31, VOID, 1, 2, f.closure(through))
    f.invoke(f.emit(30, DYN, 0, 0), awaitable)
    f.ret()
    f = last['main']
    f.builtin('AWAITABLE_PARENT', f.null())
    awaitable = f.emit(30, DYN, 1, 0)
    f.invoke(f.emit(30, DYN, 1, 1), awaitable)
    f.print(f.intrinsic(22, awaitable, f.string('label')))
    f.invoke(f.emit(30, DYN, 1, 2), awaitable)
    f.ret()


@program()
def strings_and_items(p):
    """
    3 98 NaN
    bc abcd A
    3
    1 2 9
    2 1 -1
    1 2 a b
    440920331 105948959 0
    1 0
    """
    f = p.main
    abc, n = f.string('abc'), f.number
    f.print(f.builtin('LENGTH_OF', abc), f.builtin('UNIT_AT', abc, n(1)),
            f.builtin('UNIT_AT', abc, n(9)))
    f.print(f.builtin('UNITS', abc, n(1), n(9)), f.builtin('JOIN', abc, f.string('d')),
            f.builtin('UNIT_STRING', n(65)))
    items = f.array(n(1), n(2))
    f.print(f.builtin('ITEMS_APPEND', items, n(9)))
    f.print(*(f.item(items, i) for i in range(3)))
    f.print(f.builtin('ITEMS_FIND', items, n(9), n(0)),
            f.builtin('UNITS_FIND', abc, f.string('b'), n(0), n(0)),
            f.builtin('UNITS_FIND', abc, f.string('z'), n(0), n(0)))
    record = f.intrinsic(21, *(v for name in ('b', '2', 'a', '1')
                               for v in (p.text(name), n(0))))
    keys = f.builtin('OWN_KEYS', record)
    order = [f.item(keys, i) for i in range(4)]
    f.print(order[0], order[1], order[3], order[2])
    f.print(*(f.builtin('TEXT_HASH', f.string(text)) for text in ('abc', '\U0001f600', '')))
    f.builtin('METHOD_DEFINE', f.string('set' + chr(256 + 257) + chr(256 + 2)))
    kind = f.intrinsic(24, BUILTIN['MAP'])
    table = f.builtin('CONSTRUCT', kind, f.array(), kind)
    before = f.builtin('TABLE_CHANGES', table)
    same = f.builtin('SAME_VALUE', before, f.builtin('TABLE_CHANGES', table))
    f.intrinsic(25, table, p.text('set'), abc, abc)
    f.print(same, f.builtin('SAME_VALUE', before, f.builtin('TABLE_CHANGES', table)))
    f.ret()


@program()
def numbers_as_text(p):
    """
    0 0 -1.5 0.1 100
    123456789012345680000 1e+21 0.000001 1e-7 5e-324
    1.7976931348623157e+308 NaN Infinity -Infinity
    """
    f = p.main
    for line in ((0.0, -0.0, -1.5, 0.1, 100.0),
                 (123456789012345680000.0, 1e21, 0.000001, 1e-7, 5e-324),
                 (1.7976931348623157e308, float('nan'), float('inf'), float('-inf'))):
        f.print(*(f.number(value) for value in line))
    f.ret()


@program()
def failed_resize_keeps_the_block(p):
    """
    0
    7
    0
    """
    f = p.main
    block = f.memory('alloc', f.i32(8))
    f.store('i32', block, f.i32(7))
    f.show(f.memory('resize', block, f.i32(-1)))
    f.show(f.load('i32', block))
    f.show(f.math(I32, 'and', block, f.i32(7)))
    f.ret()


@program()
def numeric_slots_start_at_zero(p):
    """
    0 0
    0
    0
    7
    """
    p.modules[0]['slots'] = [I64, F32, F64]
    f = p.main
    show64(f, f.emit(30, I64, 0, 0))
    f.show(f.emit(30, F32, 0, 1))
    f.show(f.emit(30, F64, 0, 2))
    f.emit(31, VOID, 0, 2, f.f64(7.0))
    f.show(f.emit(30, F64, 0, 2))
    f.ret()


@program()
def builtin_results(p):
    """
    1 2 3 4 5 6 7
    1 0 0
    -1 2 -1 Infinity -Infinity 0
    3 -0.5 1 1 32 5
    -1 3
    2 b,c
    true false true
    fulfilled 4 undefined
    A 3
    """
    f = p.main
    text, n, call = f.string, f.number, f.builtin
    nothing = p.function([], DYN)
    nothing.ret(nothing.undefined())
    f.print(*(call('VALUE_TYPE', v) for v in (
        n(1), f.box(f.bool(True)), text('x'), f.array(), f.intrinsic(21),
        f.closure(nothing), f.null())))
    f.print(call('SAME_VALUE', n(0), n(-0.0)), call('SAME_VALUE', n(float('nan')), n(float('nan'))),
            call('SAME_VALUE', f.array(), f.array()))
    f.print(call('FLOOR', n(-0.5)), call('CEIL', n(1.5)), call('MINIMUM', n(2), n(-1)),
            call('MINIMUM'), call('MAXIMUM'), call('HYPOT'))
    f.print(call('ROUND', n(2.5)), call('MINIMUM', n(-0.5), n(1)), call('SIGN', n(9)),
            call('POW', n(1), n(float('inf'))), call('CLZ32', n(0)), call('HYPOT', n(3), n(4)))
    f.print(call('IMUL', n(4294967295), n(1)), call('LENGTH_OF', f.array(n(1), n(2), n(3))))
    items = f.array(text('a'), text('b'), text('c'), text('d'))
    removed = call('ITEMS_SPLICE', items, n(1), n(2), f.undefined())
    f.print(call('LENGTH_OF', items), call('STRING', removed))
    f.print(call('IS_FINITE', n(1)), call('IS_FINITE', text('1')), call('IS_NAN', n(float('nan'))))
    info = call('AWAITABLE_INFO', settled(f, n(4)))
    f.print(f.item(info, 0), f.item(info, 1), call('AWAITABLE_INFO', n(4)))
    f.print(call('FROM_CHAR_CODE', n(65536 + 65)), call('VALUE_TYPE', call('STRING')))
    f.ret()


@program()
def engine_storage(p):
    """
    1 0 1 0
    2 4 3
    1 0
    1 0 1
    """
    f = p.main
    n, call = f.number, f.builtin
    raw = call('BYTES_OF', f.array(n(65), n(255)))
    plain = f.string('é')
    f.print(call('IS_BYTES', raw), call('IS_BYTES', plain), call('IS_BYTES', call('JOIN', raw, raw)),
            call('IS_BYTES', call('JOIN', raw, plain)))
    f.print(call('LENGTH_OF', raw), call('LENGTH_OF', call('JOIN', raw, raw)),
            call('LENGTH_OF', call('JOIN', raw, plain)))
    f.print(call('IS_CLOSURE', f.closure(p.function([], VOID))),
            call('IS_CLOSURE', f.intrinsic(24, BUILTIN['PRINT'])))
    p.functions[-1].ret()
    f.print(call('GC_AUTOMATIC', n(0)), call('GC_AUTOMATIC', n(1)), call('GC_AUTOMATIC', n(1)))
    f.ret()


def fixtures():
    return list(PROGRAMS)
