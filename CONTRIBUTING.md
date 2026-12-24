# Taking part

Ideas, faults and new styles are welcome.

**Report a fault:** open an issue with the command you used, the last lines it printed, the output of `python s2m.py doctor`, and if possible one picture.

**Change something**

1. Make a branch.
2. Keep the rules below.
3. Run `python tests/test_tools.py` and `python tests/check_clean.py`. If you touched a style, also run `python tests/test_styles.py NAME` and look at the pictures. *Test on new computers* under *Actions* does the same on fresh Windows, macOS and Linux computers.
4. Open a pull request and add one picture of the result. No films in the repository.

**Rules**

- Every style must work without background. A room of its own is an extra (`--background studio`).
- Text, colours, font, size and length always come from the user, never from the code.
- No paths of your own computer: programs are found by `core/tools.py`.
- Nothing is sent to the internet.
- No personal data in examples: no phone numbers, names or addresses of real people.
- Only fonts, sounds and pictures whose licence allows it, named in `THIRD_PARTY.md`.
- The repository stays small. No rendered films, no caches, no models over 1 MB.
