# `my-skills` — Personal Antigravity Global Skills Collection

> Personal collection of Antigravity (`~/.gemini/config/skills/`) skills synced across workstations and remote containers.
>
> 个人 Antigravity 全局 Skill 集合，方便在本机与远端容器间一键同步。

## Skills Catalog / Skill 清单

| Skill | Purpose / 用途 |
| --- | --- |
| [`agent-project-bootstrap`](./agent-project-bootstrap/SKILL.md) | Scaffold or upgrade a standardized MSE + Antigravity software engineering harness (`AGENTS.md`, `PROGRESS.md`, `tasks.json`, `docs/adr/`, `docs/dev_logs/`, flat `.agents/rules/` for architecture/readability/comments/design/testing, `.agents/skills/`, `adversarial-reviewer`, `verify_all.sh`, and governance tests). |
| [`arch-diagram`](./arch-diagram/SKILL.md) | Turn repos, technical articles, PDFs, or notes into interactive multi-theme architecture diagrams (HTML + optional PNG/MP4/GIF/Mermaid export). |
| [`deep-research`](./deep-research/SKILL.md) | Multi-agent parallel research workflow for broad surveys, multi-angle investigations, and grounded technical reports. |
| [`gemini-frontend-design`](./gemini-frontend-design/SKILL.md) | Design and build polished websites and web apps with strong visual direction, typography, color, imagery, and motion. |
| [`marimo-interactive-debug`](./marimo-interactive-debug/SKILL.md) | Create, edit, and interactively debug Marimo reactive Python notebooks (`.py`) with `uv` and `--watch` live reload. |
| [`ubuntu-app-launcher`](./ubuntu-app-launcher/SKILL.md) | Generate `.desktop` shortcuts and icons on Ubuntu/Linux for portable apps, Electron bundles, AppImages, and standalone binaries. |
| [`uv-python-project`](./uv-python-project/SKILL.md) | Enforce modern Python project management, virtual environments, dependencies, and test/script execution via `uv`. |

## Quick Sync / 快速同步

### Install on a New Machine or Container / 新环境一键安装
```bash
git clone git@github.com:xzx97/my-skills.git ~/.gemini/config/skills
```

### Pull Latest Updates / 拉取最新更新
```bash
git -C ~/.gemini/config/skills pull --ff-only
```

### Push Local Changes / 推送本地新增或升级的 Skill
```bash
cd ~/.gemini/config/skills
git status -sb
git add -A
git commit -m "feat(skills): update skills"
git push origin main
```

## Verification / 自测验证

Run the `agent-project-bootstrap` self-test suite:
```bash
python3 -m unittest discover -s ~/.gemini/config/skills/agent-project-bootstrap/tests -v
```
