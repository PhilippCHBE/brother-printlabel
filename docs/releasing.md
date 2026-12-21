# Releasing

## Every release

1. `python -m pytest tests/ -q` passes, and labels printed on a real PT-P300BT from the CLI and from the GUI come out right.
2. Bump `__version__` in `src/printlabel/__init__.py` and `$scriptVersion` in `print-label.ps1`.
3. Add a `## [x.y.z] - YYYY-MM-DD` section to `CHANGELOG.md` and update `README.md` where behaviour changed.
4. Commit, push, and check the CI run.
5. Tag `vx.y.z` and push the tag. `.github/workflows/build.yml` creates the GitHub release with the Windows executable.
6. Start the `Publish to PyPI` workflow by hand.

## First public release

Done once, for 2.0.0. The code is under the MIT License; `THIRD_PARTY_NOTICES.md` explains where the rest comes from.

1. **History.** The earlier history holds code from Ircama/PT-P300BT, which has no license, and a private address.
   The public repository therefore starts from one new root commit with the tree of `public-prep`, authored with the
   noreply identity. Before pushing, check that the tree holds no private address or local path.
2. **Repository.** Create a new public repository `brother-printlabel` (not a fork) and push the root commit as
   `main`. The private repository `brother-labelprinter-cli` keeps the old history for reference.
3. **CI.** Wait for the `tests` run.
   Build the wheel, install it in a new virtual environment, and print one label from the CLI and one from the GUI.
4. **Release.** Follow steps 5 and 6 of *Every release* above with `v2.0.0`. For step 6, first add a pending trusted
   publisher on pypi.org (project `brother-printlabel`, this repository, workflow `publish.yml`, environment
   `pypi`) and create the `pypi` environment in the repository settings.
5. **Thank upstream.** Tell Ircama about the new project on Ircama/PT-P300BT#17.
