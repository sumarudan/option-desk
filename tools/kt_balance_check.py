"""Minimal Kotlin sanity check: bracket balance outside strings/comments + string-template braces."""
import sys, glob, re
def check(path):
    s = open(path, encoding="utf-8").read()
    stack, i, n, line = [], 0, len(s), 1
    pairs = {')': '(', ']': '[', '}': '{'}
    errs = []
    def push(ch, ln): stack.append((ch, ln))
    while i < n:
        c = s[i]
        if c == '\n': line += 1
        if s.startswith('//', i):
            j = s.find('\n', i); i = n if j < 0 else j; continue
        if s.startswith('/*', i):
            j = s.find('*/', i); line += s[i:j].count('\n'); i = j + 2; continue
        if s.startswith('"""', i):
            j = s.find('"""', i + 3); line += s[i:j].count('\n'); i = j + 3; continue
        if c == '"':
            # string with ${...} templates
            i += 1
            while i < n and s[i] != '"':
                if s[i] == '\\': i += 2; continue
                if s.startswith('${', i):
                    depth, i = 1, i + 2
                    while i < n and depth:
                        if s[i] == '{': depth += 1
                        elif s[i] == '}': depth -= 1
                        elif s[i] == '"':   # nested string inside template
                            i += 1
                            while i < n and s[i] != '"':
                                i += 2 if s[i] == '\\' else 1
                        i += 1
                    continue
                if s[i] == '\n': errs.append(f"{path}:{line}: newline in string"); line += 1
                i += 1
            i += 1; continue
        if c == "'" and i + 2 < n:
            j = s.find("'", i + 1)
            if 0 < j - i <= 7: i = j + 1; continue
        if c in '([{': push(c, line)
        elif c in ')]}':
            if not stack or stack[-1][0] != pairs[c]:
                errs.append(f"{path}:{line}: unexpected '{c}' (open: {stack[-1] if stack else None})"); return errs
            stack.pop()
        i += 1
    if stack: errs.append(f"{path}: unclosed {stack[-3:]}")
    return errs
bad = 0
for p in sorted(glob.glob("app/src/main/java/**/*.kt", recursive=True)) + ["app/build.gradle.kts", "build.gradle.kts", "settings.gradle.kts"]:
    e = check(p)
    bad += len(e)
    print(("OK   " if not e else "FAIL ") + p)
    for x in e: print("     ", x)
sys.exit(1 if bad else 0)
