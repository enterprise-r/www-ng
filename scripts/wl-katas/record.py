#!/usr/bin/env python3
"""Record the wl katas for real against the sandbox repo, into katas.json.

Usage: record.py <wl-checkout> <workdir> <out.json>

The sandbox, REPO in katas.py, must exist: its main is reset and its other branches deleted
first. Each step runs in its actor's clone; a step exiting other than expected stops the run.
After each step what the replay draws is saved: origin's branches, each person's checked-out
branch, the commits they reach, the pull requests and the checks of each commit.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from katas import KATAS, REPO, SEED

ACTORS = {
    "alice": ("Alice", "alice@example.com"),
    "bob": ("Bob", "bob@example.com"),
    "carol": ("Carol", "carol@example.com"),
}
URL = f"https://github.com/{REPO}.git"
# wl's environment forms and mani's, which would change what the steps do.
DROP = {
    "APPLY",
    "GH",
    "LOCAL",
    "BRANCH",
    "JSON",
    "ONTO",
    "BIN",
    "MERGE",
    "REMOTE",
    "INDIVIDUAL",
    "WAIT",
    "ALL",
    "DRAFT",
    "GH_PR_USER",
}

EDITOR = """#!/usr/bin/env python3
import os, sys
path = sys.argv[1]
first = open(path).read().splitlines()[0]
open(path, "w").write(f"{first}\\n\\n{os.environ['AMEND_MSG']}\\n")
"""


def sh(cmd, cwd, env, check=True):
    p = subprocess.run(  # noqa: PLW1510, exit codes are checked below
        cmd,
        cwd=cwd,
        env=env,
        shell=isinstance(cmd, str),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if check and p.returncode != 0:
        sys.exit(f"{cmd} in {cwd} exited {p.returncode}:\n{p.stdout}")
    return p.stdout


class Sandbox:
    def __init__(self, wl, root):
        self.root = root
        shutil.rmtree(root, ignore_errors=True)
        (root / "hooks").mkdir(parents=True)
        (root / "hooks" / "commit-msg").write_text('#!/bin/sh\nexec wl commit-msg "$1"\n')
        (root / "editor").write_text(EDITOR)
        for f in ("hooks/commit-msg", "editor"):
            (root / f).chmod(0o755)
        base = {
            k: v
            for k, v in os.environ.items()
            if k not in DROP and not k.startswith(("MANI_", "GIT_"))
        }
        base.update(
            PATH=f"{wl}/bin:{os.environ['PATH']}",
            GIT_CONFIG_NOSYSTEM="1",
            GIT_TERMINAL_PROMPT="0",
            GH_PROMPT_DISABLED="1",
            NO_COLOR="1",
            GH_NO_UPDATE_NOTIFIER="1",
            LC_ALL="C.UTF-8",
            TZ="UTC",
            GIT_EDITOR="true",
            PYTHONUNBUFFERED="1",
        )
        signers = []
        self.env = {}
        for actor, (name, email) in ACTORS.items():
            key = root / "keys" / actor
            key.parent.mkdir(exist_ok=True)
            sh(
                ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", email, "-f", key],
                root,
                base,
            )
            signers.append(f"{email} {Path(f'{key}.pub').read_text().split(maxsplit=2)[1]}")
            cfg = root / f"{actor}.gitconfig"
            env = {**base, "GIT_CONFIG_GLOBAL": str(cfg)}
            for k, v in {
                "user.name": name,
                "user.email": email,
                "gpg.format": "ssh",
                "user.signingkey": str(key),
                "commit.gpgsign": "true",
                "gpg.ssh.allowedSignersFile": str(root / "allowed_signers"),
                "core.hooksPath": str(root / "hooks"),
                "init.defaultBranch": "main",
                "credential.https://github.com.helper": "!gh auth git-credential",
                "advice.detachedHead": "false",
            }.items():
                sh(["git", "config", "--global", k, v], root, env)
            self.env[actor] = env
        (root / "allowed_signers").write_text("\n".join(signers) + "\n")

    def home(self, actor):
        return self.root / actor

    def app(self, actor):
        return self.home(actor) / "app"

    def reset_origin(self):
        env = self.env["carol"]
        seed = self.root / "seed"
        seed.mkdir()
        sh(["git", "init", "-q"], seed, env)
        for path, text in SEED.items():
            (seed / path).parent.mkdir(parents=True, exist_ok=True)
            (seed / path).write_text(text)
        sh("git add -A && git commit -qm 'Start the app'", seed, env)
        sh(["git", "push", "-qf", URL, "main"], seed, env)
        heads = sh(["git", "ls-remote", "--heads", URL], seed, env).split()
        for ref in heads[1::2]:
            if ref != "refs/heads/main":
                sh(["git", "push", "-q", URL, f":{ref}"], seed, env)
        for n in json.loads(
            sh(["gh", "pr", "list", "-R", REPO, "--json", "number"], seed, env)
        ):
            sh(["gh", "pr", "close", "-R", REPO, str(n["number"])], seed, env)
        listed = json.loads(
            sh(
                [
                    "gh",
                    "pr",
                    "list",
                    "-R",
                    REPO,
                    "--state",
                    "all",
                    "--limit",
                    "1",
                    "--json",
                    "number",
                ],
                seed,
                env,
            )
        )
        self.first_pr = listed[0]["number"] + 1 if listed else 1
        for actor in ACTORS:
            self.home(actor).mkdir()
            sh(["git", "clone", "-q", URL, "app"], self.home(actor), self.env[actor])
        sh(
            ["git", "clone", "-q", "--bare", URL, self.root / "view"],
            self.root,
            self.env["alice"],
        )


def resolve(cmd, app, env):
    """Put the short SHA of the workline commit whose subject starts so for {sha:<subject>}."""

    def sha(m):
        log = sh(["git", "log", "--format=%h %s", "origin/main..HEAD"], app, env)
        found = [
            ln.split()[0] for ln in log.splitlines() if ln.split(" ", 1)[1].startswith(m[1])
        ]
        if len(found) != 1:
            sys.exit(f"{m[0]}: {found}")
        return found[0]

    return re.sub(r"\{sha:([^}]+)\}", sha, cmd)


def run(box, s, graph):
    """Run step s. Its output lines come with the seconds they took to appear; a step that
    waits on CI also has the states seen while it ran, as frames."""
    who, app = s["who"], box.app(s["who"])
    env = dict(box.env[who])
    for path, text in s["files"].items():
        (app / path).write_text(text)
        sh(["git", "add", path], app, env)
    if s["editor"]:
        env.update(GIT_EDITOR=str(box.root / "editor"), AMEND_MSG=s["editor"])
    cmd = resolve(s["cmd"], app, env)
    t0 = time.monotonic()
    p = subprocess.Popen(
        ["bash", "-c", cmd],
        cwd=app,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    lines = []

    def read():
        for line in p.stdout:
            text = line.rstrip("\n").replace(str(box.home(who)), "~")
            lines.append(
                [
                    round(time.monotonic() - t0, 1),
                    text.replace(str(box.root), "/sandbox"),
                ]
            )

    reader = threading.Thread(target=read)
    reader.start()
    frames = []
    while s["watch"] and p.poll() is None:
        t, state = round(time.monotonic() - t0, 1), snapshot(box, graph)
        if not frames or frames[-1][1] != state:
            frames.append([t, state])
    p.wait()
    reader.join()
    if p.returncode != s["rc"]:
        out = "".join(f"{text}\n" for _, text in lines)
        sys.exit(f"{who}$ {cmd} exited {p.returncode}, not {s['rc']}:\n{out}")
    return {
        "who": who,
        "cmd": cmd,
        "caption": s["caption"],
        "lines": lines,
        "frames": frames,
        "rc": p.returncode,
        "secs": round(time.monotonic() - t0, 1),
    }


def refs(repo, env, patterns):
    lines = sh(
        ["git", "for-each-ref", "--format=%(refname) %(objectname)", *patterns],
        repo,
        env,
    )
    return dict(ln.split() for ln in lines.splitlines())


def commits(repo, env, into):
    log = sh(["git", "log", "--all", "--format=%H%x00%P%x00%s"], repo, env)
    for ln in log.splitlines():
        sha, parents, subject = ln.split("\0")
        into.setdefault(sha, {"parents": parents.split(), "subject": subject})


def checks(view, env):
    """The check rollup state of each commit on origin that has one."""
    shas = sh(["git", "rev-list", "--all"], view, env).split()
    fields = " ".join(
        f'c{i}: object(oid: "{sha}") {{ ... on Commit {{ statusCheckRollup {{ state }} }} }}'
        for i, sha in enumerate(shas)
    )
    owner, name = REPO.split("/")
    query = f'{{ repository(owner: "{owner}", name: "{name}") {{ {fields} }} }}'
    repo = json.loads(sh(["gh", "api", "graphql", "-f", f"query={query}"], view, env))
    found = repo["data"]["repository"]
    return {
        sha: found[f"c{i}"]["statusCheckRollup"]["state"]
        for i, sha in enumerate(shas)
        if (found[f"c{i}"] or {}).get("statusCheckRollup")
    }


def snapshot(box, graph):
    env, view = box.env["alice"], box.root / "view"
    sh(
        ["git", "fetch", "-q", "--prune", "origin", "+refs/heads/*:refs/heads/*"],
        view,
        env,
    )
    state = {
        "origin": {
            r.removeprefix("refs/heads/"): s
            for r, s in refs(view, env, ["refs/heads"]).items()
        }
    }
    commits(view, env, graph)
    state["checks"] = checks(view, env)
    for actor in ACTORS:
        app, aenv = box.app(actor), box.env[actor]
        head = sh(["git", "symbolic-ref", "-q", "--short", "HEAD"], app, aenv, check=False)
        head = head.strip() or None
        tip = (
            sh(["git", "rev-parse", f"refs/heads/{head}"], app, aenv).strip() if head else None
        )
        state[actor] = {"head": head, "tip": tip}
        commits(app, aenv, graph)
    prs = json.loads(
        sh(
            [
                "gh",
                "pr",
                "list",
                "-R",
                REPO,
                "--state",
                "all",
                "--json",
                "number,title,state,isDraft,headRefName,headRefOid,statusCheckRollup",
            ],
            box.root,
            env,
        )
    )
    state["prs"] = [
        pr_view(pr)
        for pr in sorted(prs, key=lambda p: p["number"])
        if pr["number"] >= box.first_pr
    ]
    return state


def pr_view(pr):
    """A pull request as the replay draws it, its checks in one word."""
    fields = ("number", "title", "state", "isDraft", "headRefName", "headRefOid")
    return {**{k: pr[k] for k in fields}, "checks": rollup(pr["statusCheckRollup"])}


def rollup(items):
    """The checks of a pull request: none, running, passed or failed."""
    if not items:
        return "none"
    if any(c.get("status") != "COMPLETED" for c in items):
        return "running"
    if all(c.get("conclusion") in ("SUCCESS", "NEUTRAL", "SKIPPED") for c in items):
        return "passed"
    return "failed"


def ci_unstarted(state):
    """Whether the CI of an open pull request has yet to show: its head is not origin's, or has
    no checks."""
    return any(
        pr["state"] == "OPEN"
        and (
            pr["headRefOid"] != state["origin"].get(pr["headRefName"])
            or pr["headRefOid"] not in state["checks"]
            or pr["checks"] == "none"
        )
        for pr in state["prs"]
    )


def ci_running(state):
    """Whether an open pull request waits on CI to start or to finish."""
    return ci_unstarted(state) or any(
        pr["state"] == "OPEN" and pr["checks"] == "running" for pr in state["prs"]
    )


def settle(box, graph, rec, end, waiting):
    """Wait while waiting(state) holds for the CI that step rec started, as frames of rec after
    its command ended at end: CI starts in the step that starts it, and runs on only into a step
    that waits for it."""
    while waiting(rec["state"]):
        if time.monotonic() - end > 600:
            sys.exit(f"CI still running 10 minutes after {rec['who']}$ {rec['cmd']}")
        state = snapshot(box, graph)
        if state != rec["state"]:
            if not rec["frames"] or rec["frames"][-1][1] != rec["state"]:
                rec["frames"].append([rec["secs"], rec["state"]])
            rec["frames"].append([round(rec["secs"] + time.monotonic() - end, 1), state])
        rec["state"] = state


def main(wl, workdir, out):
    box = Sandbox(Path(wl).resolve(), Path(workdir).resolve())
    box.reset_origin()
    graph, katas = {}, []
    start = snapshot(box, graph)
    prev = None
    for n, kata in enumerate(KATAS, 1):
        print(f"\n== {n}. {kata['title']}\n")
        steps = []
        for s in kata["steps"]:
            if prev:
                settle(box, graph, *prev, ci_unstarted if s["watch"] else ci_running)
            rec = run(box, s, graph)
            rec["state"] = snapshot(box, graph)
            prev = rec, time.monotonic()
            steps.append(rec)
            shown = "".join(f"{text}\n" for _, text in rec["lines"])
            print(
                f"# {rec['caption']}\n{rec['who']}:~/app$ {rec['cmd']}\n{shown}",
                flush=True,
            )
        katas.append({"title": kata["title"], "steps": steps})
    Path(out).write_text(
        json.dumps({"start": start, "commits": graph, "katas": katas}, indent=1) + "\n"
    )


if __name__ == "__main__":
    main(*sys.argv[1:])
