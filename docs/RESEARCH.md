# Primary-source design context

Reviewed 2026-12-04. These sources inform design boundaries; no external dataset/code is redistributed and no compliance/model-equivalence claim is made.

- [SciPy ttest_1samp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ttest_1samp.html): one-sided paired-excess IID t tests and finite-output checks (38).
- [QuantConnect research guide](https://www.quantconnect.com/docs/v2/writing-algorithms/key-concepts/research-guide): temporal leakage and separation of research/paper evaluation.
- [QuantConnect reconciliation](https://www.quantconnect.com/docs/v2/writing-algorithms/live-trading/reconciliation): simulation/slippage/stale-price differences; no vendor connector is bundled.
- [W3C WAI page structure](https://www.w3.org/WAI/tutorials/page-structure/) and [tables](https://www.w3.org/WAI/tutorials/tables/): semantic accessible command-centre structure (78).

Safe declarative artifacts, explicit evidence assertions, local journals and simulation-only contracts are implementation choices for this scoped release, not a new platform-wide stack mandate.
