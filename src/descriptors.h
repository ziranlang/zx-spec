#ifndef ZIRAN_ZX_DESCRIPTORS_H
#define ZIRAN_ZX_DESCRIPTORS_H

/* Pure C99 descriptor wire reader. DATA is the whole image, because names are
 * checked against its texts. Bytes stay borrowed; the record and text indexes are
 * owned. Dispose them on success and failure. */
#include "wire.h"
#include <stdio.h>
#include <stdlib.h>

typedef struct {
  const unsigned char *data;
  size_t length, at, begin;
  uint32_t count, words, *starts;
  /* Per record, in the same allocation as starts. */
  uint32_t *depths, *sizes, *members;
  uint32_t depth, size, member; /* Of the record being read. */
  uint32_t *texts;              /* The byte offset of each text. */
  const char *error;
  char newer[80]; /* The text of an error about a value this reader does not know. */
} ZxDescriptors;

static inline void zx_descriptors_require(ZxDescriptors *d, int ok, const char *error) {
  if (!ok && !d->error) {
    d->error = error;
  }
}

/* A tag, kind or bit this reader does not know comes from a newer version of the
 * format, or from a damaged file; the reader cannot tell which, and reads no
 * further. FLAGS prints VALUE in hexadecimal. */
static inline void zx_descriptors_known(ZxDescriptors *d, int known, const char *what,
                                        uint32_t value, int flags) {
  if (!known && !d->error) {
    snprintf(d->newer, sizeof d->newer,
             flags ? "made by a newer version, or damaged (%s 0x%x)"
                   : "made by a newer version, or damaged (%s %u)",
             what, (unsigned)value);
    d->error = d->newer;
  }
}

static inline uint32_t zx_descriptors_word(ZxDescriptors *d) {
  if (d->error) {
    return 0;
  }
  if (d->at > d->length || d->length - d->at < 4) {
    d->error = "truncated descriptor";
    return 0;
  }
  uint32_t w = zx_image_word(d->data + d->at);
  d->at += 4;
  return w;
}

/* The index of the record at OFFSET, or COUNT. During decoding, count includes
 * only completed, earlier records. */
static inline uint32_t zx_descriptors_find(const ZxDescriptors *d, uint32_t offset) {
  uint32_t lo = 0, hi = d->count;
  while (lo < hi) {
    uint32_t mid = lo + (hi - lo) / 2;
    if (d->starts[mid] < offset) {
      lo = mid + 1;
    } else {
      hi = mid;
    }
  }
  return lo < d->count && d->starts[lo] == offset ? lo : d->count;
}

static inline int zx_descriptors_has(const ZxDescriptors *d, uint32_t offset) {
  return zx_descriptors_find(d, offset) < d->count;
}

static inline uint32_t zx_descriptors_at(const ZxDescriptors *d, uint32_t offset) {
  return zx_image_word(d->data + d->begin + (size_t)offset * 4);
}

static inline Zx01Text zx_descriptors_text(const ZxDescriptors *d, uint32_t index) {
  Zx01Text text = {0};
  zx01_decode_text(d->data + d->texts[index], d->length - d->texts[index], &text);
  return text;
}

/* Whether UNIT may stand in a name after its first unit. Outside ASCII this
 * excludes spaces, controls and general punctuation. */
static inline int zx_descriptors_name_unit(uint32_t unit) {
  if (unit < 128) {
    return (unit >= '0' && unit <= '9') || (unit >= 'A' && unit <= 'Z') ||
           (unit >= 'a' && unit <= 'z') || unit == '_' || unit == '$';
  }
  if (unit < 0xc0) {
    return unit == 0xaa || unit == 0xb5 || unit == 0xb7 || unit == 0xba;
  }
  return unit != 0xd7 && unit != 0xf7 && unit != 0x1680 &&
         (unit < 0x2000 || unit > 0x206f || unit == 0x200c || unit == 0x200d) &&
         (unit < 0x3000 || unit > 0x3004) && unit != 0xfeff && unit < 0xfff0;
}

/* Reads the text index of a type's name. Names are printed into other languages, so
 * nothing but a name may pass: an identifier, or with PATH several joined by dots. */
static inline uint32_t zx_descriptors_name(ZxDescriptors *d, uint32_t texts, int path,
                                           const char *error) {
  uint32_t index = zx_descriptors_word(d);
  zx_descriptors_require(d, index < texts, error);
  if (d->error) {
    return index;
  }
  Zx01Text text = zx_descriptors_text(d, index);
  int valid = text.length && text.length <= ZX_TYPE_MAX_NAME, first = 1;
  for (uint32_t i = 0; valid && i < text.length; i++) {
    uint32_t unit = zx01_text_unit(text, i);
    if (path && unit == '.') {
      valid = !first && i + 1 < text.length;
      first = 1;
      continue;
    }
    valid = zx_descriptors_name_unit(unit) &&
            !(first && ((unit >= '0' && unit <= '9') || unit == 0xb7 ||
                        unit == 0x200c || unit == 0x200d));
    if (unit >= 0xd800 && unit < 0xe000) {
      uint32_t next = i + 1 < text.length ? zx01_text_unit(text, i + 1) : 0;
      valid = valid && unit < 0xdc00 && next >= 0xdc00 && next < 0xe000;
      i++;
    }
    first = 0;
  }
  zx_descriptors_require(d, valid, error);
  return index;
}

/* A number or a truth value as a literal type spells it. */
static inline int zx_descriptors_literal(Zx01Text text, uint32_t kind) {
  uint32_t i = 0, digits = 0;
  if (kind == 2) {
    static const char *const words[] = {"true", "false"};
    int matches = 0;
    for (int w = 0; w < 2; w++) {
      size_t length = strlen(words[w]);
      int same = text.length == length;
      for (size_t k = 0; same && k < length; k++) {
        same = zx01_text_unit(text, (uint32_t)k) == (unsigned char)words[w][k];
      }
      matches |= same;
    }
    return matches;
  }
#define ZX_LITERAL_AT(c) (i < text.length && zx01_text_unit(text, i) == (c))
#define ZX_LITERAL_DIGITS()                                                            \
  for (digits = 0; i < text.length && zx01_text_unit(text, i) >= '0' &&                \
                   zx01_text_unit(text, i) <= '9';                                     \
       i++) {                                                                          \
    digits++;                                                                          \
  }
  i += ZX_LITERAL_AT('-');
  ZX_LITERAL_DIGITS()
  if (digits && ZX_LITERAL_AT('.')) {
    i++;
    ZX_LITERAL_DIGITS()
  }
  if (digits && ZX_LITERAL_AT('e')) {
    i++;
    i += ZX_LITERAL_AT('+') || ZX_LITERAL_AT('-');
    ZX_LITERAL_DIGITS()
  }
#undef ZX_LITERAL_AT
#undef ZX_LITERAL_DIGITS
  return digits && i == text.length;
}

/* Reads a reference to an earlier record of any tag, and returns that tag. */
static inline uint32_t zx_descriptors_record(ZxDescriptors *d, const char *error) {
  uint32_t ref = zx_descriptors_word(d);
  uint32_t index = zx_descriptors_find(d, ref);
  zx_descriptors_require(d, index < d->count, error);
  if (d->error) {
    return UINT32_MAX;
  }
  uint32_t tag = zx_descriptors_at(d, ref);
  int named = tag == ZX_TYPE_ALIAS ||
              (tag == ZX_TYPE_OBJECT && zx_descriptors_at(d, ref + 1) != UINT32_MAX);
  uint32_t size = named ? 1 : d->sizes[index];
  d->depth = d->depth > d->depths[index] ? d->depth : d->depths[index];
  zx_descriptors_require(d, d->depth < ZX_TYPE_MAX_DEPTH, "type is nested too deeply");
  zx_descriptors_require(d, size <= ZX_TYPE_MAX_SIZE - d->size, "type is too large");
  d->size += size;
  d->member = d->members[index];
  return tag;
}

/* Reads a reference to a type. Declarations and their variables are not types. */
static inline uint32_t zx_descriptors_ref(ZxDescriptors *d, const char *error) {
  uint32_t tag = zx_descriptors_record(d, error);
  zx_descriptors_require(d, tag != ZX_TYPE_TEMPLATE && tag != ZX_TYPE_VARIABLE, error);
  return tag;
}

/* Reads COUNT members of a union or an intersection. One of the same TAG within
 * another adds its own members, as it does when written out. */
static inline void zx_descriptors_members(ZxDescriptors *d, uint32_t tag,
                                          uint32_t count, const char *error) {
  uint32_t members = 0;
  for (uint32_t k = 0; k < count && !d->error; k++) {
    uint32_t child = zx_descriptors_ref(d, error);
    members += child == tag ? d->member : 1;
    zx_descriptors_require(d, members <= ZX_TYPE_MAX_MEMBERS, "too many members");
  }
  d->member = members;
}

/* What a generic signature or declaration was read as, once complete. */
static inline void zx_descriptors_generic(ZxDescriptors *d) {
  zx_descriptors_require(
      d, d->depth < ZX_TYPE_MAX_GENERIC_DEPTH && d->size <= ZX_TYPE_MAX_GENERIC_SIZE,
      "generic type is too large");
}

static inline int zx_descriptors_same_text(const ZxDescriptors *d, uint32_t a,
                                           uint32_t b) {
  Zx01Text x = zx_descriptors_text(d, a), y = zx_descriptors_text(d, b);
  return a == b || (x.length == y.length && x.width == y.width &&
                    !memcmp(x.data, y.data, (size_t)x.length * x.width));
}

/* The variables a generic signature or declaration binds. */
static inline void zx_descriptors_parameters(ZxDescriptors *d) {
  uint32_t count = zx_descriptors_word(d);
  uint32_t bound[64];
  zx_descriptors_require(d, count && count <= 64 && count <= (d->length - d->at) / 4,
                         "invalid generic parameters");
  for (uint32_t k = 0; k < count && !d->error; k++) {
    size_t at = d->at;
    uint32_t tag = zx_descriptors_record(d, "invalid generic parameter");
    zx_descriptors_require(d, tag == ZX_TYPE_PARAMETER || tag == ZX_TYPE_VARIABLE,
                           "invalid generic parameter");
    if (d->error) {
      return;
    }
    bound[k] = zx_image_word(d->data + at);
    if (tag == ZX_TYPE_VARIABLE) {
      bound[k] = zx_descriptors_at(d, bound[k] + 1);
    }
    bound[k] = zx_descriptors_at(d, bound[k] + 1);
    for (uint32_t prior = 0; prior < k; prior++) {
      zx_descriptors_require(d, !zx_descriptors_same_text(d, bound[prior], bound[k]),
                             "duplicate generic parameter");
    }
  }
}

static inline int zx_descriptors_export(const ZxDescriptors *d, uint32_t revision,
                                        uint32_t offset) {
  return offset == UINT32_MAX ||
         (revision == ZX_IMAGE_REV_TYPES && zx_descriptors_has(d, offset) &&
          zx_descriptors_at(d, offset) != ZX_TYPE_PUBLIC &&
          zx_descriptors_at(d, offset) != ZX_TYPE_VARIABLE &&
          zx_descriptors_at(d, offset) != ZX_TYPE_TEMPLATE);
}

static inline void zx_descriptors_dispose(ZxDescriptors *d) {
  free(d->starts);
  free(d->texts);
  d->starts = d->depths = d->sizes = d->members = d->texts = NULL;
  d->count = 0;
}

/* Finds the image's TEXTS, which come first after its header. */
static inline void zx_descriptors_index(ZxDescriptors *d, uint32_t texts) {
  size_t at = ZX_IMAGE_HEADER_SIZE;
  const char *error = "invalid descriptor texts";
  zx_descriptors_require(d,
                         d->length >= at + 4 && zx_image_word(d->data + at) == texts &&
                             texts <= (d->length - at - 4) / 4,
                         error);
  at += 4;
  for (uint32_t i = 0; i < texts && !d->error; i++) {
    Zx01Text text;
    size_t span = zx01_decode_text(d->data + at, d->length - at, &text);
    zx_descriptors_require(d, span != 0, error);
    d->texts[i] = (uint32_t)at;
    at += span;
  }
}

/* Reads the rev-2 count and records. Rev 1 consumes no table bytes.
 * Bounds counts before allocation and iteration; reports static errors. */
static inline int zx_descriptors_read(ZxDescriptors *d, const unsigned char *data,
                                      size_t length, size_t at, uint32_t revision,
                                      uint32_t texts) {
  memset(d, 0, sizeof *d);
  d->data = data;
  d->length = length;
  d->at = at;
  zx_descriptors_require(d, at <= length && length <= UINT32_MAX,
                         "invalid descriptor offset");
  if (revision == ZX_IMAGE_VERSION) {
    return !d->error;
  }
  zx_descriptors_known(d, revision == ZX_IMAGE_REV_TYPES, "image revision", revision, 0);
  uint32_t entries = zx_descriptors_word(d);
  d->begin = d->at;
  zx_descriptors_require(d, entries <= (length - d->at) / 8,
                         "invalid descriptor count");
  if (!d->error && entries) {
    d->starts = calloc(entries, 4 * sizeof *d->starts);
    d->texts = calloc((size_t)texts + 1, sizeof *d->texts);
    zx_descriptors_require(d, d->starts && d->texts, "out of memory");
    if (d->starts) {
      d->depths = d->starts + entries;
      d->sizes = d->depths + entries;
      d->members = d->sizes + entries;
    }
    zx_descriptors_index(d, texts);
  }
  for (uint32_t i = 0; i < entries && !d->error; i++) {
    size_t offset = (d->at - d->begin) / 4;
    zx_descriptors_require(d, offset <= UINT32_MAX, "descriptor offset overflow");
    uint32_t start = (uint32_t)offset;
    d->depth = 0;
    d->size = 1;
    d->member = 1;
    uint32_t tag = zx_descriptors_word(d);
    zx_descriptors_known(d, !(tag >> 16), "descriptor tag", tag, 1);
    switch (tag) {
    case ZX_TYPE_SCALAR:
    {
      uint32_t kind = zx_descriptors_word(d);
      zx_descriptors_known(d, kind <= ZX_TYPE_SYMBOL, "scalar kind", kind, 0);
    }
      break;
    case ZX_TYPE_ARRAY:
      zx_descriptors_ref(d, "invalid descriptor element");
      break;
    case ZX_TYPE_PROMISE:
      zx_descriptors_ref(d, "invalid promise descriptor");
      break;
    case ZX_TYPE_OBJECT: {
      size_t name = d->at;
      if (zx_descriptors_word(d) != UINT32_MAX) {
        d->at = name;
        zx_descriptors_name(d, texts, 1, "invalid record name");
      }
      uint32_t count = zx_descriptors_word(d);
      zx_descriptors_require(d, count <= (length - d->at) / 12,
                             "invalid record fields");
      zx_descriptors_require(d, count <= ZX_TYPE_MAX_FIELDS, "too many fields");
      for (uint32_t k = 0; k < count && !d->error; k++) {
        zx_descriptors_require(d, zx_descriptors_word(d) < texts, "invalid field name");
        zx_descriptors_ref(d, "invalid field descriptor");
        uint32_t field = zx_descriptors_word(d);
        zx_descriptors_known(d, !(field & ~3u), "field flags", field, 1);
      }
      break;
    }
    case ZX_TYPE_FUNCTION: {
      uint32_t count = zx_descriptors_word(d);
      size_t remaining = (length - d->at) / 4;
      zx_descriptors_require(d, remaining >= 2 && count <= remaining - 2,
                             "invalid parameter count");
      zx_descriptors_require(d, count <= ZX_TYPE_MAX_MEMBERS, "too many parameters");
      for (uint32_t k = 0; k <= count && !d->error; k++) {
        zx_descriptors_ref(d, "invalid function descriptor");
      }
      uint32_t flags = zx_descriptors_word(d);
      zx_descriptors_known(d,
                           !(flags & ~(3u | ZX_TYPE_FN_PARAM_FLAGS |
                                       ZX_TYPE_FN_PROPERTIES | ZX_TYPE_FN_GUARD)),
                           "function flags", flags, 1);
      if ((flags & ZX_TYPE_FN_REST) && !d->error) {
        zx_descriptors_require(d, count && !(flags & 2u), "invalid rest parameter");
        if (!d->error) {
          uint32_t last = zx_descriptors_at(d, start + 1 + count);
          uint32_t rest = zx_descriptors_at(d, last);
          zx_descriptors_require(d, rest == ZX_TYPE_ARRAY || rest == ZX_TYPE_PARAMETER,
                                 "invalid rest parameter");
        }
      }
      if (flags & ZX_TYPE_FN_PARAM_FLAGS) {
        uint32_t mask = zx_descriptors_word(d);
        /* All mask bits are in range for arities of 32 or more. */
        zx_descriptors_require(d, count >= 32 || (mask >> count) == 0,
                               "invalid parameter flags");
      }
      if (flags & ZX_TYPE_FN_PROPERTIES) {
        const char *error = "invalid function properties";
        zx_descriptors_require(d, zx_descriptors_ref(d, error) == ZX_TYPE_OBJECT,
                               error);
      }
      if (flags & ZX_TYPE_FN_GUARD) {
        const char *error = "invalid type guard";
        uint32_t parameter = zx_descriptors_word(d), kind = zx_descriptors_word(d);
        zx_descriptors_known(d, kind <= 1, "type guard kind", kind, 0);
        zx_descriptors_require(d, parameter < count, error);
        if (kind == 1 && !d->error && d->length - d->at >= 4 &&
            zx_image_word(d->data + d->at) == UINT32_MAX) {
          zx_descriptors_word(d);
        } else {
          zx_descriptors_ref(d, error);
        }
      }
      break;
    }
    case ZX_TYPE_UNION: {
      uint32_t count = zx_descriptors_word(d);
      zx_descriptors_require(d, count <= (length - d->at) / 4, "invalid union members");
      zx_descriptors_members(d, tag, count, "invalid union member");
      break;
    }
    case ZX_TYPE_OVERLOAD: {
      uint32_t count = zx_descriptors_word(d);
      size_t members = d->at;
      zx_descriptors_require(d, count && count <= (length - d->at) / 4,
                             "invalid overload members");
      zx_descriptors_require(d, count <= ZX_TYPE_MAX_OVERLOADS, "too many overloads");
      for (uint32_t k = 0; k < count && !d->error; k++) {
        size_t at = d->at;
        uint32_t child = zx_descriptors_ref(d, "invalid overload member");
        zx_descriptors_require(d, child == ZX_TYPE_FUNCTION || child == ZX_TYPE_GENERIC,
                               "invalid overload signature");
        for (uint32_t prior = 0; prior < k && !d->error; prior++) {
          zx_descriptors_require(d,
                                 zx_image_word(d->data + members + (size_t)prior * 4) !=
                                     zx_image_word(d->data + at),
                                 "duplicate overload member");
        }
      }
      break;
    }
    case ZX_TYPE_PARAMETER:
      zx_descriptors_name(d, texts, 0, "invalid type parameter name");
      break;
    case ZX_TYPE_NAMED:
      zx_descriptors_name(d, texts, 1, "invalid named type");
      break;
    case ZX_TYPE_TUPLE: {
      uint32_t count = zx_descriptors_word(d);
      zx_descriptors_require(d, count <= (length - d->at) / 4, "invalid tuple members");
      zx_descriptors_require(d, count <= ZX_TYPE_MAX_MEMBERS, "too many members");
      for (uint32_t k = 0; k < count && !d->error; k++) {
        zx_descriptors_ref(d, "invalid tuple member");
      }
      break;
    }
    case ZX_TYPE_GENERIC: {
      const char *error = "invalid generic body";
      zx_descriptors_parameters(d);
      zx_descriptors_require(d, zx_descriptors_ref(d, error) == ZX_TYPE_FUNCTION,
                             error);
      zx_descriptors_generic(d);
      break;
    }
    case ZX_TYPE_TEMPLATE:
      zx_descriptors_name(d, texts, 1, "invalid generic name");
      zx_descriptors_parameters(d);
      zx_descriptors_ref(d, "invalid generic body");
      zx_descriptors_generic(d);
      break;
    case ZX_TYPE_APPLICATION: {
      zx_descriptors_name(d, texts, 1, "invalid generic name");
      uint32_t count = zx_descriptors_word(d);
      zx_descriptors_require(d, count <= 64 && count <= (length - d->at) / 4,
                             "invalid type arguments");
      for (uint32_t k = 0; k < count && !d->error; k++) {
        zx_descriptors_ref(d, "invalid type argument");
      }
      break;
    }
    case ZX_TYPE_VARIABLE: {
      const char *error = "invalid generic parameter";
      zx_descriptors_require(d, zx_descriptors_ref(d, error) == ZX_TYPE_PARAMETER,
                             error);
      uint32_t flags = zx_descriptors_word(d);
      zx_descriptors_known(
          d, !(flags & ~(ZX_TYPE_VARIABLE_CONSTRAINT | ZX_TYPE_VARIABLE_DEFAULT)),
          "generic parameter flags", flags, 1);
      zx_descriptors_require(d, flags, "invalid generic parameter flags");
      if (flags & ZX_TYPE_VARIABLE_CONSTRAINT) {
        zx_descriptors_ref(d, "invalid constraint");
      }
      if (flags & ZX_TYPE_VARIABLE_DEFAULT) {
        zx_descriptors_ref(d, "invalid default");
      }
      break;
    }
    case ZX_TYPE_INTERSECTION: {
      uint32_t count = zx_descriptors_word(d);
      zx_descriptors_require(d, count >= 2 && count <= (length - d->at) / 4,
                             "invalid intersection members");
      zx_descriptors_members(d, tag, count, "invalid intersection member");
      break;
    }
    case ZX_TYPE_PUBLIC: {
      uint32_t count = zx_descriptors_word(d), previous = 0;
      zx_descriptors_require(d, i + 1 == entries, "public types are not last");
      zx_descriptors_require(d, count && count <= (length - d->at) / 4,
                             "invalid public types");
      for (uint32_t k = 0; k < count && !d->error; k++) {
        uint32_t ref = zx_descriptors_word(d);
        zx_descriptors_require(d, zx_descriptors_has(d, ref) && (!k || ref > previous),
                               "invalid public type");
        if (!d->error) {
          uint32_t child = zx_descriptors_at(d, ref);
          zx_descriptors_require(d,
                                 child == ZX_TYPE_ALIAS || child == ZX_TYPE_TEMPLATE ||
                                     (child == ZX_TYPE_OBJECT &&
                                      zx_descriptors_at(d, ref + 1) != UINT32_MAX),
                                 "invalid public type");
        }
        previous = ref;
      }
      break;
    }
    case ZX_TYPE_NOTE: {
      uint32_t child = zx_descriptors_ref(d, "invalid noted type");
      uint32_t kind = zx_descriptors_word(d), text = zx_descriptors_word(d);
      zx_descriptors_require(d, text == UINT32_MAX || text < texts, "invalid note");
      zx_descriptors_require(d,
                             kind != ZX_TYPE_NOTE_READONLY || child == ZX_TYPE_ARRAY ||
                                 child == ZX_TYPE_TUPLE,
                             "invalid readonly type");
      break;
    }
    case ZX_TYPE_ALIAS:
      zx_descriptors_name(d, texts, 1, "invalid alias name");
      zx_descriptors_ref(d, "invalid alias target");
      break;
    case ZX_TYPE_LITERAL: {
      uint32_t kind = zx_descriptors_word(d);
      zx_descriptors_known(d, kind >= 1 && kind <= 3, "literal kind", kind, 0);
      uint32_t value = zx_descriptors_word(d);
      zx_descriptors_require(d, value < texts, "invalid literal value");
      zx_descriptors_require(
          d,
          kind == 3 || (!d->error &&
                        zx_descriptors_literal(zx_descriptors_text(d, value), kind)),
          "invalid literal value");
      break;
    }
    default:
      zx_descriptors_known(d, 0, "descriptor tag", tag, 0);
    }
    if (!d->error) {
      int joins = tag == ZX_TYPE_UNION || tag == ZX_TYPE_INTERSECTION;
      d->members[d->count] = joins ? d->member : 1;
      d->depths[d->count] = d->depth + 1;
      d->sizes[d->count] = d->size;
      d->starts[d->count++] = start;
    }
  }
  size_t words = (d->at - d->begin) / 4;
  zx_descriptors_require(d, words <= UINT32_MAX, "descriptor size overflow");
  d->words = (uint32_t)words;
  return !d->error;
}

#endif
