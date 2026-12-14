"""One-off helper to resolve the in-progress git merge conflict markers."""

POLICIES = {
    "app/__init__.py": ["head", "head", "theirs", "drop", "head"],
    "app/controllers/alertscontroller.py": ["head"],
    "app/controllers/mapcontroller.py": ["head"],
    "app/controllers/__init__.py": ["head"],
    "app/static/css/header.css": ["head", "head"],
}

FILES = list(POLICIES)


def resolve_file(path, policy):
    with open(path, "r", newline="") as handle:
        text = handle.read()
    lines = text.split("\n")
    out = []
    i = 0
    block_idx = 0
    total = len(lines)
    while i < total:
        line = lines[i]
        if line.startswith("<<<<<<<"):
            j = i + 1
            while not lines[j].startswith("======="):
                j += 1
            k = j + 1
            while not lines[k].startswith(">>>>>>>"):
                k += 1
            head_lines = lines[i + 1 : j]
            theirs_lines = lines[j + 1 : k]
            pol = policy[block_idx] if block_idx < len(policy) else "head"
            block_idx += 1
            if pol == "head":
                out.extend(head_lines)
            elif pol == "theirs":
                out.extend(theirs_lines)
            # "drop": keep nothing
            i = k + 1
        else:
            out.append(line)
            i += 1
    return "\n".join(out)


def dedupe_alerts_decorators(path):
    with open(path, "r", newline="") as handle:
        text = handle.read()
    old = (
        "    decorators = [login_required]\r\n"
        "\r\n"
        "    decorators = [login_required]\r\n"
    )
    new = "    decorators = [login_required]\r\n"
    count = text.count(old)
    if count != 1:
        raise SystemExit("expected 1 duplicate decorators block, found %d" % count)
    text = text.replace(old, new)
    with open(path, "w", newline="") as handle:
        handle.write(text)


def main():
    for path in FILES:
        text = resolve_file(path, POLICIES[path])
        if "<<<<<<<" in text or ">>>>>>>" in text:
            raise SystemExit("conflict marker left in %s" % path)
        with open(path, "w", newline="") as handle:
            handle.write(text)
    dedupe_alerts_decorators("app/controllers/alertscontroller.py")
    print("resolved: %s" % ", ".join(FILES))


if __name__ == "__main__":
    main()
