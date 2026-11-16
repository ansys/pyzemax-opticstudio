# Contribute

Overall guidance on contributing to a PyAnsys library appears in the
[Contributing] topic in the *PyAnsys developer's guide*. Ensure that you
are thoroughly familiar with this guide before attempting to contribute to
PyZemax.

The following contribution information is specific to PyZemax.

[Contributing]: https://dev.docs.pyansys.com/how-to/contributing.html

<!-- Begin content specific to your library here. -->

## Physical optics propagation typing

The POP analysis and sequential helper overloads are generated into
`analyses/pop.pyi` and `analyses/ops/seq.pyi`. These stubs preserve each module's
complete declaration surface while keeping the beam/fiber combinations out of
the runtime modules.

After changing POP signatures or the beam/fiber parameter tables, regenerate
and check the stubs from the repository root:

```powershell
python scripts\generate_pop_stubs.py
python scripts\generate_pop_stubs.py --check
```

The development extra supplies the generator's pinned formatters. Run
`pytest tests\test_pop_typing.py tests\seq\analyses\test_pop.py` to check the
generated signatures, valid and invalid typed calls, and runtime conversions.
