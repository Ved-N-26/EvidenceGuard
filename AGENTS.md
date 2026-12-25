# EvidenceGuard development rules

- Follow PLANS.md in order. Stop at the authorized phase. Keep the frontend gated on engine and API validation.
- Keep user images read-only. Use generated fixtures and pytest temporary directories. Keep datasets and generated outputs out of Git.
- Support Windows 11, CPU only, Intel i5 and 16 GB RAM. Avoid network dependencies at runtime. Add libraries only when a module needs them.
- Use typed Python interfaces. Keep baselines independent of experimental policies. Decode real streams and measure all stored bytes.
- Run `.\.venv\Scripts\python.exe -m pytest -q` after every module. Record actual outcomes and update the phase checklist, assumptions and limitations.
- Never fabricate data or citations. Label inferred masks separately from annotations. Report unmet constraints and avoid novelty or patentability claims.
