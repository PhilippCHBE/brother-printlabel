# Releasing

## Every release

1. `python -m pytest tests/ -q` passes, and labels printed on a real PT-P300BT from the CLI and from the GUI come out right.
   For the Windows installer, start the `Release executable` workflow by hand, install the
   `printlabel-setup-x.y.z.exe` from the run's artifact and print a label from the installed window. Uninstall it
   once under *Settings → Apps* with the window open: it must ask to close the window and leave no files behind.
   On Linux, run `./setup.sh`, start the window from the applications menu and run `uninstall.sh`; the menu entry
   must be gone.
2. Bump `__version__` in `src/printlabel/__init__.py` and `$scriptVersion` in `print-label.ps1`.
3. Add a `## [x.y.z] - YYYY-MM-DD` section to `CHANGELOG.md` and update `README.md` and `README.de.md` where behaviour
   changed.
4. Commit, push, and check the CI run. The workflows name every action by commit, so they get no updates by themselves:
   now and then look for newer versions and change the commit and the version comment, then start `build.yml` by hand.
5. Tag `vx.y.z` and push the tag. `.github/workflows/build.yml` creates the GitHub release with the Windows executable and the installer.

PyPI is optional and not in use (decided on 2026-12-27): the README installs with `pipx` from GitHub. To start with it,
add a pending trusted publisher on pypi.org (project `brother-printlabel`, this repository, workflow `publish.yml`,
environment `pypi`), create the `pypi` environment in the repository settings, start the `Publish to PyPI` workflow by
hand after a release, and change the `pipx` command in both READMEs.

## First public release

Done once, for 2.0.0. The code is under the EUPL-1.2; `THIRD_PARTY_NOTICES.md` explains where the rest comes from
and `docs/provenance.md` how the code was checked for remains of Ircama/PT-P300BT.

1. **History** (done 2026-12-21). The earlier history holds code from Ircama/PT-P300BT, which had no license then, and a
   private address. The public repository starts from one new root commit with the tree of `public-prep`, authored
   with the noreply identity. Before every push, check that the tree holds no private address or local path, and
   never push a branch or tag of the earlier history to it.
2. **Repository** (done 2026-12-21). `brother-printlabel` (not a fork) holds that root commit as `main`.
3. **Checks** (done 2026-12-21). The `tests` run passed; the wheel was built and installed in a new virtual
   environment; labels were printed from the CLI and the GUI.
4. **License clearance** (done 2026-12-24). The rewrite was not clean-room. Ircama was asked on 2026-12-21 for a
   license or an OK on [Ircama/PT-P300BT#17](https://github.com/Ircama/PT-P300BT/issues/17), put that project under
   the EUPL-1.2 on 2026-12-24 and allowed reuse under its terms. This project changed from the MIT License to the
   EUPL-1.2 in answer.
5. **Publish.** Replace `Unreleased` in `CHANGELOG.md` with the date. Follow step 4 of *Every release* above,
   make the repository public, then follow step 5 with `v2.0.0` on the same day, because the README names the releases
   page. Afterwards check that the `pipx` command in the README works, that the screenshots in
   `README.md` load (they are linked by absolute address and fail while the repository is private) and that the CodeQL workflow passes.
