#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Exhaustive verification of Lemmas 2.3 and 2.4 in the manuscript."""

from argparse import ArgumentParser
from functools import lru_cache
from itertools import combinations
import gzip
import hashlib
import json
from pathlib import Path


def require(condition, message):
    """Raise RuntimeError if condition is false (works even under -O)."""
    if not condition:
        raise RuntimeError(message)


def near(s):
    """Return whether color set s is near-interval: max(s) - min(s) <= |s|."""
    return not s or max(s) - min(s) <= len(s)


@lru_cache(maxsize=None)
def spectra_windows(k, c):
    """Generate near-interval spectra of size at most k containing c."""
    out = set()
    for m in range(1, k + 1):
        for lo in range(c - m, c + 1):
            interval = frozenset(range(lo, lo + m))
            if c in interval:
                out.add(interval)
            interval = frozenset(range(lo, lo + m + 1))
            for hole in range(lo + 1, lo + m):
                s = interval - {hole}
                if c in s:
                    out.add(s)
    return tuple(sorted(out, key=lambda s: (len(s), tuple(sorted(s)))))


def spectra_subsets(k, c):
    """Generate the same spectra by testing all subsets of [c-k, c+k]."""
    return {frozenset(s) for m in range(1, k + 1)
            for s in combinations(range(c - k, c + k + 1), m)
            if c in s and max(s) - min(s) <= m}


def verify_domains():
    """Cross-check the fast window generator against brute-force subset enumeration."""
    for k, c in ((2, 0), (8, 0), (8, 1), (8, 2)):
        require(set(spectra_windows(k, c)) == spectra_subsets(k, c),
                ('Domain generator mismatch', k, c))


@lru_cache(maxsize=None)
def extensions(s):
    """List new colors p such that s union {p} is near-interval."""
    return tuple(p for p in range(min(s) - 2, max(s) + 3)
                 if p not in s and near(s | {p}))


def write_record(stream, record):
    """Write one JSON line to the certificate, if an output stream is open."""
    if stream is not None:
        stream.write(json.dumps(record, separators=(',', ':')) + '\n')


def check_lemma_2_3(stream=None):
    """Lemma 2.3: for each of the 1,020 pairs (A, B), find and verify p, q."""
    count = 0
    for a in spectra_windows(2, 0):
        for b in spectra_windows(8, 0):
            witness = next(((p, q) for p in extensions(a) for q in extensions(b)
                            if 1 <= abs(p - q) <= 2), None)
            require(witness is not None, ('Lemma 2.3 failed', sorted(a), sorted(b)))
            record = {'lemma': '2.3', 'A': sorted(a), 'B': sorted(b),
                      'witness': witness}
            verify_local_record(record)
            write_record(stream, record)
            count += 1
    require(count == 1020, 'Incorrect count in Lemma 2.3')
    return {'instances': count, 'failures': 0}


def double_witness(a, b, d):
    """Search for (u, v, p, q, r, s) in Lemma 2.4, changing at most one old color."""
    for swap_left, swap_right in ((0, 0), (1, 0), (0, 1)):
        for p in extensions(a):
            for s in extensions(b):
                u, at_x = (p, 0) if swap_left else (0, p)
                v, at_z = (s, d) if swap_right else (d, s)
                for q in (at_x - 2, at_x - 1, at_x + 1, at_x + 2):
                    for r in (at_z - 2, at_z - 1, at_z + 1, at_z + 2):
                        if len({u, v, q, r}) == 4 and near({u, v, q, r}):
                            return (u, v, at_x, q, r, at_z)
    return None


def check_lemma_2_4(stream=None):
    """Lemma 2.4: for each of the 83,232 pairs (A, B), find and verify a witness."""
    count, changes = 0, []
    for d in (1, 2):
        for a in spectra_windows(8, 0):
            for b in spectra_windows(8, d):
                witness = double_witness(a, b, d)
                require(witness is not None, ('Lemma 2.4 failed', d, sorted(a), sorted(b)))
                record = {'lemma': '2.4', 'd': d, 'A': sorted(a), 'B': sorted(b),
                          'witness': witness}
                verify_local_record(record)
                write_record(stream, record)
                if witness[0] != 0 or witness[1] != d:
                    changes.append(record)
                count += 1
    require(count == 83232, 'Incorrect count in Lemma 2.4')
    return {'instances': count, 'failures': 0,
            'instances_changing_one_old_edge': len(changes),
            'instances_preserving_both_old_edges': count - len(changes),
            'changed_instances': changes}


def check_spectrum(colors, size):
    """Directly verify that colors are distinct integers forming a near-interval set."""
    require(all(type(c) is int for c in colors), ('Non-integer color', colors))
    require(len(colors) == size and len(set(colors)) == size,
            ('Incorrect cardinality or duplicate color', colors, size))
    require(max(colors) - min(colors) + 1 - size <= 1,
            ('Spectrum is not near-interval', colors))


def verify_local_record(record):
    """Verify the final conditions of the given lemma on one certificate record."""
    lemma = record['lemma']
    if lemma == '2.3':
        a, b = record['A'], record['B']
        p, q = record['witness']
        check_spectrum(a + [p], len(a) + 1)
        check_spectrum(b + [q], len(b) + 1)
        check_spectrum([p, q], 2)
    elif lemma == '2.4':
        a, b, d = set(record['A']), set(record['B']), record['d']
        u, v, p, q, r, s = record['witness']
        check_spectrum(sorted(a - {0}) + [u, p], len(a) + 1)
        check_spectrum(sorted(b - {d}) + [v, s], len(b) + 1)
        check_spectrum([p, q], 2)
        check_spectrum([r, s], 2)
        check_spectrum([u, v, q, r], 4)
        require(int(u != 0) + int(v != d) <= 1,
                'More than one old edge changed color')
    else:
        raise RuntimeError(('Unknown lemma', lemma))


def verify_certificate(path):
    """Audit the certificate: domain, duplicates, witnesses, and total count."""
    domains = {(k, c): spectra_subsets(k, c)
               for k, c in ((2, 0), (8, 0), (8, 1), (8, 2))}
    seen = {'2.3': set(), '2.4': set()}
    expected = {
        '2.3': len(domains[2, 0]) * len(domains[8, 0]),
        '2.4': len(domains[8, 0]) * (len(domains[8, 1]) + len(domains[8, 2])),
    }
    require(expected == {'2.3': 1020, '2.4': 83232}, ('Unexpected domain size', expected))
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        header = json.loads(next(stream))
        require(header == {'format': 'outerplanar-local-certificate-v3'},
                'Invalid certificate format')
        for line in stream:
            record = json.loads(line)
            lemma = record['lemma']
            require(lemma in seen, 'Invalid lemma identifier')
            a, b = frozenset(record['A']), frozenset(record['B'])
            require(len(a) == len(record['A']) and len(b) == len(record['B']),
                    'Input spectrum contains duplicate colors')
            if lemma == '2.3':
                require(a in domains[2, 0] and b in domains[8, 0],
                        'Instance outside Lemma 2.3 domain')
                key = (a, b)
            else:
                d = record['d']
                require(type(d) is int and d in (1, 2)
                        and a in domains[8, 0] and b in domains[8, d],
                        'Instance outside Lemma 2.4 domain')
                key = (d, a, b)
            require(key not in seen[lemma], ('Duplicate instance', lemma, key))
            seen[lemma].add(key)
            verify_local_record(record)
    counts = {lemma: len(rows) for lemma, rows in seen.items()}
    require(counts == expected, ('Incomplete certificate', counts))
    return {'certificate_verified': True, 'instances': counts, 'total': sum(counts.values())}


def run_search(certificate=None):
    """Run both lemmas, write and audit the certificate, and return the report."""
    verify_domains()
    stream = gzip.open(certificate, 'wt', encoding='utf-8') if certificate else None
    try:
        write_record(stream, {'format': 'outerplanar-local-certificate-v3'})
        report = {}
        for lemma, check in (('2.3', check_lemma_2_3), ('2.4', check_lemma_2_4)):
            report[lemma] = check(stream)
            print(f'PASS: Lemma {lemma}', flush=True)
    finally:
        if stream is not None:
            stream.close()
    if certificate:
        report['certificate_audit'] = verify_certificate(certificate)
        report['certificate_sha256'] = hashlib.sha256(Path(certificate).read_bytes()).hexdigest()
    return report


def main():
    """Parse command-line arguments and run search or certificate verification."""
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--certificate', help='Generate and verify compressed JSONL certificate')
    parser.add_argument('--verify', help='Verify an existing certificate without rerunning search')
    parser.add_argument('--output', help='Save report to JSON file')
    args = parser.parse_args()
    if args.verify:
        require(not args.certificate, 'Specify either --verify or --certificate')
        report = verify_certificate(args.verify)
    else:
        report = run_search(args.certificate)
    data = json.dumps(report, ensure_ascii=False, indent=2)
    print(data)
    if args.output:
        Path(args.output).write_text(data + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()