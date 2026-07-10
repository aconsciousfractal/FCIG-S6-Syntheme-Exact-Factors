# Reproduce

## Environment

- Python 3.10 or newer; standard library only.
- A LaTeX installation with `pdflatex` and `bibtex` for the paper.

## Replay

From the repository root:

```text
python scripts/replay_exact_factors.py
```

The command rewrites `artifacts/replay_result.json` deterministically.  A
passing run reports `validation=40/40`, seven solutions in 1253 nodes, and
105 factors in two orbits.  The result serializes all seven independently
found 48-word translator sets under `classification.independent_search`.


## Manifest

On Linux or macOS:

```text
sha256sum -c MANIFEST_SHA256.txt
```

On PowerShell:

```text
$ok = $true
Get-Content MANIFEST_SHA256.txt | ForEach-Object {
  $parts = $_ -split '  ', 2
  $got = (Get-FileHash -Algorithm SHA256 -LiteralPath $parts[1]).Hash.ToLowerInvariant()
  if ($got -ne $parts[0]) { $ok = $false; Write-Output "FAIL $($parts[1])" }
}
if ($ok) { Write-Output 'PASS' } else { Write-Output 'FAIL' }
```

## Paper

From `paper/`:

```text
pdflatex -jobname=A_Syntheme_Transversal_and_Exact_Left_Factor_Orbits_in_S6 -interaction=nonstopmode -halt-on-error main.tex
bibtex A_Syntheme_Transversal_and_Exact_Left_Factor_Orbits_in_S6
pdflatex -jobname=A_Syntheme_Transversal_and_Exact_Left_Factor_Orbits_in_S6 -interaction=nonstopmode -halt-on-error main.tex
pdflatex -jobname=A_Syntheme_Transversal_and_Exact_Left_Factor_Orbits_in_S6 -interaction=nonstopmode -halt-on-error main.tex
pdflatex -jobname=A_Syntheme_Transversal_and_Exact_Left_Factor_Orbits_in_S6 -interaction=nonstopmode -halt-on-error main.tex
```

The convenience PDF is excluded from `MANIFEST_SHA256.txt`; TeX distributions
can differ in font/package bytes.  The LaTeX source and deterministic JSON
artifacts are pinned there, while `RELEASE_SHA256.txt` pins the exact PDF
binary distributed with version `v1.0.0`.
