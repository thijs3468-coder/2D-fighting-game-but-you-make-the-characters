# Contributing to Pixel Fighter Studio

Thanks for considering a contribution.

## Before opening a pull request

1. Create a branch for your change.
2. Keep changes focused and preserve the existing character-data format unless a migration is included.
3. Run the syntax check:

   ```bash
   python -m compileall -q .
   ```

4. Manually test the affected menu, editor, or fight mode. For input changes, test keyboard and at least one controller where possible.
5. Do not commit local virtual environments, build output, personal settings, or generated executables.

## Bug reports

Include your OS, Python version, steps to reproduce the issue, expected behavior, actual behavior, and the complete traceback when available. Remove usernames and other private information from logs before posting them.
