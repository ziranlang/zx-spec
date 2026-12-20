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
#define ZX01_FEATURES 1u

/* ZX_IMAGE_REV_TYPES marks images that carry public type descriptors beside
   their exports. Both descriptor revisions require compact instructions. */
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
  ZX_TYPE_LITERAL = 7
};

#define ZX_TYPE_BYTES 12
#define ZX_TYPE_UNKNOWN 13
/* Declared public types also write the undefined scalar, so an optional
   member reads back as undefined rather than void, and the TypeScript top
   type `unknown`, distinct from the dynamic boundary 13. */
#define ZX_TYPE_UNDEFINED 14
#define ZX_TYPE_TOP 15

/* Function descriptor flags bit 4: a word of per-parameter optional bits
   (one bit per parameter, set for optional, trailing parameters first)
   follows the flags word. Readers reject unsupported flags. */
#define ZX_TYPE_FN_PARAM_FLAGS 0x10u

/* Bit 5 appends one earlier OBJECT descriptor reference after any optional
   parameter mask, preserving both the callable signature and its fields. */
#define ZX_TYPE_FN_PROPERTIES 0x20u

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
  static const unsigned char counts[] = {1, 1, 2, 3, 3, 3, 2, 1, 1, 1, 1, 2, 1, 2, 2};
  for (int i = 0; i < 3; i++) {
    operands[i] = ZX01_I32;
  }
  *result =
      op == ZX_MEMORY_FREE || op == ZX_MEMORY_COPY || op == ZX_MEMORY_FILL ||
              op == ZX_MEMORY_LEAVE || op == ZX_MEMORY_DATA
          ? ZX01_VOID
      : op == ZX_MEMORY_TEXT || op == ZX_MEMORY_TEXT_BYTES || op == ZX_MEMORY_ARRAY
          ? ZX01_DYN
          : ZX01_I32;
  if (op == ZX_MEMORY_DATA) {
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

/* A count of three or more follows the header as a minimal unsigned LEB128.
   Stop at five bytes. Only the low four bits of the fifth byte may be set. */
static inline size_t zx01_read_count(const unsigned char *p, size_t size,
                                     uint32_t *count) {
  uint32_t n = 0;
  for (unsigned i = 0; i < 5 && i < size; i++) {
    uint32_t b = p[i];
    if (i == 4 && b > 15) {
      return 0;
    }
    n |= (b & 127u) << (7 * i);
    if (b < 128) {
      if (n < 3 || (i && !b)) {
        return 0;
      }
      *count = n;
      return i + 1;
    }
  }
  return 0;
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
  if (n == 2 && zx01_uses_distances(ins->op)) {
    out[0] = zx01_operand(ins, 0, next);
    out[1] = zx01_operand(ins, 1, next);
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
         zx_image_word(p + 8) == size && zx_image_word(p + 12) == ZX01_FEATURES;
}

#endif
