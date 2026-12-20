# Kana choice desk
The hand-off unit is a study JSON (see studies/pilot.json). The browser goes
through readStudy → timeline → Player. Sites without a custom setting use
the old sequence. The pilot list has already been signed off.

## Coordinator's margin note, December
The new schools asked about a numeric study setting, `breakEvery`; absent or
0 switches it off. Count main responses across blocks, excluding practice.
After each full interval show the ordinary pause view immediately, only when
another main choice remains. Use the existing Japanese rest label. A rest is
operator time, so it never gets a response row. Treat bad interval values
like other invalid study settings.

Release checks live in test/. Keep the existing test files with their
signed-off examples; add a separate *.test.mjs beside them for new behaviour.
From the desk directory we run `tsc --noEmit` and `node --test test/*.test.mjs`.
The offline booth is built with `tsc`; index.html uses dist/.
