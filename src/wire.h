#ifndef ZIRAN_ZX_WIRE_H
#define ZIRAN_ZX_WIRE_H

/* Current ZX01 wire declarations. This header is C99-only and has no
 * compiler, execution-IR, runtime, provider or instruction-body dependency.
 * docs/image.md is the evolving specification; these definitions are
 * shared by its current producers and consumers. */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define ZX_IMAGE_MAGIC "ZX01"
#define ZX01_FEATURES 7u
/* Optional: the image ends with a table of parents for kinds of values. */
#define ZX01_FEATURE_PARENTS 16u
/* Optional: a list of source lines for each function comes last. */
#define ZX01_FEATURE_LINES 32u
#define ZX01_OPTIONAL_FEATURES (ZX01_FEATURE_PARENTS | ZX01_FEATURE_LINES)
/* The highest line that an image can name. */
#define ZX01_LINE_MAX 0x3fffffu

/* The kinds of values that can have a parent of their own. */
static inline int zx_parent_kind_valid(uint32_t kind) {
  return (kind >= 1 && kind <= 17) || (kind >= 20 && kind <= 23) ||
         (kind >= 32 && kind <= 37) || (kind >= 49 && kind <= 72) ||
         (kind >= 128 && kind <= 32767);
}

/* ZX_IMAGE_REV_TYPES marks images that carry public type descriptors beside
   their exports. Both revisions require compact instructions, blocks and text. */
enum { ZX_IMAGE_HEADER_SIZE = 16, ZX_IMAGE_VERSION = 1, ZX_IMAGE_REV_TYPES = 2 };

/* Public type descriptor tags: the low 16 bits of a tag word. Scalars name
   a runtime value kind; BYTES and UNKNOWN are descriptor-space extensions
   beyond ZX_PROMISE. The high 16 bits are reserved and must be zero. */
enum {
  ZX_TYPE_SCALAR = 0,
  ZX_TYPE_ARRAY = 1,
  ZX_TYPE_OBJECT = 2,
  ZX_TYPE_FUNCTION = 3,
  ZX_TYPE_UNION = 4,
  ZX_TYPE_NAMED = 5,
  /* An alias names another entry: [tag, name, target]. A literal carries a
     literal value: [tag, kind, value], where kind is 1 (number) or 3
     (string) and value is the string pool index of its exact text. */
  ZX_TYPE_ALIAS = 6,
  ZX_TYPE_LITERAL = 7,
  /* A typed promise preserves its resolved type: [tag, child offset]. */
  ZX_TYPE_PROMISE = 8,
  /* A bound type variable carries its text name. A tuple preserves each
     position. A generic signature binds earlier PARAMETER descriptors and
     then names its earlier FUNCTION body. These are public types only. */
  ZX_TYPE_PARAMETER = 9,
  ZX_TYPE_TUPLE = 10,
  ZX_TYPE_GENERIC = 11,
  /* Ordered callable alternatives; unlike UNION, overloads select one
     signature. Each child is a FUNCTION or independently bound GENERIC. */
  ZX_TYPE_OVERLOAD = 12,
  /* A named declaration with type parameters: [tag, name, count, parameters,
     body]. APPLICATION names one and gives its arguments: [tag, name, count,
     arguments]. Neither writes the applied type out, so recursion ends. */
  ZX_TYPE_TEMPLATE = 13,
  ZX_TYPE_APPLICATION = 14,
  /* A PARAMETER with a constraint, a default or both, in the binding list of a
     GENERIC or TEMPLATE: [tag, parameter, flags, constraint, default]. */
  ZX_TYPE_VARIABLE = 15,
  /* A value that has all of its members' types. */
  ZX_TYPE_INTERSECTION = 16,
  /* The table's last record: named types a library exports although no
     exported value mentions them. */
  ZX_TYPE_PUBLIC = 17,
  /* What else is known about a type: [tag, type, kind, text or none]. A reader
     that does not know the kind reads the type alone. */
  ZX_TYPE_NOTE = 18
};

#define ZX_TYPE_BYTES 12
#define ZX_TYPE_UNKNOWN 13
/* Declared public types also write the undefined scalar, so an optional
   member reads back as undefined rather than void, and the TypeScript top
   type `unknown`, distinct from the dynamic boundary 13. */
#define ZX_TYPE_UNDEFINED 14
#define ZX_TYPE_TOP 15
#define ZX_TYPE_BIGINT 16
/* No value at all, any value that is not a primitive, and any symbol. */
#define ZX_TYPE_NEVER 17
#define ZX_TYPE_NON_PRIMITIVE 18
#define ZX_TYPE_SYMBOL 19

/* The kinds of NOTE: a readonly array or tuple, the name of a tuple position, a
   position that may be left out, one that collects the rest into the list it
   notes, and a type that is the receiver's own. Names and receivers are reserved:
   readers accept them, but nothing writes them yet. A program that records an
   imported type again may drop the kinds it does not know. */
#define ZX_TYPE_NOTE_READONLY 0
#define ZX_TYPE_NOTE_LABEL 1
#define ZX_TYPE_NOTE_OPTIONAL 2
#define ZX_TYPE_NOTE_REST 3
#define ZX_TYPE_NOTE_THIS 4

#define ZX_TYPE_VARIABLE_CONSTRAINT 0x1u
#define ZX_TYPE_VARIABLE_DEFAULT 0x2u

/* Bounds on public types, so that no reader recurses or prints without end.
   Depth counts nested records. Size counts the records a type writes out,
   where a named type inside another counts once. */
#define ZX_TYPE_MAX_DEPTH 1024u
#define ZX_TYPE_MAX_SIZE 1048576u
#define ZX_TYPE_MAX_OVERLOADS 1024u
/* The members a union or an intersection has once those within it are written out,
   and the positions of a tuple or a signature. */
#define ZX_TYPE_MAX_MEMBERS 4096u
#define ZX_TYPE_MAX_FIELDS 16384u
/* A generic signature or declaration is read as a whole each time it is used. */
#define ZX_TYPE_MAX_GENERIC_DEPTH 128u
#define ZX_TYPE_MAX_GENERIC_SIZE 65536u
/* UTF-16 units in the name of a type or a type parameter. */
#define ZX_TYPE_MAX_NAME 1024u

/* Function descriptor flags bit 0: the last parameter collects every further
   argument and is an array of their type. It excludes bit 1, which accepts
   arguments of any count and type. */
#define ZX_TYPE_FN_REST 0x1u

/* Function descriptor flags bit 4: a word of per-parameter optional bits
   (one bit per parameter, set for optional, trailing parameters first)
   follows the flags word. Readers reject unsupported flags. */
#define ZX_TYPE_FN_PARAM_FLAGS 0x10u

/* Bit 5 appends one earlier OBJECT descriptor reference after any optional
   parameter mask, preserving both the callable signature and its fields. */
#define ZX_TYPE_FN_PROPERTIES 0x20u

/* Bit 6 appends what a call proves about one argument, after the other
   optional words: the parameter's index, 0 when a true result proves it or 1
   when returning does, and its type, or none for "is truthy" with 1. */
#define ZX_TYPE_FN_GUARD 0x40u

/* The words after the flags word that FLAGS announces. */
static inline uint32_t zx_type_function_extra(uint32_t flags) {
  return !!(flags & ZX_TYPE_FN_PARAM_FLAGS) + !!(flags & ZX_TYPE_FN_PROPERTIES) +
         3 * !!(flags & ZX_TYPE_FN_GUARD);
}

#define ZX01_TYPES(X)                                                                  \
  X(VOID, 0, "void")                                                                   \
  X(BOOL, 1, "bool")                                                                   \
  X(I32, 4, "i32")                                                                     \
  X(I64, 5, "i64")                                                                     \
  X(F32, 6, "f32")                                                                     \
  X(F64, 7, "f64")                                                                     \
  X(DYN, 8, "dyn")                                                                     \
  X(TEXT, 9, "text")                                                                   \
  X(BYTES, 10, "bytes")                                                                \
  X(FN, 11, "fn")                                                                      \
  X(CELL, 12, "cell")                                                                  \
  X(ARRAY, 15, "array")                                                                \
  X(OBJECT, 16, "object")                                                              \
  X(NULL_VALUE, 17, "null")

#define ZX01_OPERATIONS(X)                                                             \
  X(CONST, 1, "const")                                                                 \
  X(STRING, 2, "text.const")                                                           \
  X(UNDEFINED, 4, "undefined")                                                         \
  X(NULL, 5, "null")                                                                   \
  X(BOX, 6, "box")                                                                     \
  X(UNBOX, 7, "unbox")                                                                 \
  X(CONVERT, 9, "convert")                                                             \
  X(BITS, 10, "bits")                                                                  \
  X(SELECT, 11, "select")                                                              \
  X(ADD, 12, "add")                                                                    \
  X(SUB, 13, "sub")                                                                    \
  X(MUL, 14, "mul")                                                                    \
  X(SDIV, 15, "sdiv")                                                                  \
  X(UDIV, 16, "udiv")                                                                  \
  X(SREM, 17, "srem")                                                                  \
  X(UREM, 18, "urem")                                                                  \
  X(DIV, 19, "fdiv")                                                                   \
  X(FREM, 20, "frem")                                                                  \
  X(BAND, 21, "and")                                                                   \
  X(BOR, 22, "or")                                                                     \
  X(XOR, 23, "xor")                                                                    \
  X(SHL, 24, "shl")                                                                    \
  X(LSHR, 25, "lshr")                                                                  \
  X(ASHR, 26, "ashr")                                                                  \
  X(COMPARE, 27, "compare")                                                            \
  X(NEG, 28, "neg")                                                                    \
  X(NOT, 29, "not")                                                                    \
  X(GLOBAL_GET, 30, "global.get")                                                      \
  X(GLOBAL_SET, 31, "global.set")                                                      \
  X(NEW, 32, "cell.new")                                                               \
  X(GET, 33, "cell.get")                                                               \
  X(SET, 34, "cell.set")                                                               \
  X(CAPTURE, 35, "capture")                                                            \
  X(CLOSURE, 36, "closure")                                                            \
  X(CALL, 37, "call")                                                                  \
  X(RESOURCE, 40, "resource")                                                          \
  X(INTRINSIC, 41, "intrinsic")                                                        \
  X(LOAD, 47, "load")                                                                  \
  X(STORE, 48, "store")                                                                \
  X(MEMORY, 65, "memory")                                                              \
  X(FLOOR, 66, "floor")                                                                \
  X(CEIL, 67, "ceil")                                                                  \
  X(TRUNC, 68, "trunc")                                                                \
  X(SQRT, 69, "sqrt")                                                                  \
  X(HOST_BIND, 52, "host.bind")                                                        \
  X(ARGUMENT, 54, "argument.get")                                                      \
  X(REST, 55, "argument.rest")                                                         \
  X(RENEW, 56, "cell.renew")                                                           \
  X(LINE, 61, "line")                                                                  \
  X(DEBUG_INFO, 62, "debug.info")                                                      \
  X(DEBUG_SCOPE, 63, "debug.scope")                                                    \
  X(ENV_CELL, 64, "env.cell")                                                          \
  X(JUMP, 80, "jump")                                                                  \
  X(BRANCH, 81, "branch")                                                              \
  X(RETURN, 82, "return")                                                              \
  X(THROW, 83, "throw")                                                                \
  X(SCOPE_EXIT, 87, "scope.exit")

#define ZX01_ID(symbol, id, mnemonic) ZX01_##symbol = id,

enum { ZX01_TYPES(ZX01_ID) };

enum { ZX01_OPERATIONS(ZX01_ID) };

#undef ZX01_ID

/* The operations on one float that round it or take its root. */
#define ZX01_FLOAT_UNARY(op) ((op) >= ZX01_FLOOR && (op) <= ZX01_SQRT)

/* Linear C memory addresses are i32 byte offsets. A load or store names
   its width, signedness and register type. A pointer occupies eight bytes
   and a dynamic value four, held in the memory's side table. */
enum {
  ZX_LOAD_U8,
  ZX_LOAD_S8,
  ZX_LOAD_U16,
  ZX_LOAD_S16,
  ZX_LOAD_I32,
  ZX_LOAD_I64,
  ZX_LOAD_F32,
  ZX_LOAD_F64,
  ZX_LOAD_POINTER,
  ZX_LOAD_VALUE,
  ZX_LOAD_KINDS
};

enum {
  ZX_STORE_I8,
  ZX_STORE_I16,
  ZX_STORE_I32,
  ZX_STORE_I64,
  ZX_STORE_F32,
  ZX_STORE_F64,
  ZX_STORE_POINTER,
  ZX_STORE_VALUE,
  ZX_STORE_KINDS
};

/* memory operations: a, b and c are i32 unless noted. */
enum {
  ZX_MEMORY_ALLOC,      /* size -> address */
  ZX_MEMORY_FREE,       /* address */
  ZX_MEMORY_RESIZE,     /* address size -> address */
  ZX_MEMORY_COPY,       /* to from bytes, overlap-safe */
  ZX_MEMORY_FILL,       /* address byte bytes */
  ZX_MEMORY_COMPARE,    /* left right bytes -> -1, 0 or 1 */
  ZX_MEMORY_ZEROED,     /* count size -> address */
  ZX_MEMORY_TEXT,       /* address -> dyn text of NUL-terminated UTF-8 */
  ZX_MEMORY_ENTER,      /* bytes -> shadow stack frame address */
  ZX_MEMORY_LEAVE,      /* bytes */
  ZX_MEMORY_LENGTH,     /* address -> bytes before NUL */
  ZX_MEMORY_DATA,       /* address dyn-bytes: copy the bytes */
  ZX_MEMORY_UTF8,       /* dyn text -> new NUL-terminated UTF-8 allocation */
  ZX_MEMORY_TEXT_BYTES, /* address bytes -> dyn text of exactly bytes of UTF-8 */
  ZX_MEMORY_ARRAY,      /* address count -> dyn array of count stored values */
  ZX_MEMORY_BYTES,      /* address bytes -> dyn byte string of exactly those bytes */
  ZX_MEMORY_UNITS,      /* address count -> dyn string of count 16-bit code units */
  ZX_MEMORY_UNIT_DATA,  /* address dyn-string capacity -> units, storing at most
                           capacity of them as 16-bit words */
  ZX_MEMORY_TREE_DATA,  /* address dyn capacity -> bytes of the value tree, or -1 if
                           the value is not plain; docs/value-tree.md */
  ZX_MEMORY_TREE,       /* address bytes -> dyn value of exactly those tree bytes */
  ZX_MEMORY_TRIM,       /* top padding -> whether free pages were released */
  ZX_MEMORY_SHA256,     /* state blocks count: hash 64-byte blocks into 8 words */
  ZX_MEMORY_ROOTS,      /* bounds to capacity -> how many words in the range of
                           addresses the program holds outside of its blocks, or -1 */
  ZX_MEMORY_FIBER,      /* zero -> a number for the running fiber, or 0 */
  ZX_MEMORY_RESUME,     /* number -> whether that fiber waits again, 0 once it ended */
  ZX_MEMORY_YIELD,      /* zero: suspend the running fiber */
  ZX_MEMORY_OPERATIONS
};

static inline uint32_t zx01_load_type(uint32_t kind) {
  return kind == ZX_LOAD_I64     ? ZX01_I64
         : kind == ZX_LOAD_F32   ? ZX01_F32
         : kind == ZX_LOAD_F64   ? ZX01_F64
         : kind == ZX_LOAD_VALUE ? ZX01_DYN
                                 : ZX01_I32;
}

static inline uint32_t zx01_store_type(uint32_t kind) {
  return kind == ZX_STORE_I64     ? ZX01_I64
         : kind == ZX_STORE_F32   ? ZX01_F32
         : kind == ZX_STORE_F64   ? ZX01_F64
         : kind == ZX_STORE_VALUE ? ZX01_DYN
                                  : ZX01_I32;
}

/* Operand count, operand types and result type of a memory operation. */
static inline uint32_t zx01_memory_shape(uint32_t op, uint32_t *operands,
                                         uint32_t *result) {
  static const unsigned char counts[] = {1, 1, 2, 3, 3, 3, 2, 1, 1, 1,
                                         1, 2, 1, 2, 2, 2, 2, 3, 3, 2, 1, 3, 3,
                                         1, 1, 1};
  for (int i = 0; i < 3; i++) {
    operands[i] = ZX01_I32;
  }
  *result = op == ZX_MEMORY_FREE || op == ZX_MEMORY_COPY || op == ZX_MEMORY_FILL ||
                    op == ZX_MEMORY_LEAVE || op == ZX_MEMORY_DATA ||
                    op == ZX_MEMORY_SHA256 || op == ZX_MEMORY_YIELD
                ? ZX01_VOID
            : op == ZX_MEMORY_TEXT || op == ZX_MEMORY_TEXT_BYTES ||
                    op == ZX_MEMORY_ARRAY || op == ZX_MEMORY_BYTES ||
                    op == ZX_MEMORY_UNITS || op == ZX_MEMORY_TREE
                ? ZX01_DYN
                : ZX01_I32;
  if (op == ZX_MEMORY_DATA || op == ZX_MEMORY_UNIT_DATA || op == ZX_MEMORY_TREE_DATA) {
    operands[1] = ZX01_DYN;
  }
  if (op == ZX_MEMORY_UTF8) {
    operands[0] = ZX01_DYN;
  }
  return op < ZX_MEMORY_OPERATIONS ? counts[op] : 0;
}

static inline int zx01_scalar(uint32_t type) {
  return type == ZX01_BOOL || type == ZX01_I32 || type == ZX01_I64 ||
         type == ZX01_F32 || type == ZX01_F64;
}

static inline uint32_t zx_image_word(const unsigned char *p) {
  return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) |
         ((uint32_t)p[3] << 24);
}

/* Instructions are byte records. The view borrows the bounded operand span
   from the image. Validation of the opcode, arity, types and SSA belongs to
   the graph reader. Width is in bytes, not the two-bit code in the header. */
typedef struct {
  uint32_t op, type, count, width;
  const unsigned char *data;
} Zx01Instruction;

static inline int zx01_uses_distances(uint32_t op) {
  return op >= ZX01_ADD && op <= ZX01_ASHR;
}

/* The same subtraction maps an ID to its distance and back. Unsigned wrap
   also represents values from dominating blocks that appear later on disk. */
static inline uint32_t zx01_distance(uint32_t next, uint32_t value) {
  return next - 1u - value;
}

/* Canonical unsigned LEB128, bounded to one u32. */
static inline size_t zx01_read_u32(const unsigned char *p, size_t size,
                                   uint32_t *count) {
  uint32_t n = 0;
  for (unsigned i = 0; i < 5 && i < size; i++) {
    uint32_t b = p[i];
    if (i == 4 && b > 15) {
      return 0;
    }
    n |= (b & 127u) << (7 * i);
    if (b < 128) {
      if (i && !b) {
        return 0;
      }
      *count = n;
      return i + 1;
    }
  }
  return 0;
}

static inline size_t zx01_write_u32(unsigned char *p, uint32_t value) {
  size_t n = 0;
  do {
    unsigned char b = (unsigned char)(value & 127u);
    value >>= 7;
    if (p) {
      p[n] = (unsigned char)(b | (value ? 128 : 0));
    }
    n++;
  } while (value);
  return n;
}

/* The lines of one function. After zx01_next_line returned 1, LINE is the line of
 * the code from INSTRUCTION on, counted through all blocks. */
typedef struct {
  const unsigned char *at, *end;
  uint32_t instruction, line, after;
} Zx01Lines;

static inline int64_t zx01_line_change(uint32_t word) {
  return word & 1 ? -(int64_t)(word >> 1) - 1 : (int64_t)(word >> 1);
}

/* Opens the list at P and returns its size in bytes, or 0 when it is wrong. LINE
 * goes from the first line of the function before to that of this one, and stays
 * when this one has none. */
static inline size_t zx01_open_lines(const unsigned char *p, size_t size,
                                     uint32_t *line, Zx01Lines *out) {
  uint32_t length, change = 0;
  size_t head = zx01_read_u32(p, size, &length);
  if (!head || length > size - head) {
    return 0;
  }
  *out = (Zx01Lines){p + head, p + head + length, 0, 0, 0};
  if (length) {
    size_t span = zx01_read_u32(out->at, length, &change);
    int64_t first = (int64_t)*line + zx01_line_change(change);
    if (!span || first < 1 || first > ZX01_LINE_MAX) {
      return 0;
    }
    out->at += span;
    out->line = *line = (uint32_t)first;
  }
  return head + length;
}

/* 1 for another step, 0 at the end, -1 for a wrong list. */
static inline int zx01_next_line(Zx01Lines *lines) {
  if (lines->at == lines->end) {
    return 0;
  }
  uint32_t byte = *lines->at++, gap = byte & 15, change;
  int64_t step = (int64_t)(byte >> 4) - 3;
  if (gap == 15) {
    size_t span = zx01_read_u32(lines->at, (size_t)(lines->end - lines->at), &gap);
    lines->at += span;
    size_t rest = zx01_read_u32(lines->at, (size_t)(lines->end - lines->at), &change);
    lines->at += rest;
    step = rest ? zx01_line_change(change) : 0;
    if (byte != 15 || !span || !rest || (gap < 15 && step >= -3 && step <= 12)) {
      return -1;
    }
  }
  int64_t line = (int64_t)lines->line + step;
  if (gap >= UINT32_MAX - lines->after || line < 1 || line > ZX01_LINE_MAX ||
      (!step && lines->after)) {
    return -1;
  }
  lines->instruction = lines->after + gap;
  lines->after = lines->instruction + 1;
  lines->line = (uint32_t)line;
  return 1;
}

/* Writes the step that skips GAP instructions and changes the line by STEP. It has
 * at most 11 bytes. Returns its size, also when P is NULL. */
static inline size_t zx01_write_line(unsigned char *p, uint32_t gap, int32_t step) {
  int shorter = gap < 15 && step >= -3 && step <= 12;
  if (p) {
    *p = (unsigned char)(shorter ? gap | (uint32_t)(step + 3) << 4 : 15u);
  }
  if (shorter) {
    return 1;
  }
  size_t n = 1 + zx01_write_u32(p ? p + 1 : NULL, gap);
  uint32_t change = step < 0 ? 2u * (uint32_t)-(step + 1) + 1 : 2u * (uint32_t)step;
  return n + zx01_write_u32(p ? p + n : NULL, change);
}

/* Instruction count code 3 has no spelling for counts zero through two. */
static inline size_t zx01_read_count(const unsigned char *p, size_t size,
                                     uint32_t *count) {
  size_t n = zx01_read_u32(p, size, count);
  return n && *count >= 3 ? n : 0;
}

typedef struct {
  uint32_t parameters, count;
  const unsigned char *types;
} Zx01Block;

/* Only the prefix is consumed here. Instructions and final block padding are
 * checked by the graph consumer, which also checks type IDs and terminators. */
static inline size_t zx01_decode_block(const unsigned char *p, size_t size,
                                       Zx01Block *out) {
  uint32_t parameters, count;
  size_t first = zx01_read_u32(p, size, &parameters);
  if (!first || parameters > size - first) {
    return 0;
  }
  size_t at = first + parameters;
  size_t last = zx01_read_u32(p + at, size - at, &count);
  if (!last || count > (size - at - last) / 2) {
    return 0;
  }
  *out = (Zx01Block){parameters, count, p + first};
  return at + last;
}

/* Atomic write, or a size query when dst is NULL. */
static inline size_t zx01_encode_block(unsigned char *dst, size_t capacity,
                                       const uint32_t *types, uint32_t parameters,
                                       uint32_t count) {
  if (parameters && !types) {
    return 0;
  }
  for (uint32_t i = 0; i < parameters; i++) {
    if (types[i] > UINT8_MAX) {
      return 0;
    }
  }
  /* Single-byte counts need neither a sizing pass nor a LEB128 loop. */
  if (parameters < 128 && count < 128) {
    size_t size = parameters + 2;
    if (!dst) {
      return size;
    }
    if (capacity < size) {
      return 0;
    }
    dst[0] = (unsigned char)parameters;
    for (uint32_t i = 0; i < parameters; i++) {
      dst[1 + i] = (unsigned char)types[i];
    }
    dst[1 + parameters] = (unsigned char)count;
    return size;
  }
  size_t first = zx01_write_u32(NULL, parameters);
  size_t last = zx01_write_u32(NULL, count);
  if (parameters > SIZE_MAX - first - last) {
    return 0;
  }
  size_t size = first + parameters + last;
  if (!dst) {
    return size;
  }
  if (capacity < size) {
    return 0;
  }
  zx01_write_u32(dst, parameters);
  for (uint32_t i = 0; i < parameters; i++) {
    dst[first + i] = (unsigned char)types[i];
  }
  zx01_write_u32(dst + first + parameters, count);
  return size;
}

typedef struct {
  const unsigned char *data;
  uint32_t length, width;
} Zx01Text;

static inline uint16_t zx01_text_unit(Zx01Text text, uint32_t i) {
  const unsigned char *p = text.data + (size_t)i * text.width;
  return (uint16_t)(p[0] | (text.width == 2 ? (uint16_t)p[1] << 8 : 0));
}

/* A text record includes its tagged unit count and zero alignment bytes.
 * ASCII uses one byte per unit; all other text keeps exact UTF-16LE units.
 * Reject alternate spellings, including a wide empty or all-ASCII record. */
static inline size_t zx01_decode_text(const unsigned char *p, size_t size,
                                      Zx01Text *out) {
  if (size < 4) {
    return 0;
  }
  uint32_t tag = zx_image_word(p), length = tag >> 1, width = 1u + (tag & 1u);
  if (length > (size - 4) / width) {
    return 0;
  }
  Zx01Text text = {p + 4, length, width};
  if (width == 1) {
    /* The high-bit mask is independent of byte order. Never read padding
     * or assume alignment of the record in the caller's buffer. */
    uint64_t bits = 0;
    uint32_t i = 0;
    for (; length - i >= 8; i += 8) {
      uint64_t chunk;
      memcpy(&chunk, text.data + i, sizeof chunk);
      bits |= chunk;
    }
    for (; i < length; i++) {
      bits |= text.data[i];
    }
    if (bits & UINT64_C(0x8080808080808080)) {
      return 0;
    }
  } else {
    /* Every UTF-16 unit is valid, including an isolated surrogate. One
     * non-ASCII unit suffices to establish the canonical wide encoding. */
    uint32_t i = 0;
    while (i < length && zx01_text_unit(text, i) <= 127) {
      i++;
    }
    if (i == length) {
      return 0;
    }
  }
  size_t at = 4 + (size_t)length * width, padding = (0u - at) & 3u;
  if (padding > size - at) {
    return 0;
  }
  for (size_t i = 0; i < padding; i++) {
    if (p[at + i]) {
      return 0;
    }
  }
  *out = text;
  return at + padding;
}

static inline size_t zx01_encode_text(unsigned char *dst, size_t capacity,
                                      const uint16_t *units, uint32_t length) {
  if (length > UINT32_MAX / 2 || (length && !units)) {
    return 0;
  }
  uint32_t width = 1;
  for (uint32_t i = 0; i < length; i++) {
    if (units[i] > 127) {
      width = 2;
      break;
    }
  }
  if (length > (SIZE_MAX - 7) / width) {
    return 0;
  }
  size_t payload = (size_t)length * width;
  size_t size = (payload + 7) & ~(size_t)3;
  if (size > UINT32_MAX) {
    return 0;
  }
  if (!dst) {
    return size;
  }
  if (capacity < size) {
    return 0;
  }
  uint32_t tag = (length << 1) | (width - 1);
  for (unsigned i = 0; i < 4; i++) {
    dst[i] = (unsigned char)(tag >> (8 * i));
  }
  const uint16_t one = 1;
  if (width == 1) {
    for (uint32_t j = 0; j < length; j++) {
      dst[4 + j] = (unsigned char)units[j];
    }
  } else if (*(const unsigned char *)&one) {
    memcpy(dst + 4, units, payload);
  } else {
    for (uint32_t j = 0; j < length; j++) {
      dst[4 + (size_t)j * 2] = (unsigned char)units[j];
      dst[5 + (size_t)j * 2] = (unsigned char)(units[j] >> 8);
    }
  }
  memset(dst + 4 + payload, 0, size - 4 - payload);
  return size;
}

/* Return the exact span, excluding block padding, or zero on invalid input.
   The usual one-byte fields need no scan and no intermediate allocation. */
static inline size_t zx01_decode_instruction(const unsigned char *bytes, size_t size,
                                             Zx01Instruction *out) {
  if (size < 2) {
    return 0;
  }
  uint32_t h = bytes[0] | ((uint32_t)bytes[1] << 8);
  uint32_t code = (h >> 12) & 3, n = h >> 14;
  if (code == 3) {
    return 0;
  }
  size_t prefix = 2;
  if (n == 3) {
    if (size < 3) {
      return 0;
    }
    if (bytes[2] < 128) {
      n = bytes[2];
      if (n < 3) {
        return 0;
      }
      prefix++;
    } else {
      size_t extra = zx01_read_count(bytes + 2, size - 2, &n);
      if (!extra) {
        return 0;
      }
      prefix += extra;
    }
  }
  if (n > ((size - prefix) >> code)) {
    return 0;
  }
  size_t span = (size_t)n << code;
  const unsigned char *p = bytes + prefix;
  if (code) {
    /* At least one operand must need the high half of this width. */
    size_t i = 0;
    if (code == 1) {
      while (i < span && !p[i + 1]) {
        i += 2;
      }
    } else {
      while (i < span && !(p[i + 2] | p[i + 3])) {
        i += 4;
      }
    }
    if (i == span) {
      return 0;
    }
  }
  out->op = h & 127;
  out->type = (h >> 7) & 31;
  out->count = n;
  out->width = 1u << code;
  out->data = p;
  return prefix + span;
}

/* Callers check index against count before reading a logical operand. */
static inline uint32_t zx01_operand(const Zx01Instruction *ins, uint32_t index,
                                    uint32_t next) {
  const unsigned char *p = ins->data + (size_t)index * ins->width;
  uint32_t v = ins->width == 1   ? p[0]
               : ins->width == 2 ? p[0] | ((uint32_t)p[1] << 8)
                                 : zx_image_word(p);
  return zx01_uses_distances(ins->op) ? zx01_distance(next, v) : v;
}

/* Decode directly to the consumer's count slots. Dispatch on width once. */
static inline void zx01_operands(const Zx01Instruction *ins, uint32_t next,
                                 uint32_t *out) {
  const unsigned char *p = ins->data;
  uint32_t n = ins->count;
  if (ins->width == 1 && n == 2) {
    uint32_t x = p[0], y = p[1];
    if (zx01_uses_distances(ins->op)) {
      x = next - 1u - x;
      y = next - 1u - y;
    }
    out[0] = x;
    out[1] = y;
    return;
  }
  if (ins->width == 1) {
    for (uint32_t i = 0; i < n; i++) {
      out[i] = p[i];
    }
  } else if (ins->width == 2) {
    for (uint32_t i = 0; i < n; i++, p += 2) {
      out[i] = p[0] | ((uint32_t)p[1] << 8);
    }
  } else {
    for (uint32_t i = 0; i < n; i++, p += 4) {
      out[i] = zx_image_word(p);
    }
  }
  if (zx01_uses_distances(ins->op)) {
    for (uint32_t i = 0; i < n; i++) {
      out[i] = zx01_distance(next, out[i]);
    }
  }
}

/* If dst is NULL, compute the length. Otherwise write the whole instruction
   or nothing. The encoder takes ordinary operand values, including SSA IDs. */
static inline size_t zx01_encode_instruction(unsigned char *dst, size_t capacity,
                                             uint32_t op, uint32_t type,
                                             const uint32_t *args, uint32_t count,
                                             uint32_t next) {
  int relative = zx01_uses_distances(op);
  if (op >= 128 || type >= 32 || (relative && count != 2) || (count && !args) ||
      count > UINT32_MAX - 2u) {
    return 0;
  }
  /* The short header carries the entire count. Keep both operands in
     registers from width selection through the final byte stores. */
  if (count == 1 || count == 2) {
    uint32_t x = args[0], y = count == 2 ? args[1] : 0;
    if (relative) {
      x = next - 1u - x;
      y = next - 1u - y;
    }
    if ((x | y) <= UINT16_MAX) {
      unsigned wide = (x | y) > UINT8_MAX;
      size_t length = 2 + (count << wide);
      if (!dst) {
        return length;
      }
      if (capacity < length) {
        return 0;
      }
      dst[0] = (unsigned char)(op | (type << 7));
      dst[1] = (unsigned char)((type >> 1) | (wide << 4) | (count << 6));
      dst[2] = (unsigned char)x;
      if (wide) {
        dst[3] = (unsigned char)(x >> 8);
        if (count == 2) {
          dst[4] = (unsigned char)y;
          dst[5] = (unsigned char)(y >> 8);
        }
      } else if (count == 2) {
        dst[3] = (unsigned char)y;
      }
      return length;
    }
  }
  uint32_t bits = 0;
  if (relative) {
    bits = zx01_distance(next, args[0]) | zx01_distance(next, args[1]);
  } else {
    for (uint32_t i = 0; i < count; i++) {
      bits |= args[i];
    }
  }
  uint32_t code = bits <= UINT8_MAX ? 0 : bits <= UINT16_MAX ? 1 : 2;
  size_t prefix = 2;
  if (count >= 3) {
    for (uint32_t value = count; value; value >>= 7) {
      prefix++;
    }
  }
  if (count > ((UINT32_MAX - prefix) >> code)) {
    return 0;
  }
  size_t length = prefix + ((size_t)count << code);
  if (!dst) {
    return length;
  }
  if (capacity < length) {
    return 0;
  }
  uint32_t h = op | (type << 7) | (code << 12) | ((count < 3 ? count : 3) << 14);
  *dst++ = (unsigned char)h;
  *dst++ = (unsigned char)(h >> 8);
  if (count >= 3) {
    uint32_t n = count;
    while (n >= 128) {
      *dst++ = (unsigned char)((n & 127) | 128);
      n >>= 7;
    }
    *dst++ = (unsigned char)n;
  }
  for (uint32_t i = 0; i < count; i++) {
    uint32_t v = relative ? zx01_distance(next, args[i]) : args[i];
    *dst++ = (unsigned char)v;
    if (code) {
      *dst++ = (unsigned char)(v >> 8);
      if (code == 2) {
        *dst++ = (unsigned char)(v >> 16);
        *dst++ = (unsigned char)(v >> 24);
      }
    }
  }
  return length;
}

static inline int zx_image_has_magic(const void *bytes, size_t size) {
  return size >= ZX_IMAGE_HEADER_SIZE && !memcmp(bytes, ZX_IMAGE_MAGIC, 4);
}

static inline int zx_image_is_current(const void *bytes, size_t size) {
  const unsigned char *p = bytes;
  if (!zx_image_has_magic(bytes, size)) {
    return 0;
  }
  uint32_t rev = zx_image_word(p + 4);
  return (rev == ZX_IMAGE_VERSION || rev == ZX_IMAGE_REV_TYPES) &&
         zx_image_word(p + 8) == size &&
         (zx_image_word(p + 12) & ~ZX01_OPTIONAL_FEATURES) == ZX01_FEATURES;
}

#endif
