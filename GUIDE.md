# User guide

[Tiếng Việt](GUIDE.vi.md) · [README](README.md)

This guide covers version `0.5.0`. The [Academy page on OpcOS](https://opc-os.one/plugins/agent-academy-team/) includes the workflow demo.

## Prerequisites and installation

Use Python 3 and OfficeCLI available on `PATH` for Office output; check with `python --version` and `officecli --version`. The local pilot used OfficeCLI 1.0.164. Follow the tool's own installation instructions if it is absent. The lesson validation and path resolver do not need OfficeCLI. Optional classroom and specialized tools may have additional requirements; consult their own documentation rather than assuming they are installed.

### Standalone

Clone the release tag or download the ZIP and `release-manifest.json` from the same [GitHub release](https://github.com/OPC-VN/agent-academy-team-public/releases/tag/v0.5.0). On Windows, run `Get-FileHash -Algorithm SHA256 ./agent-academy-team-0.5.0.zip` and compare the result with the ZIP entry in the manifest before extracting. Keep courses and learner records outside the plugin directory and its cache.

```sh
git clone --branch v0.5.0 https://github.com/OPC-VN/agent-academy-team-public.git agent-academy-team
claude plugin marketplace add ./agent-academy-team
claude plugin install agent-academy-team@agent-academy-team
```

For Codex, use `codex plugin marketplace add ./agent-academy-team` and `codex plugin add agent-academy-team@agent-academy-team`. For an extracted ZIP, substitute the extraction directory in either example. Check the installed version after changing the source. Standalone Claude Code install and refresh were exercised on Windows. Codex read all nine skills from the local marketplace.

### With OpcOS

Use the Academy sibling checkout under `plugins/agent-academy-team` in the [OpcOS root](https://github.com/OPC-VN/opcos). Run its marketplace and installation tasks from `OPCOS_ROOT`, using `-Tool codex` for Codex or `-Tool claude` for Claude Code.

```powershell
pwsh -NoProfile -File system/operations/tasks/register-marketplace.ps1 -Tool claude -Marketplace agent-academy-team
pwsh -NoProfile -File system/operations/tasks/install-plugin.ps1 -Tool claude -Marketplace agent-academy-team -Name agent-academy-team -Refresh
```

For Antigravity, preview OpcOS synchronization with `system/workshop/upstream/sync-skills.ps1`. Check the proposed changes before applying them. Use the projected skill directory for Office and grading tools, and the full checkout for the classroom server.

### Updating an existing installation

Save active course files in their workspace. Update the local marketplace to the verified tag or ZIP and refresh the plugin in the selected host. Resolve `materials` against the same workspace root before publishing again, and run the sample lesson to confirm the resolved location. Use [Python dependencies](requirements-authoring.txt) with the interpreter used by Academy when workbook, grading or verification commands require them.

## Workspace

Copy `skills/course-design/assets/WORKSPACE-README.md` to `README.md` in a separate workspace. Adjust its role-to-relative-path map without placing personal data in the plugin. To inspect the curriculum location without creating or moving files:

```sh
python -B scripts/academy_paths.py curriculum --workspace <root>
```

Replace `<root>` with the workspace path. Move the README with the workspace and update only the root setting when the workspace moves. Under OpcOS, the resolver reads the `academy_workspace` area in `paths.json` relative to `OPCOS_ROOT`; `WS_AGENT_ACADEMY_TEAM` can select a different workspace. Check the returned location before saving anything. Learner storage requires explicit opt-in.

## Lesson plan and Office output

The synthetic source is `tests/course_materials/fixtures/LESSON-PLAN.md`. Copy it into your workspace for a trial, replace the sample content, and set `status: approved` only after the responsible instructor has approved it. In a shell, replace `<lesson-plan>` and `<output-dir>` with paths appropriate to your workspace:

```sh
python -B scripts/course_materials.py validate <lesson-plan>
python -B scripts/course_materials.py publish <lesson-plan> --output-dir <output-dir> --audience learner --types syllabus slides
```

The selected types produce a Word syllabus and one PowerPoint file per session. Choose `instructor` for instructor material; other document types include `lesson-plan`, `lab-guide` and `reading`. Avoid existing output names: the publisher refuses to overwrite them. A template map is optional; inspect any reported template errors and the default files separately. A failed template mapping can leave the default files available, so do not interpret a nonzero result as meaning no files were produced.

Review content, audience separation, layout and notes in the target applications before sharing. The Windows pilot opened, edited, saved and reopened the sample syllabus and session slides in Word and PowerPoint. It also rendered the synthetic layouts for visual inspection. Record approved manual changes in the source lesson plan before generating again. The [offline example](docs/media/workflow-demo.html) contains synthetic content only.

## Learner work and grading

Give the agent a task, rubric and evidence in a controlled workspace. Start with the [project-grading skill](skills/project-grading/SKILL.md). Check the draft with `python -B skills/project-grading/scripts/build_evaluation_docx.py --input <review.json> --check`. After the instructor verifies the evidence and sets `confirmed` to true, use `--output <report.docx>` in place of `--check`. Use the [Power BI evidence reference](skills/project-grading/references/power-bi.md) for that example.

## Verification

From the checkout, run `python -B -m unittest discover -s tests -t .` for the repository test suite. Results depend on installed optional tools and the exact candidate. Test success is not a substitute for instructor review, Office application acceptance or release approval.
