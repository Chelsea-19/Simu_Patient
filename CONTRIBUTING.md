# Contribute to Simu_Patient

Start with the offline quick check in the README. Use a separate branch and add one synthetic fixture that fails before your change.

## First contribution

Add a synthetic retry trace with a missing event.

## Verify

Run `python -m pip install .` and `python -m unittest discover -s tests -p test_portable.py` with Python 3.11. Include OS, Python version, commit and command. Open a reproduction report even if you cannot propose a fix.
