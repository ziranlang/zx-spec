#ifndef ZIRAN_ZX_BUILTIN_IDS_H
#define ZIRAN_ZX_BUILTIN_IDS_H

#include <stdint.h>

/* Exact current builtin IDs extracted from runtime.h. Existing
 * compatibility debt, not new neutral operations. Preserve retired holes
 * when adapters remove entries; do not renumber remaining IDs. */
#define ZX_ERROR_CLASSES(X)                                                            \
  X(ZX_BUILTIN_ERROR, Error)                                                           \
  X(ZX_BUILTIN_EVAL_ERROR, EvalError)                                                  \
  X(ZX_BUILTIN_RANGE_ERROR, RangeError)                                                \
  X(ZX_BUILTIN_REFERENCE_ERROR, ReferenceError)                                        \
  X(ZX_BUILTIN_SYNTAX_ERROR, SyntaxError)                                              \
  X(ZX_BUILTIN_TYPE_ERROR, TypeError)                                                  \
  X(ZX_BUILTIN_URI_ERROR, URIError)                                                    \
  X(ZX_BUILTIN_AGGREGATE_ERROR, AggregateError)                                        \
  X(ZX_BUILTIN_SUPPRESSED_ERROR, SuppressedError)

enum {
  ZX_BUILTIN_PRINT = 0,
  ZX_BUILTIN_SIGNAL,
  ZX_BUILTIN_STRING,
  ZX_BUILTIN_TODAY,
  ZX_BUILTIN_ELEMENT,
  ZX_BUILTIN_FLOOR,
  ZX_BUILTIN_CEIL,
  ZX_BUILTIN_TRUNC,
  ZX_BUILTIN_ABS,
  ZX_BUILTIN_SQRT,
  ZX_BUILTIN_MINIMUM,
  ZX_BUILTIN_MAXIMUM,
  ZX_BUILTIN_READ_DATA,
  ZX_BUILTIN_WRITE_DATA,
  ZX_BUILTIN_STYLESHEET,
  /* Retired slots 15 through 17, 23 and 24 stay unassigned. */
  ZX_BUILTIN_NOW = 18,
  ZX_BUILTIN_TYPE_NAME,
  ZX_BUILTIN_IS_ARRAY,
  ZX_BUILTIN_OBJECT_KEYS,
  ZX_BUILTIN_FROM_CHAR_CODE,
  ZX_BUILTIN_LOCAL_TIME = 25,
  ZX_BUILTIN_RANDOM_ID,
  ZX_BUILTIN_VIEWPORT,
  ZX_BUILTIN_BOUNDS,
  ZX_BUILTIN_FOCUS,
  ZX_BUILTIN_SIN,
  ZX_BUILTIN_COS,
  ZX_BUILTIN_NUMBER,
  ZX_BUILTIN_TAN,
  ZX_BUILTIN_ASIN,
  ZX_BUILTIN_ACOS,
  ZX_BUILTIN_ATAN,
  ZX_BUILTIN_ATAN2,
  ZX_BUILTIN_POW,
  ZX_BUILTIN_EXP,
  ZX_BUILTIN_LOG,
  ZX_BUILTIN_LOG2,
  ZX_BUILTIN_LOG10,
  ZX_BUILTIN_ROUND,
  ZX_BUILTIN_SIGN,
  ZX_BUILTIN_CBRT,
  ZX_BUILTIN_HYPOT,
  ZX_BUILTIN_DROPPED,
  ZX_BUILTIN_MONITOR_BOUNDS,
  ZX_BUILTIN_WINDOW_BOUNDS,
  ZX_BUILTIN_REQUEST_CLOSE,
  ZX_BUILTIN_CLOSE,
  ZX_BUILTIN_UI_CAPABILITIES,
  ZX_BUILTIN_HOST_LOCALE,
  ZX_BUILTIN_QUERY_SELECTOR,
  ZX_BUILTIN_ELEMENT_BY_ID,
  ZX_BUILTIN_DOCUMENT,
  ZX_BUILTIN_NUMERIC_ARRAY,
  /* Retired slots 58 through 61 stay unassigned. */
  ZX_BUILTIN_AWAITABLE_INFO = 62,
  ZX_BUILTIN_TASK_AWAITABLE,
  ZX_BUILTIN_PROTECT,
  ZX_BUILTIN_FROM_CODE_POINT,
  ZX_BUILTIN_ACOSH,
  ZX_BUILTIN_ASINH,
  ZX_BUILTIN_ATANH,
  ZX_BUILTIN_CLZ32,
  ZX_BUILTIN_COSH,
  ZX_BUILTIN_EXPM1,
  ZX_BUILTIN_FROUND,
  ZX_BUILTIN_F16ROUND,
  ZX_BUILTIN_LOG1P,
  ZX_BUILTIN_SINH,
  ZX_BUILTIN_TANH,
  ZX_BUILTIN_IMUL,
  ZX_BUILTIN_RANDOM,
  ZX_BUILTIN_IS_FINITE,
  ZX_BUILTIN_IS_INTEGER,
  ZX_BUILTIN_IS_NAN,
  ZX_BUILTIN_IS_SAFE_INTEGER,
  ZX_BUILTIN_PARSE_FLOAT,
  ZX_BUILTIN_PARSE_INT,
  ZX_BUILTIN_ARRAY_FROM,
  ZX_BUILTIN_ARRAY_OF,
  ZX_BUILTIN_DOM_PARSER,
  ZX_BUILTIN_PARSE_HTML_UNSAFE,
  ZX_BUILTIN_C_STREAM,
  ZX_BUILTIN_C_CLOCK,
  ZX_BUILTIN_C_TERMINATE,
  ZX_BUILTIN_C_ENVIRONMENT,
  ZX_BUILTIN_C_SYSTEM,
  /* Retired slots 94 through 102 stay unassigned. */
  ZX_BUILTIN_GET_PROTOTYPE_OF = 103,
  ZX_BUILTIN_PROTOTYPE,
  ZX_BUILTIN_MAP,
  ZX_BUILTIN_SET,
  ZX_BUILTIN_WEAK_MAP,
  ZX_BUILTIN_WEAK_SET,
  ZX_BUILTIN_WEAK_REF,
  ZX_BUILTIN_FINALIZATION_REGISTRY,
  /* Retired slot 111 stays unassigned. */
  ZX_BUILTIN_ARRAY = 112,
  /* Retired slot 113 stays unassigned. */
  ZX_BUILTIN_BIGINT = 114,
  ZX_BUILTIN_BIGINT_AS_INT_N,
  ZX_BUILTIN_BIGINT_AS_UINT_N,
  ZX_BUILTIN_PRIVATE_RECEIVER,

#define ZX_ERROR_ENUM(id, name) id,
  ZX_ERROR_CLASSES(ZX_ERROR_ENUM)
#undef ZX_ERROR_ENUM
      ZX_BUILTIN_IS_ERROR,
  ZX_BUILTIN_SYMBOL,
  ZX_BUILTIN_SYMBOL_FOR,
  /* Retired slot 130 stays unassigned. */
  ZX_BUILTIN_WELL_KNOWN_SYMBOL = 131,
  /* Retired slot 132 stays unassigned. */
  ZX_BUILTIN_JSX_BINDING = 133,
  ZX_BUILTIN_ITERATOR_OPEN,
  /* Retired slot 135 stays unassigned. */
  ZX_BUILTIN_OBJECT_VALUES = 136,
  /* Retired slot 137 stays unassigned. */
  ZX_BUILTIN_OBJECT_ENTRIES = 138,
  /* Retired slots 139 through 142 stay unassigned. */
  ZX_BUILTIN_OBJECT_ASSIGN = 143,
  ZX_BUILTIN_OBJECT,
  ZX_BUILTIN_OBJECT_DESCRIPTOR,
  /* Retired slots 146, 149, 151, 154 and 155 stay unassigned. */
  ZX_BUILTIN_OBJECT_CREATE = 147,
  ZX_BUILTIN_OBJECT_DEFINE,
  ZX_BUILTIN_OBJECT_FREEZE = 150,
  ZX_BUILTIN_OBJECT_PREVENT = 152,
  ZX_BUILTIN_OBJECT_EXTENSIBLE,
  ZX_BUILTIN_OBJECT_SET_PROTOTYPE = 156,
  /* Retired slots 157 through 168, 170 through 173, 175 and 176 stay
     unassigned. */
  ZX_BUILTIN_DELETE = 169,
  ZX_BUILTIN_ATOMICS = 174,
  ZX_BUILTIN_BOOLEAN = 177,
  /* Retired slots 178 and 179 stay unassigned. */
  ZX_BUILTIN_ENCODE_URI = 180,
  ZX_BUILTIN_ENCODE_COMPONENT,
  ZX_BUILTIN_DECODE_URI,
  ZX_BUILTIN_DECODE_COMPONENT,
  ZX_BUILTIN_BOXED_IS,
  ZX_BUILTIN_FUNCTION_WRAP,
  /* Retired slots 186 and 187 stay unassigned. */
  ZX_BUILTIN_STRING_RAW = 188,
  ZX_BUILTIN_TEMPLATE_OBJECT,
  ZX_BUILTIN_CREATE_REALM = 191,
  ZX_BUILTIN_DYNAMIC_IMPORT,
  ZX_BUILTIN_FOR_IN_KEYS,
  ZX_BUILTIN_ASYNC_GET,
  ZX_BUILTIN_ASYNC_RUN,
  ZX_BUILTIN_DELAY,
  /* Explicit value identity, calls and storage inspection. */
  ZX_BUILTIN_SAME_VALUE = 206,
  ZX_BUILTIN_BYTES_OF = 211,
  ZX_BUILTIN_INVOKE_VALUES = 213,
  ZX_BUILTIN_VALUE_ID,
  ZX_BUILTIN_IS_CLOSURE,
  ZX_BUILTIN_CALL_WITH_RECEIVER,
  ZX_BUILTIN_PARAMETER_TYPE,
  ZX_BUILTIN_VALUE_TYPE,
  ZX_BUILTIN_IS_BYTES = 220,
  ZX_BUILTIN_USERDATA_STATE = 222,
  ZX_BUILTIN_IS_ACCESSOR,
  ZX_BUILTIN_USERDATA_CLASS = 225,
  /* Neutral string storage for every module: the length of a string, array
     or numeric view, one code unit, a run of code units, the join of two
     strings and the string of one code unit. Strings stay as stored, byte
     strings keep their mark, and any other operand is an error: no
     conversion or property lookup. */
  ZX_BUILTIN_LENGTH_OF = 227,
  ZX_BUILTIN_UNIT_AT,
  ZX_BUILTIN_UNITS,
  ZX_BUILTIN_JOIN,
  ZX_BUILTIN_UNIT_STRING,
  /* Neutral item and unit operations. Items are a dense array as stored:
     append one value, replace a run with the items of another array, copy a
     run, or find a value by SAME_VALUE equality. UNITS_FIND finds a run of
     code units forward or back. OWN_KEYS lists a plain record's own visible
     string keys: array-index keys ascending, then the others in insertion
     order. Starts and counts clamp like UNITS; any other operand is an
     error: no conversion, getter, proxy or prototype. */
  ZX_BUILTIN_ITEMS_APPEND,
  ZX_BUILTIN_ITEMS_SPLICE,
  ZX_BUILTIN_ITEMS_RANGE,
  ZX_BUILTIN_ITEMS_FIND,
  ZX_BUILTIN_UNITS_FIND,
  ZX_BUILTIN_OWN_KEYS,
  /* Neutral reflection of running code. FRAME_AT(level, fiber) is the frame
     LEVEL steps out from the one calling it, or void past the outermost:
     [function, current line, kind, whether a host function runs on it].
     Kind is 0 for a host function, 1 for compiled code without source
     positions and 2 for code with them. FUNCTION_INFO(function) is [source,
     first line, last line, kind, parameter count, capture count, name,
     whether it is its module's entry]; FUNCTION_LINES(function) lists the
     line of each line marker in code order. CAPTURE(function, index) is
     [name, value] of a capture and SET_CAPTURE stores into a shared capture
     cell, returning 1, or 0 when the capture is not a cell. FRAME_LOCAL and
     SET_FRAME_LOCAL do the same for the named locals of a frame's scope.
     FIBER is void for the running execution, or a suspended fiber (FIBER_NEW).
     Indexes count from 0.
     Which frames and functions a language shows stays in its modules. */
  ZX_BUILTIN_FRAME_AT,
  ZX_BUILTIN_FUNCTION_INFO,
  ZX_BUILTIN_FUNCTION_LINES,
  ZX_BUILTIN_CAPTURE,
  ZX_BUILTIN_SET_CAPTURE,
  ZX_BUILTIN_FRAME_LOCAL,
  ZX_BUILTIN_SET_FRAME_LOCAL,
  /* Neutral control of the collector. GC_COLLECT() runs a full collection.
     GC_COUNT() is the collector's heap estimate in KiB: a heap header for
     each object not yet collected and the payload bytes allocated since
     the last collection. GC_AUTOMATIC(on) turns collection at allocation
     safepoints on (1) or off (0) and returns the previous setting; a
     collection GC_COLLECT asks for still runs. */
  ZX_BUILTIN_GC_COLLECT,
  ZX_BUILTIN_GC_COUNT,
  ZX_BUILTIN_GC_AUTOMATIC,
  /* Strict object operations for compatibility modules and frontend
     lowering. PROPERTY_GET (object, key, receiver) reads a property for a
     receiver; PROPERTY_SET (object, key, value, receiver), PROPERTY_HAS
     (object, key), PROPERTY_DEFINE (object, key, descriptor record) and
     PROPERTY_DELETE (object, key) give 1 or 0; PROPERTY_KEYS (object)
     lists every own string and symbol key in storage order; PARENT_SET
     (object, parent or null) and EXTENSIONS_PREVENT (object) give 1 or 0;
     CALL_THIS (function, this, arguments) calls with an explicit this;
     CONSTRUCT (function, arguments, new target) constructs; IS_CONSTRUCTOR
     (value) gives 1 or 0. Keys are strings or symbols, targets are objects
     and argument lists are dense arrays; any other operand is an error with
     no conversion, but PROPERTY_HAS takes every key that GET takes. Calls and
     construction fail as the engine's own call and new do. */
  ZX_BUILTIN_PROPERTY_GET,
  ZX_BUILTIN_PROPERTY_SET,
  ZX_BUILTIN_PROPERTY_HAS,
  ZX_BUILTIN_PROPERTY_DEFINE,
  ZX_BUILTIN_PROPERTY_DELETE,
  ZX_BUILTIN_PROPERTY_KEYS,
  ZX_BUILTIN_PARENT_SET,
  ZX_BUILTIN_EXTENSIONS_PREVENT,
  ZX_BUILTIN_CALL_THIS,
  ZX_BUILTIN_CONSTRUCT,
  ZX_BUILTIN_IS_CONSTRUCTOR,
  /* Delegating objects. EXOTIC_NEW (methods, state, kind, backing) makes an
     object whose every ZX_OPERATION calls methods[operation] as
     method(state, operands...); kind bit 1 makes it callable and bit 2
     constructible, fixed at creation. A missing method is an engine error
     at call time. The backing object, or undefined, is one the methods stay
     consistent with; a host may check results against it. EXOTIC_STATE
     (value) gives a delegating object's state and undefined for any other
     value. */
  ZX_BUILTIN_EXOTIC_NEW,
  ZX_BUILTIN_EXOTIC_STATE,
  /* RECEIVER_FUNCTION (function, context, name, length) makes a function
     that cannot be constructed. Called with the receiver T and arguments A,
     it runs function(context, [T, ...A]); a call without a receiver passes
     undefined. It reports the given string as its name and the given
     non-negative integer as its length. */
  ZX_BUILTIN_RECEIVER_FUNCTION,
  /* EXOTIC_REVOKE (object) ends a delegating object's operations: every
     later object operation on it fails as the engine's own revoked-object
     error, without calling a method, and a host carrier for it is revoked
     too. Its kind and state stay readable. The module that made the object
     decides when to revoke it. */
  ZX_BUILTIN_EXOTIC_REVOKE,
  /* Neutral fibers over the runtime's execution stacks. FIBER_NEW(function)
     makes a fiber; the first FIBER_RESUME(fiber, value) calls
     function(value). FIBER_YIELD(value) suspends the running fiber and its
     resume returns [0, value]; the next resume's value is what FIBER_YIELD
     returns. A body that returns R gives [1, R] and one that throws E gives
     [2, E], and either finishes the fiber. FIBER_STATE is 0 suspended or not
     started, 1 running, 2 resuming another fiber and 3 finished; resuming
     any but a suspended fiber is an error. FIBER_CURRENT is the running
     fiber, or void outside every fiber. Values cross as single values. */
  ZX_BUILTIN_FIBER_NEW,
  ZX_BUILTIN_FIBER_RESUME,
  ZX_BUILTIN_FIBER_YIELD,
  ZX_BUILTIN_FIBER_STATE,
  ZX_BUILTIN_FIBER_CURRENT,
  /* HANDLE_CALL(body, handler) invokes body() and returns [true, value].
     On an exception, handler(error) runs exactly once before failing frames
     unwind, and the result is [false, handlerResult]. If the handler throws,
     the result is [false, newException]; this handler is not called again.
     Both operands must be functions. Values cross unchanged. */
  ZX_BUILTIN_HANDLE_CALL,
  /* RESULT_TYPE(value) is the result type a closure's function declares: a
     storage category, 0 for void, 253 for an async function, 254 for one
     that returns result packs or 255 for one that returns any value. A value
     that is not a closure, a builtin or host function included, declares none
     and gives -1. Any other number of operands is an error. */
  ZX_BUILTIN_RESULT_TYPE,
  /* Awaitables: results that arrive later. AWAITABLE_NEW() makes an open one.
     AWAITABLE_SETTLE(awaitable, value, failed) settles it with exactly that
     value and gives 1, or 0 when it was settled before. AWAITABLE_REACT(
     awaitable, done, failed, state) calls the matching function with the state
     and the value in a queue item of its own once it is settled, and counts as
     observing it.
     AWAITABLE_PARENT(object or null) sets where the calling module's code looks
     up members of awaitables; a module without a setting uses its caller's.
     JOB_ENQUEUE(function, array) calls the function with the array's items in a
     queue item of its own. TASK_FINISH(function) makes the running body, when
     it ends without an error, call function(awaitable, value) instead of
     settling its awaitable. */
  ZX_BUILTIN_AWAITABLE_NEW,
  ZX_BUILTIN_AWAITABLE_SETTLE,
  ZX_BUILTIN_AWAITABLE_REACT,
  ZX_BUILTIN_AWAITABLE_PARENT,
  ZX_BUILTIN_JOB_ENQUEUE,
  ZX_BUILTIN_TASK_FINISH,
  /* Hidden object state. STATE_SET(object, key, name, value) gives an
     ordinary object a state and the class name it reports, neither of which
     any property operation or copy can see. The key is an object that the
     owning module keeps to itself and is compared by identity: the same key
     replaces the state, another key is a type error. STATE_GET(value, key)
     gives the state, and undefined for a value without one under that key. */
  ZX_BUILTIN_STATE_SET,
  ZX_BUILTIN_STATE_GET,
  /* TEXT_HASH (text) gives its 32-bit FNV-1a hash over the code points, with
     a lone surrogate as itself and 0 for the empty text. TABLE_CHANGES
     (table) gives a number that grows with every write to a Map or Set, so a
     copy can be checked without comparing it. */
  ZX_BUILTIN_TEXT_HASH,
  ZX_BUILTIN_TABLE_CHANGES,
  /* Plain values inside objects, keys and integers, for every language.
     BOXED_VALUE(object) is the plain value an object wraps, read from the
     object itself: no property, prototype or program code changes it; any
     value that wraps none is an error. KEY_DESCRIPTION(key) is the
     description a unique key was made with, or undefined for one made
     without; any other operand is an error. DIGITS(integer, radix) writes a
     big integer in a radix from 2 to 36 with lowercase letters and a leading
     "-" when negative; any other operand is an error. */
  ZX_BUILTIN_BOXED_VALUE,
  ZX_BUILTIN_KEY_DESCRIPTION,
  ZX_BUILTIN_DIGITS,
  /* BIND(function, receiver, array) is a function that calls the function
     with that receiver and the array's items before its own arguments.
     Constructing it constructs the function with the same arguments and
     ignores the receiver; an instance test asks the function. It has no own
     name or length. Any other operand is an error. */
  ZX_BUILTIN_BIND,
  /* PATTERN_COMPILE(text, options) compiles a pattern in the default syntax
     of PCRE2 10.49 over UTF-16 code units, without \C. Option bits: 1
     ignores case; 2 matches Unicode code points, where a lone surrogate in
     a text reads as U+FFFD; 4 says the caller ignores a group that was set
     in an earlier repetition of a group around it, so a match may leave it
     unset.
     It gives a pattern, or the reason as text when the pattern does not
     compile or this runner cannot match it exactly. Any other operand is
     an error. */
  ZX_BUILTIN_PATTERN_COMPILE,
  /* PATTERN_MATCH(pattern, text, start, options) finds the first match at
     or after code unit START. It gives a start and an end offset per group
     from group 0, -1 twice for an unset one, or null when there is no match
     or START is past the end. Option bit 1 matches at START only; bit 2
     searches from 0 and leaves START to callout 2. Bits 4, 8 and 16 choose
     another answer: 4 gives the text of each group, undefined for an unset
     one, and then the start of the match; 8 gives the offsets of all matches,
     one after the other in one array, where the search goes on a character
     later after an empty match; 4 and 8 together give one array of texts and
     start per match, 8 and 32 the text of each match; 16 gives true or false.
     Callouts in the pattern
     fail the current path: (?C1) when the group closed last is empty; (?C2)
     before START, and with option bit 1 anywhere but START; (?C'U<a>-<b>')
     unless the text's own code unit there is from a to b; (?C'G<n>,<m>...')
     when another listed group ends after group n, or is set while n is not.
     A matcher limit reached, a start inside a surrogate pair of a
     code-point pattern and any other operand are errors. */
  ZX_BUILTIN_PATTERN_MATCH,
  /* STATE_NAME(value) is the class name given to the value's hidden state
     by STATE_SET, or undefined when it has none. It runs no program code. */
  ZX_BUILTIN_STATE_NAME,
  /* METHOD_DEFINE(core, name, length, other, ...) registers methods of plain
     values. METHOD runs the core operation of that number for operands it
     covers and calls other(receiver, arguments, method) for the rest, where
     method runs this same method whatever its name leads to by then. An
     undefined `other` keeps the one already registered. A single text lists
     methods without a function of their own: each name, then its core number
     and its length as code units from 256 up. */
  ZX_BUILTIN_METHOD_DEFINE = 287,
  /* LOCALE(operation, operands) reads the host's locale data: tags, patterns,
     number, date and list text, plural forms, names, order, text boundaries
     and normal forms. builtins.md lists the operations. */
  ZX_BUILTIN_LOCALE,
  ZX_BUILTIN_INSTANCE = 289,
  ZX_BUILTIN_METHODS = 290,
  /* ERROR_TEXT(function) adds a function that describes thrown values. For a
     value that nothing catches, the runner calls these functions with it in
     the order they were added, and reports the first text that one gives. Any
     other result, or an error in the function, means it does not know the
     value; with none that does, the runner uses its own words. Adding the same
     function again changes nothing. Any other operand is an error. */
  ZX_BUILTIN_ERROR_TEXT = 291,
  ZX_BUILTIN_FIBER_STACK = 292,
  ZX_BUILTIN_COUNT
};

/* Object operations in their fixed table order, with their operands after
   the object: GET (key, receiver), SET (key, value, receiver), HAS (key),
   OWN_PROPERTY (key) giving a complete descriptor record or undefined,
   OWN_KEYS () giving every own string and symbol key, DEFINE (key,
   descriptor record), DELETE (key), PARENT (), SET_PARENT (object or null),
   EXTENSIBLE (), PREVENT_EXTENSIONS (), CALL (this, arguments), CONSTRUCT
   (arguments, new target) and VALUE_TYPE () giving the storage category the
   object presents. Predicates and changes give 1 or 0. */
enum {
  ZX_OPERATION_GET,
  ZX_OPERATION_SET,
  ZX_OPERATION_HAS,
  ZX_OPERATION_OWN_PROPERTY,
  ZX_OPERATION_OWN_KEYS,
  ZX_OPERATION_DEFINE,
  ZX_OPERATION_DELETE,
  ZX_OPERATION_PARENT,
  ZX_OPERATION_SET_PARENT,
  ZX_OPERATION_EXTENSIBLE,
  ZX_OPERATION_PREVENT_EXTENSIONS,
  ZX_OPERATION_CALL,
  ZX_OPERATION_CONSTRUCT,
  ZX_OPERATION_VALUE_TYPE,
  ZX_OPERATION_COUNT
};

/* Table capacity includes holes. Check before decoding or dispatching a slot. */
static inline int zx_wire_builtin_valid(uint32_t id) {
  return id < ZX_BUILTIN_COUNT && (id < 15 || id > 17) && id != 23 && id != 24 &&
         (id < 139 || id > 142) && (id < 197 || id > 205) && (id < 207 || id > 210) &&
         id != 212 && id != 219 && id != 221 && id != 224 && id != 226 &&
         (id < 157 || id > 168) && (id < 170 || id > 173) && id != 175 && id != 176 &&
         id != 178 && id != 179 && (id < 58 || id > 61) && (id < 94 || id > 102) &&
         id != 111 && id != 113 && id != 130 && id != 135 && id != 186 && id != 187 &&
         id != 190 && id != 132 && id != 137 && id != 146 && id != 149 && id != 151 &&
         id != 154 && id != 155;
}

#endif
