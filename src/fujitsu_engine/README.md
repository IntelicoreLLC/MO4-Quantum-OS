# Fujitsu QCE Engine (imported)

This folder is the **programmed simulation engine** from the Fujitsu Quantum
Simulator Challenge submission, merged into MO4 so the QOS ships a runnable
simulator instead of only a QASM sheet and theory papers.

It was imported **as-is** to preserve the original module layout and import
paths. The code has **not yet been audited or wired into `src/simulator/`**.

## Layout

```
src/fujitsu_engine/
├── qce_framework/        # SII, FSE, EDI, REE, REF, SMO, PERCSS equations; RCD builder; MO4 mapper
├── vqe_implementation/   # LiH + CH4 molecules, energy evaluator, 22-qubit POC
├── utilities/            # IBM Brisbane data parser, visualization, QARP adapter (stub)
├── tests/                # validate_poc.py
└── UPSTREAM_README.md    # original code-structure notes
```

## Running (unchanged from the original layout)

The modules expect to be run from `vqe_implementation/` so that `../` resolves
to this folder:

```bash
cd src/fujitsu_engine/vqe_implementation
python poc_22qubit.py
```

## Known issues to fix in the audit (do not treat as working yet)

- `utilities/ibm_data_parser.py` now falls back to the repo-relative
  `<repo>/data/raw`; confirm this resolves for your checkout.
- `utilities/qarp_adapter.py` is an unimplemented stub (Fujitsu QARP SDK).
- `vqe_implementation/molecules.py` `CH4Molecule.get_hamiltonian()` is a stub.
- Accuracy numbers across the parent project disagree (root README's single
  "success %" vs the original validation report); present baseline vs QCE
  side by side, not one headline number.

## License

Inherited from the parent repository: **Academic Research Only**.
