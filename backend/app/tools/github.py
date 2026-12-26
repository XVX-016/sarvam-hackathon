"""GitHub repository and issue tools.

Demo mode stores repositories and issues in memory. Live mode uses a
GitHub personal access token from GITHUB_TOKEN.
"""
import os
from app.tools import mock_store


def _demo():
    return os.environ.get("DEMO_MODE", "true").lower() == "true"


def _token():
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("GitHub token not configured; set DEMO_MODE=true or GITHUB_TOKEN")
    return token


def create_repo(name, description="", private=False):
    if not name or not str(name).strip():
        raise ValueError("Repository name is required")
    name = str(name).strip()
    if _demo():
        repo = {"name": name, "description": description, "private": bool(private),
                "full_name": "demo/" + name, "html_url": "https://github.com/demo/" + name}
        rid = mock_store.add_github_repo(repo)
        return {"repo_id": rid, "full_name": repo["full_name"], "url": repo["html_url"], "status": "created (demo)"}

    import httpx
    response = httpx.post(
        "https://api.github.com/user/repos",
        headers={"Authorization": "Bearer " + _token(), "Accept": "application/vnd.github+json"},
        json={"name": name, "description": description, "private": bool(private), "auto_init": True},
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    return {"repo_id": data.get("id"), "full_name": data.get("full_name"), "url": data.get("html_url"), "status": "created"}


def get_repo(repo):
    if _demo():
        if isinstance(repo, int) or (isinstance(repo, str) and repo.isdigit()):
            return mock_store.get_github_repo(str(repo))
        for item in mock_store.github_repos.values():
            if item.get("full_name") == repo:
                return item
        return None
    import httpx
    response = httpx.get(
        "https://api.github.com/repos/" + str(repo),
        headers={"Authorization": "Bearer " + _token(), "Accept": "application/vnd.github+json"},
        timeout=30,
    )
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.json()


def create_issues(repo, issues):
    issues = issues or []
    if not isinstance(issues, list):
        raise ValueError("Issues must be a list")
    created = []
    if _demo():
        stored = get_repo(repo)
        repo_name = stored.get("full_name", repo) if stored else repo
        for issue in issues:
            title = issue.get("title") if isinstance(issue, dict) else str(issue)
            if not title:
                raise ValueError("Each issue needs a title")
            body = issue.get("body", "") if isinstance(issue, dict) else ""
            record = {"repo": repo_name, "number": None, "title": title, "body": body, "state": "open"}
            iid = mock_store.add_github_issue(record)
            record["number"] = int(iid) if str(iid).isdigit() else iid
            mock_store.github_issues[iid] = record
            created.append({"issue_id": iid, "title": title, "status": "created (demo)"})
        return {"repo": repo_name, "issues": created, "status": "created (demo)"}

    import httpx
    stored = get_repo(repo)
    repo_name = stored.get("full_name", repo) if stored else repo
    for issue in issues:
        title = issue.get("title") if isinstance(issue, dict) else str(issue)
        if not title:
            raise ValueError("Each issue needs a title")
        body = issue.get("body", "") if isinstance(issue, dict) else ""
        response = httpx.post(
            "https://api.github.com/repos/" + str(repo_name) + "/issues",
            headers={"Authorization": "Bearer " + _token(), "Accept": "application/vnd.github+json"},
            json={"title": title, "body": body},
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        created.append({"issue_id": data.get("number"), "title": title, "url": data.get("html_url"), "status": "created"})
    return {"repo": repo_name, "issues": created, "status": "created"}


def get_issue(repo, number):
    if _demo():
        for item in mock_store.github_issues.values():
            if str(item.get("repo")) == str(repo) and str(item.get("number")) == str(number):
                return item
        return mock_store.get_github_issue(number)
    import httpx
    response = httpx.get(
        "https://api.github.com/repos/" + str(repo) + "/issues/" + str(number),
        headers={"Authorization": "Bearer " + _token(), "Accept": "application/vnd.github+json"},
        timeout=30,
    )
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.json()
