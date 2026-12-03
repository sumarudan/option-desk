"""Heuristic: capitalised identifiers used in a Kotlin file that are neither imported, declared in the
same package, nested/local, nor Kotlin/java.lang built-ins. Prints suspects for manual review."""
import re, glob, collections
files = sorted(glob.glob("app/src/main/java/**/*.kt", recursive=True))
BUILTIN = set("""String Int Long Double Float Boolean Unit Any Nothing List Map Set MutableList MutableMap HashMap Pair Triple
Result Exception IllegalStateException Throwable Regex Array ByteArray CharSequence Comparable Charsets StringBuilder
Math System Character IllegalArgumentException Collection Iterable Sequence Lazy R BuildConfig Suppress OptIn Volatile
JvmStatic Deprecated Composable Override T Char Short Byte Number Enum Thread Runnable UUID""".split())
decl = collections.defaultdict(set)
src = {}
for f in files:
    s = open(f).read(); src[f] = s
    pkg = re.search(r"^package\s+([\w.]+)", s, re.M).group(1)
    for m in re.finditer(r"^(?:private |internal |public )?(?:data |sealed |enum |abstract |open )?(?:class|object|interface|fun|val|typealias)\s+(?:<[^>]+>\s*)?(?:[\w.]+\.)?([A-Za-z_]\w*)", s, re.M):
        decl[pkg].add(m.group(1))
for f in files:
    s = src[f]
    pkg = re.search(r"^package\s+([\w.]+)", s, re.M).group(1)
    imports = {m.group(1).split(".")[-1] for m in re.finditer(r"^import\s+([\w.]+)", s, re.M)}
    local = set(re.findall(r"(?:class|object|interface|enum class)\s+([A-Z]\w*)", s))
    local |= set(re.findall(r"\b([A-Z]\w*)\s*\(\s*val ", s))
    body = re.sub(r'"(?:\\.|[^"\\])*"', '""', s)
    body = re.sub(r"//.*", "", body)
    body = "\n".join(l for l in body.splitlines() if not l.startswith(("import ", "package ")))
    used = set(re.findall(r"(?<![\w.])([A-Z][A-Za-z0-9_]*)\b", body))
    same_pkg = decl[pkg]
    missing = sorted(u for u in used if u not in imports and u not in BUILTIN and u not in local and u not in same_pkg
                     and not u.isupper())
    if missing:
        print(f, "->", missing)
