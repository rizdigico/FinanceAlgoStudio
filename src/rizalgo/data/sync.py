"""Copy the local data cache to or from a private Hugging Face dataset repo.

The container is ephemeral, so anything not pushed here (or to git) is lost when it is
reclaimed. Set ``HF_DATASET_REPO`` (for example ``yourname/rizalgo-data``) and provide a write
token (``HF_TOKEN``, or a credential for huggingface.co saved on the cloud environment).

Vendor data is licensed for own use only: the repo is created private and must stay private.
"""

from __future__ import annotations

import os

from rizalgo.core.config import data_dir, registry_dir

# (local directory, path inside the dataset repo)
_PARTS = [("bars", "bars"), ("funding", "funding"), ("macro", "macro")]


def _repo() -> str:
    repo = os.environ.get("HF_DATASET_REPO")
    if not repo:
        raise RuntimeError(
            "HF_DATASET_REPO is not set. Create a private dataset repo on huggingface.co, "
            "then export HF_DATASET_REPO=<user>/<name> and provide a write token."
        )
    return repo


def run(direction: str) -> None:
    from huggingface_hub import HfApi, snapshot_download

    repo = _repo()
    token = os.environ.get("HF_TOKEN")
    if direction == "push":
        api = HfApi(token=token)
        api.create_repo(repo, repo_type="dataset", private=True, exist_ok=True)
        info = api.repo_info(repo, repo_type="dataset")
        if not info.private:
            raise RuntimeError(
                f"{repo} is public. Vendor data may not be redistributed; make it private."
            )
        for local, remote in _PARTS:
            src = data_dir() / local
            if src.exists():
                api.upload_folder(folder_path=str(src), path_in_repo=remote, repo_id=repo,
                                  repo_type="dataset", commit_message=f"sync {remote}")  # fmt: skip
        ret = registry_dir() / "returns"
        if ret.exists():
            api.upload_folder(folder_path=str(ret), path_in_repo="registry_returns", repo_id=repo,
                              repo_type="dataset", commit_message="sync trial returns")  # fmt: skip
        print(f"pushed data cache to {repo}")
    elif direction == "pull":
        tmp = snapshot_download(repo, repo_type="dataset", token=token,
                                local_dir=str(data_dir() / ".hf_snapshot"))  # fmt: skip
        import shutil
        from pathlib import Path

        for local, remote in [*_PARTS, ("../registry/returns", "registry_returns")]:
            src = Path(tmp) / remote
            if not src.exists():
                continue
            dst = (
                (registry_dir() / "returns") if remote == "registry_returns" else data_dir() / local
            )
            dst.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dst, dirs_exist_ok=True)
        shutil.rmtree(tmp, ignore_errors=True)
        from rizalgo.data import manifest

        manifest.update()
        print(f"restored data cache from {repo}")
    else:
        raise ValueError("direction must be 'push' or 'pull'")
