"""A short readable summary of a comparison report. The JSON has the full detail."""


# Names and versions come from the lock files and go to a terminal.
def _clean(value):
    return "".join(c if c.isprintable() else repr(c)[1:-1] for c in str(value))


def _profile(witness):
    parts = [f"extra {_clean(name)}" for name in witness["extras"]]
    parts += [f"group {_clean(name)}" for name in witness["dependency_groups"]]
    return ", ".join(parts) or "no extras or groups"


def _versions(entries):
    if not entries:
        return "absent"
    return " + ".join(_clean(entry.get("version", "unversioned")) for entry in entries)


def _package(name, before, after):
    old, new = _versions(before), _versions(after)
    if old == new:
        return f"{_clean(name)} {old}: source or artifact declarations differ"
    return f"{_clean(name)} {old} -> {new}"


def _count(number, word):
    return f"{number} {word}" + ("" if number == 1 else "s")


def render(report):
    lines = [
        report["status"],
        (
            f"explicit profiles: {report['explicit_profiles']}, "
            f"comparable: {report['comparable_profiles']}"
        ),
    ]
    for key, label in (
        ("changed_profiles", "selection differs"),
        ("applicability_changed", "lock applies on one side only"),
        ("before_ambiguity", "ambiguous before"),
        ("after_ambiguity", "ambiguous after"),
        ("before_python_incompatible", "incompatible requires-python before"),
        ("after_python_incompatible", "incompatible requires-python after"),
    ):
        region = report[key]
        if region["profiles"]:
            lines.append(
                f"{label}: {_count(region['profiles'], 'profile')}, "
                f"e.g. {_profile(region['witness'])}"
            )
    changes = report["package_changes"]
    if changes:
        lines.append(f"{_count(len(changes), 'package')} changed across profiles:")
        lines += [
            f"  {_package(item['name'], item['before'], item['after'])} "
            f"({_count(item['profiles'], 'profile')})"
            for item in changes
        ]
    default = report["default_invocation"]
    before, after = default["before"], default["after"]
    if not default["changed"] and not before["permitted"]:
        lines.append("default install: neither lock applies to this environment")
    elif not default["changed"]:
        lines.append("default install: same selection")
    else:
        lines.append("default install: differs")
        for key in ("permitted", "ambiguous", "python_incompatible"):
            if before[key] != after[key]:
                lines.append(f"  {key}: {before[key]} -> {after[key]}")
        old, new = before["selected"], after["selected"]
        lines += [
            f"  {_package(name, old.get(name, []), new.get(name, []))}"
            for name in sorted(old.keys() | new.keys())
            if old.get(name) != new.get(name)
        ]
    for side, label in ((before, "before"), (after, "after")):
        for key in ("ambiguous", "python_incompatible"):
            if side["permitted"] and side[key]:
                lines.append(f"default install is {key.replace('_', ' ')} {label}")
    return "\n".join(lines) + "\n"
