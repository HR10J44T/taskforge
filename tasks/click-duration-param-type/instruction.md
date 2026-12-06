# Add a `click.Duration` parameter type

Add a parameter type `click.Duration` that parses compound, human-written
durations (for example `--timeout 1h30m`) into `datetime.timedelta` objects.

## Requirements

1. `click.Duration` is importable from the top-level `click` package and usable
   as `type=click.Duration()`.
2. A duration is one or more `<integer><unit>` components. Units:
   `w` (weeks), `d` (days), `h` (hours), `m` (minutes), `s` (seconds),
   `ms` (milliseconds). Units are case-insensitive and spaces between
   components are allowed (`"2d 4h"`).
3. Each unit may appear **at most once** and components must be in
   **descending order** (`1h30m` is valid; `30m1h` and `1m1m` are invalid).
4. A bare number without unit, an empty string, unknown units or any other
   text is invalid.
5. Invalid values produce a click usage error (exit code 2).
6. A `datetime.timedelta` passed directly (e.g. as `default=`) is returned unchanged.
7. The type's `name` is `"duration"`.
