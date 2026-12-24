# From a new idea to GitHub

The way every new style takes, so that this folder is always ready.

1. **Try it somewhere else.** Experiments, films and private material never lie in this folder.
2. **Copy only what is needed** to `styles/NAME/` and follow [ADD_A_STYLE.md](ADD_A_STYLE.md). Names, numbers, fonts and photos of a real order stay out.
3. **Test it**
   ```
   python tests/test_tools.py
   python tests/test_styles.py NAME
   python tests/check_clean.py
   ```
   Look at `out/test_styles.jpg` with your own eyes.
4. **Write it down:** a line in the table of `README.md`, `python docs/make_styles.py`, a line in `CHANGELOG.md`, the new number in `.claude-plugin/plugin.json`.
5. **Publish.** One commit per style, so that a fault can be taken back without touching the others.

## The first time

- [ ] `python tests/check_clean.py` says `clean`
- [x] the real GitHub name stands in `README.md` and `README.te.md`
- [ ] one or two short examples in `examples/`: under 3 MB each, own words, no phone number, no music of others
- [ ] make the repository **private** first and install it from there on a second computer
- [ ] only then make it public, and add a release `v1.0.0`

Once something was public, others may have a copy, even if it is deleted later. So look twice before the last step.
