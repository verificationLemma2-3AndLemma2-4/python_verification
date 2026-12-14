# Computer-Assisted Verification for *Near-Interval Edge Coloring of Outerplanar Graphs with Maximum Degree at Most Nine*

This repository contains the verification script accompanying the paper:

> **Near-Interval Edge Coloring of Outerplanar Graphs with Maximum Degree at Most Nine**  
> Arthur Alcântara and Xu Yang (Instituto de Computação, Universidade Federal de Alagoas)

The script `outerplanar_computer_verifier.py` exhaustively verifies **Lemma 2.3** and **Lemma 2.4** of the manuscript and can optionally produce and independently audit a compressed certificate covering all normalized instances.

---

## Requirements

- **Python 3.8+** (uses only the Python standard library; no third-party packages required).

*(On Windows, use `python` instead of `python3` if `python3` is not in your `PATH`.)*

---

## What Is Verified

1. **Domain cross-check (`verify_domains`)**:  
   Confirms that the fast generator (`spectra_windows`) matches brute-force subset enumeration (`spectra_subsets`) for all four domains $(k, c) \in \{(2, 0), (8, 0), (8, 1), (8, 2)\}$, yielding $5$ spectra for $k \le 2$ and $204$ spectra for $k \le 8$.

2. **Lemma 2.3 (`check_lemma_2_3`)**:  
   Checks all $5 \times 204 = 1{,}020$ normalized pairs $(A, B)$ with $0 \in A \cap B$, $|A| \le 2$, and $|B| \le 8$. For each pair, finds colors $(p, q)$ and independently verifies all lemma conditions via `verify_local_record`.

3. **Lemma 2.4 (`check_lemma_2_4`)**:  
   Checks all $2 \times 204^2 = 83{,}232$ normalized instances $(d, A, B)$ with $d \in \{1, 2\}$, $0 \in A$, $d \in B$, and $|A|, |B| \le 8$. For each instance, finds $(u, v, p, q, r, s)$ with $u = 0$ or $v = d$ (or both) and independently verifies all lemma conditions via `verify_local_record`. Also confirms that:
   - $83{,}228$ instances admit a solution preserving both original boundary colors ($u = 0$ and $v = d$), and
   - exactly $4$ instances require replacing one of the two colors (witnesses for all four are included in the output report).

All checks use an explicit `require(...)` function rather than `assert`, so verification remains active even under `python3 -O`.

---

## How to Run

### 1. Run exhaustive verification (console output only)

```bash
python3 outerplanar_computer_verifier.py
```

### 2. Run verification, generate a certificate, audit it, and save the JSON report

```bash
python3 outerplanar_computer_verifier.py --certificate cert.jsonl.gz --output report.json
```

### 3. Independently audit an existing certificate (without rerunning the search)

```bash
python3 outerplanar_computer_verifier.py --verify cert.jsonl.gz
```

### 4. (Optional) Verify under Python optimized mode (`-O`)

```bash
python3 -O outerplanar_computer_verifier.py --certificate cert.jsonl.gz
```

---

## Expected Output

A full run typically takes a few seconds on a standard laptop or desktop and prints:

- `PASS: Lemma 2.3` — `1020` instances, `0` failures.
- `PASS: Lemma 2.4` — `83232` instances, `0` failures, `83228` instances preserving both old edges, `4` instances changing one old edge (with full witnesses listed under `changed_instances`).
- When `--certificate` or `--verify` is used:

```json
{
  "certificate_verified": true,
  "instances": {
    "2.3": 1020,
    "2.4": 83232
  },
  "total": 84252
}
```

Any failed check raises a `RuntimeError` and exits with a non-zero status code.

---

## Certificate Format (`.jsonl.gz`)

The generated certificate (`cert.jsonl.gz`) is a **gzip-compressed JSON Lines** file:

- **Line 1:** Format header `{"format":"outerplanar-local-certificate-v3"}`.
- **Lines 2–84,253:** One compact JSON object per normalized instance containing the lemma identifier (`"2.3"` or `"2.4"`), input spectra `A` and `B` (plus `d` for Lemma 2.4), and the verified `witness`.

Using `.jsonl.gz` allows line-by-line streaming verification using only Python's standard `gzip` and `json` modules while reducing the certificate size from ~7.4 MB (uncompressed) to ~280 KB.

During `--verify`, `verify_certificate` independently recomputes the full domains by brute-force subset enumeration (`spectra_subsets`), verifies that there are no missing, out-of-domain, or duplicate instances, and checks every witness directly against the lemma conditions.