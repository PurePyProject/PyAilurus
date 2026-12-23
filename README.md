# PyAilurus

A pure-Python port of [pandas](https://github.com/pandas-dev/pandas), for places where C extensions are hard to run, such as ARMv6 Raspberry Pi boards.

```python
import ailurus as pd
```

> **Status: planning.** Only the package skeleton exists. No data features are implemented yet, and nothing has been released on PyPI.

- **Goal:** full compatibility with pandas' Python API (currently targeting pandas 3.1.2)
- **No NumPy:** built on [PyNumerus](https://github.com/PurePyProject/PyNumerus), and every required dependency is pure Python
- **Python:** developed on 3.15, supports 3.13 and later
- **Trade-off:** much slower than pandas. If pandas runs on your machine, use pandas.

Features that need compiled packages, such as Parquet (`pyarrow`) and HDF5 (`tables`), are out of scope.

The roadmap and design are in [PLAN.md](PLAN.md) (Korean).

## Development

Clone PyNumerus and PyAilurus side by side, because the development setup uses `../PyNumerus`.

```
uv sync
uv run pytest
```

## License

BSD-3-Clause, the same as pandas. See [LICENSE](LICENSE).

- Copyright (c) 2008-2011, AQR Capital Management, LLC, Lambda Foundry, Inc. and PyData Development Team
- Copyright (c) 2011-2026, Open source contributors.
- Copyright (c) 2026, HY Project (PPP division).

PyAilurus is part of the [Pure Python Project](https://github.com/PurePyProject). It is not affiliated with or endorsed by the pandas project.
