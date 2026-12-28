"""Self-check for apply_patch: multi-hunk patches must not duplicate regions."""
from importlib import util
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
spec = util.spec_from_file_location('build_local', REPO / 'scripts' / 'build-local.py')
mod = util.module_from_spec(spec)
spec.loader.exec_module(mod)

# Synthetic two-hunk case: hunk 2's gap (c..g) must be emitted exactly once.
source = 'a\nb\nc\nd\ne\nf\ng\nh\n'
patch = ('--- a/x\n+++ b/x\n@@ -1,2 +1,3 @@\n a\n b\n+X\n'
         '@@ -8,1 +9,2 @@\n h\n+Y\n')
out = mod.apply_patch(source, patch)
assert out == 'a\nb\nX\nc\nd\ne\nf\ng\nh\nY\n', repr(out)

# Regression for the real corruption: CMakeLists.txt.patch against the
# pinned vanilla SDK must yield 314 lines with a single add_subdirectory(src/ui).
sdk_cmake = REPO / 'rexglue-sdk' / 'CMakeLists.txt'
if sdk_cmake.exists():
    vanilla = sdk_cmake.read_text()
    patch2 = (REPO / 'src' / 'portable-sdk' / 'CMakeLists.txt.patch').read_text()
    out2 = mod.apply_patch(vanilla, patch2)
    assert out2.count('add_subdirectory(src/ui)') == 1, 'duplicated tail region'
    assert len(out2.splitlines()) == 314, len(out2.splitlines())

print('apply_patch self-test OK')
