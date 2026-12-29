#include "wire.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

static void integers(void) {
  const uint32_t values[] = {0,       1,         2,         3,         127,
                             128,     255,       16383,     16384,     2097151,
                             2097152, 268435455, 268435456, UINT32_MAX};
  unsigned char bytes[8];
  for (size_t i = 0; i < sizeof values / sizeof *values; i++) {
    uint32_t out = UINT32_MAX;
    size_t n = zx01_write_u32(bytes, values[i]);
    assert(n == zx01_write_u32(NULL, values[i]));
    assert(zx01_read_u32(bytes, n, &out) == n && out == values[i]);
    assert(!zx01_read_u32(bytes, n - 1, &out));
    assert((zx01_read_count(bytes, n, &out) != 0) == (values[i] >= 3));
  }
  const unsigned char invalid[][6] = {
      {128, 0}, {129, 0}, {255, 255, 255, 255, 16}, {128, 128, 128, 128, 128, 0}};
  for (size_t i = 0; i < sizeof invalid / sizeof *invalid; i++) {
    uint32_t out;
    assert(!zx01_read_u32(invalid[i], sizeof invalid[i], &out));
  }
}

static void blocks(void) {
  uint32_t types[256];
  unsigned char bytes[1024];
  for (uint32_t i = 0; i < 256; i++) {
    types[i] = i;
  }
  const uint32_t counts[] = {0, 1, 2, 127, 128, 255, 256};
  for (size_t i = 0; i < sizeof counts / sizeof *counts; i++) {
    uint32_t count = counts[i];
    for (size_t k = 0; k < sizeof counts / sizeof *counts; k++) {
      uint32_t ops = counts[k];
      size_t n = zx01_encode_block(NULL, 0, types, count, ops);
      assert(n == count + (count < 128 ? 1 : 2) + (ops < 128 ? 1 : 2));
      memset(bytes, 0xa5, sizeof bytes);
      assert(!zx01_encode_block(bytes, n - 1, types, count, ops));
      for (size_t j = 0; j < n; j++) {
        assert(bytes[j] == 0xa5);
      }
      assert(zx01_encode_block(bytes, n, types, count, ops) == n);
      assert(bytes[n] == 0xa5);
      Zx01Block block = {0};
      assert(zx01_decode_block(bytes, n + 2 * ops, &block) == n);
      assert(block.parameters == count && block.count == ops);
      for (uint32_t j = 0; j < count; j++) {
        assert(block.types[j] == j);
      }
      assert(!zx01_decode_block(bytes, n + 2 * ops - 1, &block));
    }
  }
  types[0] = 256;
  assert(!zx01_encode_block(bytes, sizeof bytes, types, 1, 1));
}

static void roundtrip(const uint16_t *units, uint32_t count, uint32_t width) {
  size_t n = zx01_encode_text(NULL, 0, units, count);
  assert(n && !(n & 3));
  unsigned char *bytes = malloc(n);
  assert(bytes);
  memset(bytes, 0xa5, n);
  assert(!zx01_encode_text(bytes, n - 1, units, count));
  assert(bytes[0] == 0xa5 && bytes[n - 1] == 0xa5);
  assert(zx01_encode_text(bytes, n, units, count) == n);
  Zx01Text text = {0};
  assert(zx01_decode_text(bytes, n, &text) == n);
  assert(text.length == count && text.width == width);
  for (uint32_t i = 0; i < count; i++) {
    assert(zx01_text_unit(text, i) == units[i]);
  }
  assert(!zx01_decode_text(bytes, n - 1, &text));
  size_t payload = 4 + (size_t)count * width;
  if (payload < n) {
    bytes[payload] = 1;
    assert(!zx01_decode_text(bytes, n, &text));
  }
  free(bytes);
}

static void texts(void) {
  uint16_t *units = malloc(65536 * sizeof *units);
  assert(units);
  for (uint32_t i = 0; i < 65536; i++) {
    units[i] = (uint16_t)i;
  }
  roundtrip(NULL, 0, 1);
  for (uint32_t i = 1; i <= 128; i++) {
    roundtrip(units, i, 1);
  }
  /* Every UTF-16 code unit, including NUL, BOM and isolated surrogates. */
  roundtrip(units, 65536, 2);
  const uint16_t edge[] = {0xd800, 0, 0xdc00, 0xfeff, 0xffff};
  roundtrip(edge, 5, 2);
  assert(!zx01_encode_text(NULL, 0, units, UINT32_MAX));
  Zx01Text text = {0};
  const unsigned char invalid[][8] = {{1},
                                      {3, 0, 0, 0, 'a'},
                                      {2, 0, 0, 0, 128},
                                      {2, 0, 0, 0, 'a', 1},
                                      {255, 255, 255, 255}};
  for (size_t i = 0; i < sizeof invalid / sizeof *invalid; i++) {
    assert(!zx01_decode_text(invalid[i], sizeof invalid[i], &text));
  }
  /* Exercise every byte lane, scalar tail and offset. Wide text must contain
   * at least one non-ASCII unit, even when it occurs in the last position. */
  unsigned char storage[80];
  for (unsigned offset = 0; offset < 8; offset++) {
    unsigned char *bytes = storage + offset;
    for (uint32_t n = 1; n <= 32; n++) {
      size_t size = zx01_encode_text(bytes, 72, units, n);
      assert(size && zx01_decode_text(bytes, size, &text) == size);
      for (uint32_t k = 0; k < n; k++) {
        bytes[4 + k] |= 128;
        assert(!zx01_decode_text(bytes, size, &text));
        bytes[4 + k] &= 127;
      }
      /* A wide first unit makes the rest of the payload arbitrary, even
       * for an unaligned destination. Check the raw little-endian bytes. */
      units[0] = 0x80ff;
      memset(storage, 0xa5, sizeof storage);
      size = zx01_encode_text(bytes, 72, units, n);
      assert(size == ((2 * n + 7) & ~3u));
      assert(bytes[4] == 0xff && bytes[5] == 0x80);
      assert(bytes[size] == 0xa5 && (!offset || bytes[-1] == 0xa5));
      for (uint32_t k = 1; k < n; k++) {
        assert(bytes[4 + 2 * k] == k && !bytes[5 + 2 * k]);
      }
      units[0] = 0;
      units[n - 1] = 0x100;
      size = zx01_encode_text(bytes, 72, units, n);
      units[n - 1] = (uint16_t)(n - 1);
      assert(size && zx01_decode_text(bytes, size, &text) == size);
      bytes[4 + 2 * n - 1] = 0;
      assert(!zx01_decode_text(bytes, size, &text));
    }
  }
  free(units);
}

int main(void) {
  integers();
  blocks();
  texts();
  puts("ZX01 canonical metadata: integer boundaries, block prefixes and exact UTF-16 "
       "passed");
  return 0;
}
