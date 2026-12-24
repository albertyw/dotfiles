#!/usr/bin/env python3

"""
Estimates whether a day's Github contributions will exceed 20 once the local
commits are pushed.  Pushes to forks are always allowed, since Github does not
count commits to forks as contributions.

Contributions come from the graphql API, with a classic read:user token taken
from the environment or from ~/.ssh/other/github.sh.

Alternatives that do not work:

- A fine-grained token silently omits contributions to organizations that have
  not opted into fine-grained tokens, reporting 18 against a true 20.
- The REST API has no contributions endpoint, and its events feed is capped
  and carries no commit counts.
- Scraping any calendar off github.com trails the API by a couple of hours and
  buckets days in UTC rather than in the account's timezone.  No URL
  parameter, request header, or cache-busting nonce makes those pages any less
  stale, and the several grids Github serves of the same data disagree with
  each other by hours in no fixed order.
"""

from __future__ import annotations

import datetime
import json
import os
import pathlib
import re
import shlex
import subprocess
import sys
import typing
import urllib.request

GITHUB_GRAPHQL_URL = "https://api.github.com/graphql"
TOKEN_VARIABLE = "TOKEN_CLASSIC"
TOKEN_FILE = pathlib.Path.home() / ".ssh" / "other" / "github.sh"
GITHUB_URL_PATTERN = re.compile(
    r"(?:^|[@/.])github\.com[^:/]*(?::\d+)?[:/]([^/]+)/([^/]+?)(?:\.git)?/?$",
)
REPOSITORY_QUERY = """query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) { isFork defaultBranchRef { name } }
}"""
TIMEOUT_SECONDS = 10
YELLOW = "\033[33m"
RESET = "\033[0m"
CONTRIBUTIONS_QUERY = """query {
  viewer {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}"""


def report(message: str) -> None:
    """
    Prints message in yellow
    """
    print(f"{YELLOW}{message}{RESET}")


class NoTokenError(RuntimeError):
    """
    Raised when no Github token is set up on this machine
    """


class Repository(typing.NamedTuple):
    """
    What Github says about the repository being pushed to, with an empty
    default_branch when that is unknown
    """

    fork: bool
    default_branch: str


class PushedRef(typing.NamedTuple):
    """
    A ref being pushed, as the pre-push hook describes it on stdin
    """

    local_sha: str
    remote_ref: str
    remote_sha: str


def git(*args: str) -> str:
    """
    Returns the output of a git command
    """
    return subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def git_optional(*args: str) -> str:
    """
    Returns the output of a git command, or "" if it fails
    """
    result = subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def get_today() -> datetime.date:
    """
    Returns today's date in the local timezone, which is what local commit
    dates are reported in

    Github buckets calendar days in the account's own timezone rather than in
    UTC, and ignores any offset given to contributionsCollection, so these
    agree as long as this machine's timezone matches the account's.
    """
    return datetime.datetime.now().astimezone().date()


def get_token() -> str:
    """
    Returns the Github token from the environment or from the shell file that
    exports it, so that this script can be run directly without sourcing

    The file is shell rather than config, so it is read for an assignment to
    TOKEN_VARIABLE rather than executed.
    """
    token = os.environ.get(TOKEN_VARIABLE)
    if token:
        return token
    try:
        contents = TOKEN_FILE.read_text()
    except OSError as error:
        raise NoTokenError(f"Could not read {TOKEN_FILE}") from error
    for line in contents.splitlines():
        try:
            words = shlex.split(line, comments=True)
        except ValueError:
            continue
        if words and words[0] == "export":
            words = words[1:]
        if not words:
            continue
        name, separator, value = words[0].partition("=")
        if separator and name == TOKEN_VARIABLE and value:
            return value
    raise NoTokenError(f"{TOKEN_FILE} does not export {TOKEN_VARIABLE}")


def query_graphql(query: str, variables: dict[str, str] | None = None) -> typing.Any:
    """
    Returns the data of a graphql API query
    """
    token = get_token()
    body = {"query": query, "variables": variables or {}}
    request = urllib.request.Request(
        GITHUB_GRAPHQL_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except OSError as error:
        raise RuntimeError(f"Could not query {GITHUB_GRAPHQL_URL}: {error}") from error
    if "errors" in payload:
        raise RuntimeError(f"Github graphql API returned {payload['errors']}")
    return payload.get("data")


def get_remote() -> tuple[str, str]:
    """
    Returns the name and URL of the remote being pushed to, as passed by the
    pre-push hook, falling back to origin when run directly
    """
    if len(sys.argv) > 2:
        return sys.argv[1], sys.argv[2]
    return "origin", git("remote", "get-url", "--push", "origin")


def get_repository(url: str) -> Repository:
    """
    Returns whether the Github repository at url is a fork, and its default
    branch

    Repositories that cannot be looked up, such as gists, wikis, and private
    repositories that a read:user token cannot see, are treated as not forks
    so that pushes to them are still checked.
    """
    unknown = Repository(fork=False, default_branch="")
    match = GITHUB_URL_PATTERN.search(url)
    if not match:
        return unknown
    owner, name = match.groups()
    try:
        data = query_graphql(REPOSITORY_QUERY, {"owner": owner, "name": name})
        repository = data["repository"]
        branch = repository["defaultBranchRef"]
        return Repository(
            fork=bool(repository["isFork"]),
            default_branch=branch["name"] if branch else "",
        )
    except (RuntimeError, KeyError, TypeError):
        return unknown


def get_remote_contributions(today: datetime.date) -> dict[datetime.date, int]:
    """
    Returns a dict of contributions for the last year from the graphql API

    Counts here include private and organization contributions.
    """
    data = query_graphql(CONTRIBUTIONS_QUERY)
    try:
        collection = data["viewer"]["contributionsCollection"]
        weeks = collection["contributionCalendar"]["weeks"]
    except (KeyError, TypeError) as error:
        raise RuntimeError(f"Unexpected response from {GITHUB_GRAPHQL_URL}") from error
    contributions = {
        datetime.date.fromisoformat(day["date"]): day["contributionCount"]
        for week in weeks
        for day in week["contributionDays"]
    }
    # An empty or truncated calendar would otherwise read as zero contributions
    # for every day and wave a push through.  The calendar ends on the
    # account's today, which can trail this machine's by a day after travel.
    if not contributions or max(contributions) < today - datetime.timedelta(days=1):
        raise RuntimeError(f"{GITHUB_GRAPHQL_URL} returned no contributions for today")
    return contributions


def get_pushed_refs(remote: str) -> list[PushedRef]:
    """
    Returns the refs being pushed, from the pre-push hook's stdin, falling
    back to the current branch when run directly
    """
    if len(sys.argv) > 2:
        refs = []
        for line in sys.stdin.read().splitlines():
            words = line.split()
            if len(words) == 4:
                refs.append(PushedRef(words[1], words[2], words[3]))
        return refs
    branch = git("branch", "--show-current")
    if not branch:
        return []
    remote_sha = git_optional(
        "rev-parse", "--verify", "--quiet", f"refs/remotes/{remote}/{branch}",
    )
    return [PushedRef(git("rev-parse", "HEAD"), f"refs/heads/{branch}", remote_sha)]


def get_default_branches(remote: str, default_branch: str) -> set[str]:
    """
    Returns the names the remote's default branch may have

    When Github could not say, this falls back to the remote's HEAD as last
    fetched, as long as the branch it names still exists.
    """
    if default_branch:
        return {default_branch}
    prefix = f"refs/remotes/{remote}/"
    head = git_optional("symbolic-ref", "--quiet", f"{prefix}HEAD")
    exists = git_optional("rev-parse", "--verify", "--quiet", head)
    if head.startswith(prefix) and exists:
        return {head.removeprefix(prefix)}
    return {"main", "master"}


def get_credited_branches(remote: str, default_branch: str) -> set[str]:
    """
    Returns the branches that Github counts commits on: the default branch,
    and gh-pages for repositories with project sites

    Repositories are assumed to have a project site when pushing to gh-pages,
    since that is what the branch is for.
    """
    return get_default_branches(remote, default_branch) | {"gh-pages"}


def is_missing(sha: str) -> bool:
    """
    Returns whether sha is the all-zeros sha that git uses for a ref that does
    not exist, or names an object not in this repository
    """
    if not sha or set(sha) == {"0"}:
        return True
    return not git_optional("rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}")


def get_local_contributions(
    remote: str,
    default_branch: str,
) -> dict[datetime.date, int]:
    """
    Returns a dict of local commits being pushed to credited branches that
    Github will credit to this user
    """
    email = git_optional("config", "user.email").lower()
    credited_branches = get_credited_branches(remote, default_branch)
    contributions: dict[datetime.date, int] = {}
    for ref in get_pushed_refs(remote):
        branch = ref.remote_ref.removeprefix("refs/heads/")
        if is_missing(ref.local_sha) or branch not in credited_branches:
            continue
        if branch == "gh-pages":
            report("Pushing to gh-pages, which adds Github contributions")
        else:
            report(
                f"Pushing to the default branch, {branch}, "
                "which adds Github contributions",
            )
        if is_missing(ref.remote_sha):
            exclude = [f"--remotes={remote}"]
        else:
            exclude = [ref.remote_sha]
        output = git(
            "log", "--date=short-local", "--pretty=%ad %ae",
            ref.local_sha, "--not", *exclude,
        )
        for line in output.splitlines():
            date, _, author = line.partition(" ")
            if email and author.lower() != email:
                continue
            day = datetime.date.fromisoformat(date)
            contributions[day] = contributions.get(day, 0) + 1
    return contributions


def check_contributions(remote: str, repository: Repository) -> bool:
    """
    Returns whether already pushed plus planned-to-pushed contributions will
    be at most 20 per day, leaving out the local commits when pushing to a fork

    Only days that the push adds commits to can block it, so pushes that add
    no contributions go ahead on days already over 20.

    Github files commits under days in the account's timezone, so commits
    dated after the calendar's last day, which is the account's today, are
    added to that day.
    """
    fork = repository.fork
    today = get_today()
    remote_contributions = get_remote_contributions(today)
    calendar_today = max(remote_contributions)
    pushed: dict[datetime.date, int] = {}
    if not fork:
        pushed = get_local_contributions(remote, repository.default_branch)
    local_contributions: dict[datetime.date, int] = {}
    for date, local_count in pushed.items():
        day = min(date, calendar_today)
        local_contributions[day] = local_contributions.get(day, 0) + local_count
    if not local_contributions:
        local_contributions = {calendar_today: 0}
    for local_date, local_count in local_contributions.items():
        count = remote_contributions.get(local_date, 0) + local_count
        report(f"Estimated Github contributions {local_date}: {count}")
        if count > 20 and local_count:
            return False
    return True


def main() -> bool:
    """
    Returns whether the push should go ahead

    Pushes go ahead unchecked from machines with no Github token, and are
    stopped if the check fails for any other reason.
    """
    try:
        remote, url = get_remote()
        repository = get_repository(url)
        if not repository.fork:
            return check_contributions(remote, repository)
    except NoTokenError as error:
        report(f"Skipping Github contributions check: {error}")
        return True
    except (RuntimeError, subprocess.CalledProcessError) as error:
        report(f"Github contributions check failed: {error}")
        return False
    report("Pushing to a fork, which does not add Github contributions")
    try:
        check_contributions(remote, repository)
    except Exception as error:
        report(f"Could not estimate Github contributions: {error}")
    return True


if __name__ == "__main__":
    allow = main()
    if not allow:
        sys.exit(1)
