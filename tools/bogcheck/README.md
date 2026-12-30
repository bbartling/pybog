# BogCheck

Headless archive decode for `.bog` files under a licensed Niagara 4 install.

- `src/bogcheck/BogCheck.java` decodes each archive with `javax.baja.io.ValueDocDecoder`, counts components and links, and reports unknown types, unresolved links, and missing or incompatible slots. Wire-sheet text notes (`b:WsTextBlock`) are counted as `notes=`; an empty note, a `wsAnnotation` that is not four integers (`x,y,width,height`), or a component in the same folder whose anchor lies inside a note's rectangle (`NOTE_OVERLAP`) fails the archive.
- `src/bogcheck/Launch.java` sits on the boot classpath, finds the Niagara module class loader after `nre` boots, and loads BogCheck from its jar.
- `build.ps1` compiles both against `modules/baja.jar` (Java 8 target).
- `run.ps1` runs BogCheck under `nre` with a policy that only allows read access to the target. It exits 0 when every archive decodes, 1 on any FAIL, 2 on timeout and 3 when no SUMMARY line was written.

Output: one `PASS`/`FAIL` line per archive followed by `sha256=<digest>`, a `RUNTIME baja=<version> java=<version>` line, and a final `SUMMARY files=N passed=N failed=N`.

This checks that an archive decodes in the real runtime. It does not start a station, run logic, or say anything about timing; see [https://bbartling.github.io/pybog/build-verification.html](../../https://bbartling.github.io/pybog/build-verification.html).
