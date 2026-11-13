# Git (`yuio.git`)

## `yuio.git.Repo` — repository interactions

```python
repo = yuio.git.Repo(path, env=None)  # `path` positional-only; may raise GitError
```

Construction runs `git --version` (raises `GitUnavailableError` if git isn't found)
and `git rev-parse --is-inside-work-tree` (raises `NotARepositoryError` if `path`
isn't inside a repo).

- `.path` — the path passed to the constructor (plain property).
- `.root` — cached toplevel dir (`cached_property`, resolved via `rev-parse
  --show-toplevel`).
- `.git_dir` — cached path to `.git` (`cached_property`).
- `.git(*args, capture_io=True)` — runs `git <args>` in this repo (`cwd`/`env` from
  the `Repo`); **returns `yuio.exec.ExecResult[bytes]`, not bytes** (`text` is
  fixed `False`) — decode explicitly:

  ```python
  head = repo.git("rev-parse", "HEAD").stdout.decode().strip()
  ```

  Wraps `yuio.exec.ExecError` as `GitExecError(returncode, cmd, output, stderr)`
  and `FileNotFoundError` as `GitUnavailableError`.
- `.status(include_ignored=False, include_submodules=True) -> Status`.
- `.print_status()` — runs `git status` with `capture_io=False` (shows it to the
  user directly; nothing returned).
- `.log(*refs, max_entries=None) -> list[Commit]`.
- `.trailers(*refs, max_entries=None) -> list[CommitTrailers]` — `max_entries`
  limits how many **commits** are scanned, not how many trailers are returned.
- `.show(ref, /) -> Commit | None` — `ref` positional-only; returns `None` (does
  not raise) if the ref doesn't resolve; on success sets `commit.orig_ref = ref`.
- `.tags()` / `.branches()` / `.remotes()` — `list[str]`, short names (no
  `refs/tags`/`refs/heads`/`refs/remotes` prefix), lexicographically sorted.

```python
for commit in repo.log("main..HEAD", max_entries=20):
    print(commit.short_hash, commit.title)
```

### Git error hierarchy

- `GitError(Exception)` — base for everything below.
- `GitExecError(GitError, yuio.exec.ExecError)` — non-zero git exit; also a
  `subprocess.CalledProcessError`, so `.returncode`/`.cmd`/`.output`(`.stdout`)/
  `.stderr` are available.
- `GitUnavailableError(GitError, FileNotFoundError)` — git executable not found.
- `NotARepositoryError(GitError, FileNotFoundError)` — path isn't a git repo.

Catching `yuio.git.GitError` covers all four.

## Git status & commit types

`Status` (`kw_only`, `slots`) fields: `commit: str | None` (no default; `None` for
an orphan branch with no commits yet), `branch=None`, `upstream=None`,
`ahead=None`, `behind=None`, `changes: list[PathStatus] = field(default_factory=list)`,
plus `cherry_pick_head`/`merge_head`/`rebase_head`/`revert_head`/`bisect_start`
(each `str | None`, non-`None` while that operation is in progress).

**There is no `ongoing_operation` field.** Use the methods instead:

```python
op = status.get_ongoing_operation()
# Literal["cherry_pick", "merge", "rebase", "revert", "bisect"] | None
if status.has_ongoing_operation():
    ...
```

Also: `has_staged_changes()`/`get_staged_changes()` (checks each `FileStatus.staged`)
and `has_unstaged_changes()`/`get_unstaged_changes()` (checks `.tree`, and includes
any `UnmergedFileStatus`).
The `has_*` methods return `bool`; `get_staged_changes()`/`get_unstaged_changes()`
return `Iterator[PathStatus]` (not a list) — wrap in `list(...)` to index it, take
`len()`, or iterate more than once.

`Modification` enum (one char each, mirrors `git status --porcelain=v2` codes):
`UNMODIFIED="."`, `MODIFIED="M"`, `SUBMODULE_MODIFIED="m"`, `TYPE_CHANGED="T"`,
`ADDED="A"`, `DELETED="D"`, `RENAMED="R"`, `COPIED="C"`, `UPDATED="U"`,
`UNTRACKED="?"`, `IGNORED="!"`.

`Status.changes` is `list[PathStatus]`; the concrete subtypes:

```
PathStatus(path)
├── FileStatus(path_from, staged, tree)
│   └── SubmoduleStatus(commit_changed, has_tracked_changes, has_untracked_changes)
└── UnmergedFileStatus(us, them)
    └── UnmergedSubmoduleStatus(commit_changed, has_tracked_changes, has_untracked_changes)
```

(all `kw_only, slots` dataclasses; check `isinstance` to narrow.)

`Commit` (`kw_only`, `slots`): `hash`, `tags: list[str]`, `author`, `author_email`,
`author_datetime: datetime`, `committer`, `committer_email`,
`committer_datetime: datetime`, `title`, `body`, `orig_ref: str | None = None`.
`.short_hash` (property, first 7 chars); `__str__` returns `orig_ref` if set, else
`short_hash`.

`CommitTrailers` (`kw_only`, `slots`): `hash: str`, `trailers: list[tuple[str, str]]`.

## Git ref parsers & completion (`yuio.git`)

`Ref`, `Tag`, `Branch`, `Remote` are `NewType`s over `str` — annotate a param/field
with one to opt into the matching parser via type-hint conversion, no `Annotated`
needed:

```python
def checkout(ref: yuio.git.Ref): ...   # -> RefParser(), with completion wired in
```

`RefParser`/`TagParser`/`BranchParser`/`RemoteParser` are `yuio.parse.Str`
subclasses that only change the CLI placeholder (`<ref>`/`<tag>`/`<branch>`/
`<remote>`) and attach a `RefCompleter` — **they do not validate that the ref
exists**, just accept any string. For validated refs, use `CommitParser`:

```python
CommitParser(*, repo: Repo) -> yuio.parse.Parser[Commit]
```

**Keyword-only factory** — `CommitParser(repo)` raises `TypeError`. Looks the value
up via `repo.show(value)` and raises `yuio.parse.ParsingError` if it doesn't
resolve; on success yields a `Commit`.

Because it needs a live `Repo`, it fits where the repo is already open — pass it
to `ask(parser=...)`, or build the `Annotated` alias at that point:

```python
import typing
yuio.io.ask("Which commit?", parser=yuio.git.CommitParser(repo=repo))
commit: typing.Annotated[yuio.git.Commit, yuio.git.CommitParser(repo=repo)]
```

For a CLI argument, annotate with `yuio.git.Ref` and resolve the string with
`repo.show()` inside the command — the repo isn't known when the CLI parser is
built.

`RefCompleter(repo: Repo | None, modes: set[RefCompleterMode] | None = None)` —
`repo=None` lazily tries the current directory as a repo, failing silently if it
isn't one. Default `modes` is **`{BRANCH, TAG, HEAD}`** — `REMOTE` is *not*
included by default, pass it explicitly:

```python
completer = yuio.git.RefCompleter(repo, modes={
    yuio.git.RefCompleterMode.BRANCH,
    yuio.git.RefCompleterMode.REMOTE,
})
```

`RefCompleterMode` members: `BRANCH="b"`, `REMOTE="r"`, `TAG="t"`, `HEAD="h"`
(`HEAD` completes literal `HEAD`/`ORIG_HEAD`, gated on those files existing in
`.git`).

## Gotchas

- **Test `yuio.git` against real throwaway repos** built via subprocess fixtures,
  not `Repo` mocks — `Status` is parsed straight out of `git status
  --porcelain=v2`, so a mock only proves your hand-written porcelain matches your
  expectations, not that real git produces it.

## See also

- `yuio.exec.exec`, the `Handler` contract, `ExecResult`/`ExecError` (what `.git()`
  runs through and wraps) — exec.md.
- `LogTask`, `task.channel` (rolling log pane fed by `stdout=`/`stderr=`), and
  `SuspendOutput` — io-tasks.md.
- Attaching `RefCompleter` to a flag, or wiring `--completions` in general —
  app-cli.md, Completions section.
