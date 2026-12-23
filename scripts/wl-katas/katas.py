"""The wl katas: who runs what, and the caption of each step."""

REPO = "enterprise-r/wl-katas-sandbox"

CI = """name: CI
on:
  pull_request:
    types: [opened, synchronize, reopened]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
"""

SEED = {
    "README.md": "# app\n\nA tiny app, the stage for the wl katas.\n",
    "index.html": "<h1>app</h1>\n",
    ".github/workflows/ci.yml": CI,
}


def step(who, cmd, caption, files=None, rc=0, editor=None):
    return {
        "who": who,
        "cmd": cmd,
        "caption": caption,
        "files": files or {},
        "rc": rc,
        "editor": editor,
        # It waits on CI: the recorder samples the states it goes through.
        "watch": "--wait" in cmd or "--individual --apply" in cmd,
    }


def commit(who, path, text, subject, caption):
    return step(who, f'git commit -m "{subject}"', caption, files={path: text})


def alice(cmd, caption, **kw):
    return step("alice", cmd, caption, **kw)


def bob(cmd, caption, **kw):
    return step("bob", cmd, caption, **kw)


def carol(path, text, subject, caption):
    return step(
        "carol",
        f'git pull -q && git commit -qm "{subject}" && git push -q origin main',
        caption,
        files={path: text},
    )


KATAS = [
    {
        "title": "Open and join",
        "steps": [
            alice("wl branch login", "Alice opens the workline login, from origin/main."),
            commit(
                "alice",
                "login.html",
                "<form>login</form>\n",
                "Add the login page",
                "She commits. The hook ends the subject with the tag [login].",
            ),
            alice("wl push", "push publishes it and tracks origin/login."),
            bob("wl up login", "Bob joins the workline from a clean main."),
            commit(
                "bob",
                "style.css",
                "form { margin: auto; }\n",
                "Style the login form",
                "He commits on top of Alice's work.",
            ),
            bob("wl push", "A plain push: it only fast-forwards origin/login."),
            alice(
                "wl up",
                "Alice takes Bob's commit.",
            ),
        ],
    },
    {
        "title": "Propose",
        "steps": [
            alice(
                "wl pr",
                "Every move that writes runs dry first: here is the pull request.",
            ),
            alice("wl pr --apply", "It opens as a draft, its body the list of commits."),
            alice("wl checks --wait", "CI runs on the draft. checks waits for it."),
        ],
    },
    {
        "title": "Main moved",
        "steps": [
            carol(
                "README.md",
                "# app\n\nA tiny app. Run it with any static server.\n",
                "Document the setup",
                "Meanwhile Carol pushes a commit to main.",
            ),
            alice("wl status", "Alice sees login is behind origin/main."),
            alice(
                "wl up",
                "Nothing new on origin/login: up always comes before a rewrite.",
            ),
            alice("wl rebase", "The dry run lists the replay onto origin/main."),
            alice(
                "wl rebase --local --apply",
                "Applied without fetching, so it does just what the list showed.",
            ),
            alice(
                "wl push",
                "The branch was rewritten: a plain push only shows the force-push.",
            ),
            alice(
                "wl push --apply",
                "Force-pushed. Alice leads this turn; Bob will follow.",
            ),
        ],
    },
    {
        "title": "Follow the rewrite",
        "steps": [
            commit(
                "bob",
                "logout.html",
                "<a>logout</a>\n",
                "Add the logout link",
                "Bob, still on the old login, commits.",
            ),
            bob(
                "wl push",
                "Refused: origin/login was rewritten since his last up.",
                rc=1,
            ),
            bob(
                "wl rebase --onto branch --apply",
                "He follows: his commit is replayed onto Alice's rewrite, not onto main.",
            ),
            bob("wl push", "Now it is a fast-forward again."),
            alice("wl up", "Alice takes it."),
        ],
    },
    {
        "title": "Fix the past",
        "steps": [
            bob(
                "wl fixup",
                "Bob spots a bug in Alice's page. Which commit does it fix?",
                files={"login.html": '<form method="post">login</form>\n'},
                rc=1,
            ),
            bob(
                "wl fixup {sha:Add the login page}",
                "His fix becomes a fixup! of that commit.",
            ),
            bob(
                "wl amend {sha:Style the login form}",
                "He rewords his own commit with an amend!",
                editor="Style the login form for small screens",
            ),
            bob("wl push", "Both go up as plain commits."),
            alice("wl up", "Alice takes them."),
            alice("wl ready", "The dry run folds the fixups in a throwaway worktree."),
            alice(
                "wl ready --apply",
                "Folded, tagged, signed, force-pushed, and the PR is out of draft.",
            ),
        ],
    },
    {
        "title": "Land",
        "steps": [
            alice("wl checks --wait", "CI passes on the folded tip."),
            alice("wl close", "The dry run says what landing does."),
            alice(
                "wl close --apply",
                "main fast-forwards to login. The PR shows merged, the branch is gone.",
            ),
            bob("wl up", "Bob's login has landed: up takes him back to main."),
            bob("wl prune --apply", "prune deletes his leftover local login."),
        ],
    },
    {
        "title": "Abandon",
        "steps": [
            bob("wl branch dark-mode", "Bob tries an idea."),
            commit(
                "bob",
                "dark.css",
                "body { background: #000; }\n",
                "Add a dark mode",
                "He commits it.",
            ),
            bob("wl push", "And pushes it."),
            bob(
                "wl close --no-merge",
                "The theme does it already. The dry run lists the loss.",
            ),
            bob(
                "wl close --no-merge --apply",
                "Discarded, with its commits, and back to main.",
            ),
        ],
    },
    {
        "title": "Sparring",
        "steps": [
            bob("wl branch search", "Bob opens search."),
            commit(
                "bob",
                "search.html",
                '<input type="search">\n',
                "Add the search box",
                "He commits.",
            ),
            bob("wl push", "And pushes."),
            alice("wl up search", "Alice joins."),
            commit(
                "alice",
                "rank.js",
                "// rank by score\n",
                "Rank the results",
                "She commits.",
            ),
            alice("wl push", "And pushes."),
            carol(
                "CHANGELOG.md",
                "# Changes\n\n- Login\n",
                "Note the login",
                "Main moves.",
            ),
            bob("wl up", "Bob takes Alice's commit."),
            bob("wl rebase --local --apply", "He leads the replay onto main."),
            bob("wl push --apply", "And force-pushes it."),
            commit(
                "alice",
                "rank.js",
                "// rank by score, then date\n",
                "Break ties by date",
                "Alice had kept working.",
            ),
            alice("wl rebase --onto branch --apply", "She follows Bob's rewrite."),
            alice("wl push", "And pushes, a fast-forward."),
            alice("wl pr --apply", "She opens the pull request."),
            alice(
                "wl fixup {sha:Add the search box}",
                "Alice gives Bob's search box a placeholder, as a fixup of his commit.",
                files={"search.html": '<input type="search" placeholder="Search">\n'},
            ),
            alice(
                "wl ready --apply",
                "She leads the next turn: ready folds the fixup and force-pushes.",
            ),
            bob(
                "wl up --apply",
                "Bob had nothing unpushed: he follows by resetting to origin/search.",
            ),
            bob("wl checks --wait", "Checks pass."),
            bob("wl close --apply", "Bob lands it."),
            alice("wl up", "Alice is back on main, with search on it."),
        ],
    },
    {
        "title": "Green streak",
        "steps": [
            alice("wl branch profile", "Alice opens profile."),
            commit(
                "alice",
                "profile.html",
                "<h2>profile</h2>\n",
                "Add the profile page",
                "She commits the page.",
            ),
            alice("wl push", "And pushes it."),
            bob("wl up profile", "Bob joins."),
            commit(
                "bob",
                "avatar.css",
                ".avatar { border-radius: 50%; }\n",
                "Show the avatar",
                "He adds the avatar.",
            ),
            commit(
                "bob",
                "bio.js",
                "// edit the bio\n",
                "Edit the bio",
                "And the bio, in a commit of its own.",
            ),
            bob("wl push", "He pushes both."),
            bob("wl pr --apply", "And opens the pull request."),
            alice("wl up", "Alice takes Bob's commits."),
            alice(
                "wl ready --individual",
                "Three commits: the dry run lists a stop at each one.",
            ),
            alice(
                "wl ready --individual --apply",
                "The pull request stops at every commit, and CI runs on each in turn.",
            ),
            bob("wl checks --wait", "Bob watches the tip pass."),
            bob("wl close --apply", "He lands it: every commit on main has passed CI."),
            alice("wl up", "Alice is back on main, the streak with her."),
        ],
    },
]
