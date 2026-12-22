#!/usr/bin/env python3
"""Run the programs in run_programs.py with one runner and compare the results.

The runner is a command. `{}` stands for the image, which otherwise comes last.
It writes the program's output to standard output, exits with zero when the
program and its pending work finish, and with any other status after an uncaught
error or a trap."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_programs import fixtures  # noqa: E402


def run(command, image, seconds=60):
    """The finished process, or None when it ran out of time."""
    words = [str(image) if word == '{}' else word for word in command]
    if '{}' not in command:
        words.append(str(image))
    try:
        return subprocess.run(words, stdin=subprocess.DEVNULL, capture_output=True, timeout=seconds)
    except subprocess.TimeoutExpired:
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runner', help='command that runs one image')
    parser.add_argument('--check', metavar='ZX01-CHECK', help='verify the images with this reader')
    parser.add_argument('--write', type=Path, help='save the images and expected results here')
    parser.add_argument('--skip', action='append', default=[], metavar='NAME=REASON',
                        help='a program this runner does not support; reported, never hidden')
    parser.add_argument('--only', action='append', default=[], metavar='NAME')
    parser.add_argument('--timeout', type=float, default=60, metavar='SECONDS',
                        help='time limit for one program')
    parser.add_argument('--jobs', type=int, default=min(8, os.cpu_count() or 1))
    args = parser.parse_args()
    programs = fixtures()
    names = [name for name, *_ in programs]
    assert len(names) == len(set(names)), 'program names must be unique'
    skipped = dict(item.split('=', 1) for item in args.skip)
    unknown = (set(skipped) | set(args.only)) - set(names)
    if unknown:
        parser.error('no such program: ' + ', '.join(sorted(unknown)))
    if args.write:
        args.write.mkdir(parents=True, exist_ok=True)
        for name, image, _, _ in programs:
            (args.write / (name + '.zx')).write_bytes(image)
        (args.write / 'expected.json').write_text(json.dumps(
            [{'name': n, 'output': o, 'ends': e} for n, _, o, e in programs], indent=2,
            ensure_ascii=False) + '\n')
    if not args.runner and not args.check:
        print(f'{len(programs)} programs')
        return 0
    command = shlex.split(args.runner or '')
    chosen = [p for p in programs if p[0] not in skipped and (not args.only or p[0] in args.only)]
    failures = 0
    with tempfile.TemporaryDirectory(prefix='zx01-run-') as temporary:
        def one(item):
            name, image, _, _ = item
            path = Path(temporary) / (name + '.zx')
            path.write_bytes(image)
            return run(command, path, args.timeout)
        if args.check:
            for item in programs:
                image = Path(temporary) / 'check.zx'
                image.write_bytes(item[1])
                checked = run([args.check], image)
                assert checked and not checked.returncode, (item[0], checked and checked.stderr.decode())
            print(f'{len(programs)} programs are valid images')
        if not args.runner:
            return 0
        with ThreadPoolExecutor(args.jobs) as pool:
            for (name, _, output, ends), result in zip(chosen, pool.map(one, chosen)):
                if result is None:
                    failures += 1
                    print(f'FAIL {name}: no result within {args.timeout:g} seconds')
                    continue
                shown = result.stdout.decode('utf-8', 'replace').replace('\r\n', '\n')
                # A signal or a shell's report of one is a crash, not an ending.
                ended = (result.returncode == 0 if ends == 'normally'
                         else 0 < result.returncode < 128)
                if shown == output and ended:
                    continue
                failures += 1
                if failures > 12:
                    print(f'FAIL {name}')
                    continue
                print(f'FAIL {name}: should end {ends}; exit {result.returncode}\n'
                      f'  expected {output!r}\n  printed  {shown!r}\n'
                      f'  errors   {result.stderr.decode("utf-8", "replace")[-240:]!r}')
    for name, reason in skipped.items():
        print(f'SKIP {name}: {reason}')
    print(f'{"FAIL" if failures else "PASS"}: {len(chosen) - failures} of {len(chosen)} programs '
          f'passed, {len(skipped)} skipped')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
