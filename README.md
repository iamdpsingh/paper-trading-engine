# Paper Trading Engine

Component **48** of the Global Financial Intelligence & Quantitative Trading Platform. Independent local Python library and JSON CLI, scoped v0.1.

```sh
uv sync --locked
uv run paper-trading-engine run --file examples/request.json
uv run pytest -q --cov=platform_paper --cov-fail-under=90
```

[Specification](docs/SPECIFICATION.md) · [Acceptance](docs/ACCEPTANCE.md) · [Verification](docs/TEST_REPORT.md) · [Security](SECURITY.md). Inputs/fixtures are original synthetic data. Results use local-analysis-v1 with component ID and input hash. Decimal inputs are strings/integers, never binary JSON floats. Shared context at revision `3bb0c688f876f6d905f60fc1d0fb08042bf3db56` remains in the separate private context repository. Existing parsing/CLI/private-store utilities are reused from this owner's tested components 54/42; this component's model and tests are new. No sibling is a required runtime dependency.

## Owner and license

Owned and maintained by **Dhruv Pratap Singh**. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/).

[MIT License](LICENSE). Profile links are informational attribution, not extra license terms; third-party dependencies retain their own licenses.
