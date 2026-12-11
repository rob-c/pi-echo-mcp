---
title: "Pushing from a Pi session: busybox git cannot authenticate"
kind: "gotcha"
summary: "The managed git applet has no credential callback, so `git push` fails with 'remote authentication required'; push with the system git and gh as the credential helper."
tags: [git, gh, busybox, push]
---

Pi puts the packaged busybox `git` first on `PATH`. It handles `init`, `add`,
`commit`, `ls-files`, `rev-parse`, and `log` fine, so a repo can be created and
committed entirely with it. It cannot push to GitHub.

## What fails

```text
$ git push -u origin main
git: push: remote authentication required but no callback set
```

`gh auth setup-git` fails for the same reason — it shells out to busybox git:

```text
failed to set up git credential helper: failed to run git: git: '--replace-all' is not supported by busybox git (use system git)
```

`gh repo create --source=. --push` also reports `current directory is not a git
repository` against a repo busybox git created and can otherwise read.

## What works

Create the remote with plain `gh repo create` (no `--source`), add the remote, then
push with the system git and gh supplying credentials:

```bash
git remote add origin https://github.com/<owner>/<repo>.git
/usr/bin/git -c credential.helper='!gh auth git-credential' push -u origin main
```

Cloning the same way avoids a second credential prompt:

```bash
/usr/bin/git -c credential.helper='!gh auth git-credential' clone https://github.com/<owner>/<repo>.git
```

The token is never written into `.git/config`, so no secret ends up in the repo.
