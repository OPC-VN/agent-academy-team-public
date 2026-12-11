# User guide

[Tiếng Việt](GUIDE.vi.md) · [README](README.md) · [Academy website](https://opc-os.one/plugins/agent-academy-team/)

The commands below use the public [v0.5.0 release](https://github.com/OPC-VN/agent-academy-team-public/releases/tag/v0.5.0).

## Prerequisites

- Install Git and the current CLI for the host you use. Check with `git --version` and either `claude --version` or `codex --version`.
- Install Python 3.10 or later to run lesson validation and Office publishing. The managed OpcOS runtime specifies Python 3.12. Check with `python --version`.
- For Word and PowerPoint output, install [OfficeCLI](https://github.com/iOfficeAI/OfficeCLI) and check that `officecli --version` works in the same shell. The Windows pilot used OfficeCLI 1.0.164. Use Word and PowerPoint for final review.
- The optional classroom server uses the Rust toolchain specified in [classroom/rust-toolchain.toml](classroom/rust-toolchain.toml).

## Install from GitHub

Run from the parent directory where you want to keep the checkout. Keep this checkout at a stable path for your local plugin catalog (marketplace).

```sh
git clone --branch v0.5.0 --single-branch https://github.com/OPC-VN/agent-academy-team-public.git agent-academy-team
git -C agent-academy-team describe --tags --exact-match HEAD
```

The second command should print `v0.5.0`. A detached HEAD is expected for a checkout at a tag. For workbooks, grading reports or the Python test suite, run `python -m pip install -r ./agent-academy-team/requirements-authoring.txt` from the same parent directory, using the Python environment you will use for Academy.

### Claude Code

```sh
claude plugin marketplace add ./agent-academy-team
claude plugin install agent-academy-team@agent-academy-team
claude plugin list --json
```

Check that the Academy entry is enabled and shows `0.5.0`. Open a new Claude Code session before trying the skills.

### Codex

```sh
codex plugin marketplace add ./agent-academy-team
codex plugin add agent-academy-team@agent-academy-team
codex plugin list --marketplace agent-academy-team
```

Check that Academy is installed and open a new Codex session. To inspect the version declared by the tagged source, open [`.codex-plugin/plugin.json`](.codex-plugin/plugin.json) in your checkout and look for `"version": "0.5.0"`.

To register the GitHub marketplace directly, use the following commands instead of registering the local marketplace above. Keep the checkout if you plan to run the repository scripts.

```sh
codex plugin marketplace add OPC-VN/agent-academy-team-public --ref v0.5.0
codex plugin add agent-academy-team@agent-academy-team
```

### Antigravity

This release ships a Claude-format marketplace and a Codex manifest. Run `agy plugin --help` to check the commands supported by your version. If it supports converting Claude plugins, the install command takes the cloned directory as its target: `agy plugin install ./agent-academy-team`. Then inspect the installation with `agy plugin list` and confirm all nine skills and their companion files are available. This conversion has yet to be verified end to end for this release. You can use [the skill instructions](#skills) from the checkout and run the standalone commands below.

### Existing OpcOS installation

If you already have a managed OpcOS checkout, Academy can use its configured workspace. Where your installation includes `system/operations/tasks/register-marketplace.ps1` and `install-plugin.ps1`, use those tasks only if your local catalog resolves Academy to the intended public sibling checkout at `plugins/agent-academy-team`. Otherwise use the standalone install above and select the Academy workspace separately. See the [ecosystem map](ECOSYSTEM.md) for optional tools.

## Update and verify the installation

Use an exact tag listed on the [GitHub Releases page](https://github.com/OPC-VN/agent-academy-team-public/releases). Preserve any local source edits and finish writing course files in your own workspace before switching tags. From the parent folder used above, run the following, replacing `v0.5.0` with your chosen published tag when upgrading.

```sh
git -C agent-academy-team fetch origin tag v0.5.0
git -C agent-academy-team switch --detach v0.5.0
git -C agent-academy-team describe --tags --exact-match HEAD
```

For Claude Code, run `claude plugin marketplace update agent-academy-team` and then `claude plugin update agent-academy-team@agent-academy-team`. For Codex, run `codex plugin add agent-academy-team@agent-academy-team` again. If Codex still serves the old copy, run `codex plugin remove agent-academy-team@agent-academy-team` and then repeat `plugin add`. Open a new session, confirm skill discovery, and rerun the first demo.

## Directories created at install

The host manages the plugin copy or cache. Put course plans, generated files and learner records in a separate workspace you control. Marketplace installation does not set up that workspace. An unconfigured Git checkout may resolve fallback paths under the ignored `workspaces/` directory. A cache without a Git checkout requires an explicit workspace.

If you build the classroom server, Cargo creates `classroom/target/`. The server stores session data under the resolved `classroom` role or an explicit `--data-dir`. OpcOS can provision the authoring environment described in [`opcos-runtime.json`](opcos-runtime.json).

## Workspace setup

Copy [the workspace template](skills/course-design/assets/WORKSPACE-README.md) to `README.md` in your workspace root. Edit the JSON `paths` below the `<!-- academy-workspace -->` marker. Use relative paths with forward slashes, such as `Courses/Design` for `curriculum` and `Courses/Delivery` for `materials`. The other roles are `academy`, `assessments`, `classroom`, `grading` and `learners`. Run this from the repository root after substituting the actual path.

```sh
python -B scripts/academy_paths.py materials --workspace "path/to/workspace"
```

The resolver prints a path without creating folders. An explicit `--workspace` takes precedence over the `WS_AGENT_ACADEMY_TEAM` environment variable. The legacy `ACADEMY_WORK` setting retains its original layout. With neither set, a managed OpcOS root can resolve the `academy_workspace` area in its `paths.json`. When you move your workspace, move its README too and update the root setting. Learner storage requires explicit opt-in using `--allow-learner-storage` on the resolver or `ACADEMY_SAVE_LEARNERS=1`.

## First demo and Office output

Open the [Gemini and Antigravity demo](https://opc-os.one/plugins/agent-academy-team/media/workflow-demo.html) or use `course-design` to review the [source lesson plan](docs/media/ai-agent/LESSON-PLAN.md). The [sample materials page](https://opc-os.one/plugins/agent-academy-team/en/ho-so/) has the edited instructor guide and slide decks. The following commands generate basic editable Office materials from the same source. Run them from the repository root and choose a new output folder in your workspace.

```sh
python -B scripts/course_materials.py validate docs/media/ai-agent/LESSON-PLAN.md
python -B scripts/course_materials.py publish docs/media/ai-agent/LESSON-PLAN.md --output-dir "path/to/workspace/demo-output" --audience learner --types syllabus slides
```

Validation works without OfficeCLI. Publishing creates an editable Word syllabus and one PowerPoint file per session. Choose `instructor` for instructor content. Other types include `lesson-plan`, `lab-guide` and `reading`. The publisher refuses to overwrite existing filenames. Check the exit status and inspect any files already created if a template fails. Review audience, formatting and content in the target applications before sharing.

For your own course, copy the [lesson plan template](skills/course-design/assets/LESSON-PLAN.md) to your workspace. Mark it `status: approved` after instructor approval. Record approved edits in that source before generating again.

## Skills

| Skill | Use it for |
| --- | --- |
| [course-design](skills/course-design/SKILL.md) | Design courses and prepare editable learning materials. |
| [instructional-design-frameworks](skills/instructional-design-frameworks/SKILL.md) | Choose and apply teaching frameworks. |
| [exam-design](skills/exam-design/SKILL.md) | Plan exams, answer keys, rubrics and practice questions. |
| [project-grading](skills/project-grading/SKILL.md) | Review submitted projects against criteria and evidence. |
| [resume-review](skills/resume-review/SKILL.md) | Give feedback on a learner or mentee’s CV. |
| [classroom-roles](skills/classroom-roles/SKILL.md) | Use classroom roles and turn-taking rules. |
| [course-cheatsheet-site](skills/course-cheatsheet-site/SKILL.md) | Build a course quick-reference site. |
| [literature-review](skills/literature-review/SKILL.md) | Plan and synthesize a literature review. |
| [scholar-evaluation](skills/scholar-evaluation/SKILL.md) | Evaluate one piece of scholarly work. |

## Classroom

The classroom server is optional. Use the complete checkout, Rust and Cargo to try it with the simulated engine in a debug build. Choose a folder under your workspace and substitute its absolute path. See the [classroom documentation](classroom/README.md) for role data, schema checks and runtime details.

```sh
cd classroom
cargo run --locked -q -p academy-classroom -- check-schemas
cargo run --locked -q -p academy-classroom -- serve --mode standalone --engine fake --data-dir "<absolute workspace path>/classroom-demo"
```

The command starts a local server with synthetic responses. Keep the session sign-in code private and stop the server with Ctrl+C after the trial.

## Grading and privacy

Give the agent the assignment, rubric and evidence in a restricted workspace. Start with [the grading skill](skills/project-grading/SKILL.md) and its [synthetic review example](skills/project-grading/assets/project-review.example.json). Review the draft JSON with `python -B skills/project-grading/scripts/build_evaluation_docx.py --input "path/to/review.json" --check`. After the instructor verifies the evidence and sets `confirmed` to true, replace `--check` with `--output "path/to/report.docx"`. See the [Power BI evidence guide](skills/project-grading/references/power-bi.md) when applicable.

Keep learner identifiers, submissions, grades, answer keys and instructor notes outside the public checkout. Use synthetic inputs for shared demos and tests. Get instructor approval before sharing feedback or exporting instructor-only material to learners.

## Repository structure

| Path | Contents |
| --- | --- |
| [`skills/`](skills/) | One `SKILL.md` per workflow. Skills may include templates in `assets/`, detailed methods in `references/` and helpers in `scripts/`. |
| [`scripts/`](scripts/) | Repository commands for workspace path resolution, curriculum workbooks, course materials and candidate packaging. |
| [`classroom/`](classroom/) | Role cards, schemas, examples and the optional Rust server. |
| [`docs/`](docs/) | Project site and synthetic demos. |
| [`tests/`](tests/) | Automated checks, synthetic fixtures and skill evaluation cases. |
| `.claude-plugin/`, `.codex-plugin/` | Host marketplace and plugin metadata. |

## Troubleshooting and verification

- If Academy is missing, verify the checkout path and the marketplace source, then check the host’s plugin list and start a new session. The same marketplace name may already be registered from a different path.
- If the resolver reports a missing or ambiguous role, correct the workspace README and rerun the resolver before writing. Move inputs away from protected or redirected paths.
- If `publish` cannot find OfficeCLI, check `officecli --version` in the same shell. For an output conflict, select an empty output directory. If a template fails, inspect the reported errors and the files already generated.
- From the repository root use `python -B -m unittest discover -s tests -t .` for the Python suite. From `classroom/`, run `cargo test --workspace --locked` for the Rust suite. Review generated materials separately in their target applications.
