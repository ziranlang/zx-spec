/* Exercise canonical encoding without a compiler, runtime or host provider. */
#include "wire.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

static void roundtrip(uint32_t op, uint32_t type, const uint32_t *args, uint32_t count,
                      uint32_t next, uint32_t width, size_t prefix) {
  size_t size = zx01_encode_instruction(NULL, 0, op, type, args, count, next);
  assert(size == prefix + (size_t)count * width);
  unsigned char *memory = malloc(size + 2);
  uint32_t *out = calloc(count + 1, sizeof *out);
  assert(memory && out);
  memset(memory, 0xa5, size + 2);
  unsigned char *bytes = memory + 1; /* Deliberately unaligned. */
  assert(!zx01_encode_instruction(bytes, size - 1, op, type, args, count, next));
  for (size_t i = 0; i < size + 2; i++) {
    assert(memory[i] == 0xa5);
  }
  assert(zx01_encode_instruction(bytes, size, op, type, args, count, next) == size);
  assert(memory[0] == 0xa5 && bytes[size] == 0xa5);
  Zx01Instruction ins;
  for (size_t i = 0; i < prefix; i++) {
    assert(!zx01_decode_instruction(bytes, i, &ins));
  }
  assert(!zx01_decode_instruction(bytes, size - 1, &ins));
  assert(zx01_decode_instruction(bytes, size + 1, &ins) == size);
  assert(ins.op == op && ins.type == type && ins.count == count && ins.width == width);
  assert(ins.data == bytes + prefix);
  zx01_operands(&ins, next, out);
  for (uint32_t i = 0; i < count; i++) {
    assert(out[i] == args[i] && zx01_operand(&ins, i, next) == args[i]);
  }
  assert(out[count] == 0);
  free(out);
  free(memory);
}

static void example(const char *path) {
  unsigned char block[13], encoded[8] = {0};
  FILE *file = fopen(path, "rb");
  assert(file && fread(block, 1, sizeof block, file) == 12);
  assert(!ferror(file));
  fclose(file);
  Zx01Block prefix = {0};
  assert(zx01_decode_block(block, 12, &prefix) == 4);
  assert(prefix.parameters == 2 && prefix.count == 2);
  assert(prefix.types[0] == ZX01_I32 && prefix.types[1] == ZX01_I32);
  const uint32_t pair[] = {0, 1}, result = 2;
  assert(zx01_encode_instruction(encoded, 8, ZX01_ADD, ZX01_I32, pair, 2, 2) == 4);
  assert(zx01_encode_instruction(encoded + 4, 4, ZX01_RETURN, ZX01_VOID, &result, 1,
                                 3) == 3);
  assert(!memcmp(block + 4, encoded, sizeof encoded));
}

int main(int argc, char **argv) {
  /* The printed comparison and interactive picker use these exact bytes. */
  if (argc == 5 && !strcmp(argv[1], "--add")) {
    uint32_t latest = (uint32_t)strtoul(argv[2], NULL, 10);
    uint32_t ids[] = {(uint32_t)strtoul(argv[3], NULL, 10),
                      (uint32_t)strtoul(argv[4], NULL, 10)};
    unsigned char bytes[10];
    size_t n = zx01_encode_instruction(bytes, sizeof bytes, ZX01_ADD, ZX01_I32, ids, 2,
                                       latest + 1);
    assert(n);
    for (size_t i = 0; i < n; i++) {
      printf("%02x", bytes[i]);
    }
    putchar('\n');
    return 0;
  }
  assert(argc == 2);
  example(argv[1]);
  roundtrip(ZX01_RETURN, ZX01_VOID, NULL, 0, 0, 1, 2);
  const uint32_t values[] = {0, 1, 255, 256, 65535, 65536, UINT32_MAX};
  for (size_t i = 0; i < sizeof values / sizeof *values; i++) {
    uint32_t v = values[i], width = v <= 255 ? 1 : v <= 65535 ? 2 : 4;
    roundtrip(ZX01_CONST, ZX01_I32, &v, 1, 0, width, 2);
    roundtrip(ZX01_CALL, ZX01_F64, (uint32_t[]){1, v}, 2, 3, width, 2);
    roundtrip(ZX01_CALL, ZX01_I32, (uint32_t[]){v, 2}, 2, 3, width, 2);
    for (uint32_t op = ZX01_ADD; op <= ZX01_ASHR; op++) {
      uint32_t pair[2] = {80000 - v, 80000};
      roundtrip(op, ZX01_I32, pair, 2, 80001, width, 2);
      roundtrip(op, ZX01_I32, (uint32_t[]){80000, 80000 - v}, 2, 80001, width, 2);
    }
  }
  uint32_t forward[] = {4, 0};
  roundtrip(ZX01_ADD, ZX01_I32, forward, 2, 2, 4, 2);
  roundtrip(ZX01_SELECT, ZX01_I32, (uint32_t[]){1, 256, 2}, 3, 2, 2, 3);
  const uint32_t counts[] = {3, 127, 128, 16383, 16384, 65534, 65535, 65536};
  uint32_t *many = calloc(65536, sizeof *many);
  assert(many);
  for (size_t i = 0; i < sizeof counts / sizeof *counts; i++) {
    uint32_t n = counts[i];
    many[n - 1] = UINT32_MAX;
    roundtrip(ZX01_CALL, ZX01_VOID, many, n, 0, 4, n < 128 ? 3 : n < 16384 ? 4 : 5);
    many[n - 1] = 0;
  }
  free(many);
  Zx01Instruction ins;
#define REJECT(...)                                                                    \
  do {                                                                                 \
    const unsigned char bytes[] = {__VA_ARGS__};                                       \
    assert(!zx01_decode_instruction(bytes, sizeof bytes, &ins));                       \
  } while (0)
  REJECT(1, 0x30); /* reserved width */
  REJECT(1, 0x10); /* zero operands with wide fields */
  REJECT(1, 0x50, 255, 0);
  REJECT(1, 0x60, 255, 255, 0, 0);
  REJECT(1, 0xc0, 2, 0, 0);
  REJECT(1, 0xc0, 0x83, 0, 0, 0, 0);
  REJECT(1, 0xc0, 0x80, 0x80, 0x80, 0x80, 0x10);
  REJECT(1, 0xc0, 0x80, 0x80, 0x80, 0x80, 0x80, 1);
  REJECT(1, 0xe0, 0xff, 0xff, 0xff, 0xff, 15);
  uint32_t count;
  assert(zx01_read_count((unsigned char[]){255, 255, 255, 255, 15}, 5, &count) == 5);
  assert(count == UINT32_MAX);
  assert(!zx01_encode_instruction(NULL, 0, 128, 0, NULL, 0, 0));
  assert(!zx01_encode_instruction(NULL, 0, 0, 32, NULL, 0, 0));
  assert(!zx01_encode_instruction(NULL, 0, ZX01_ADD, ZX01_I32, forward, 1, 0));
  assert(!zx01_encode_instruction(NULL, 0, ZX01_RETURN, 0, NULL, 1, 0));
  puts("PASS compact ZX01 bytes, distances, wide counts and malformed records");
  return 0;
}
