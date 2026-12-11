# Agent Academy Team

[Tiếng Việt](README.vi.md) · [Guide](GUIDE.md) · [OpcOS website](https://opc-os.one/plugins/agent-academy-team/) · [Offline example](docs/media/workflow-demo.html)

![Academy course workflow](https://github.com/OPC-VN/agent-academy-team-public/releases/download/v0.5.0/academy-hero.png)

An AI-assisted toolkit for planning courses, preparing learning materials and reviewing learner projects.

## Features

Start from a structured lesson plan, connect objectives to activities and evidence, and prepare editable Word documents and PowerPoint slides. Instructors review results and approve feedback before it goes to learners.

## Installation

Clone the public GitHub repository at the [v0.5.0 tag](https://github.com/OPC-VN/agent-academy-team-public/releases/tag/v0.5.0). Register the checkout in Claude Code or Codex using the [installation and workspace guide](GUIDE.md).

```sh
git clone --branch v0.5.0 --single-branch https://github.com/OPC-VN/agent-academy-team-public.git agent-academy-team
```

## Usage

Create an approved `LESSON-PLAN.md`, validate it, choose the intended audience, and publish into a separate output folder. Review content and formatting before distributing it. Keep learner work, personal information, instructor notes and answers in the appropriate private workspace, not in the plugin checkout.

## Skills

The nine skills cover course design, instructional frameworks, exams, project grading, CV review, classroom roles, quick-reference sites, literature review and scholarly evaluation. See the [skill directory in the guide](GUIDE.md#skills) for what each skill does.

## Demo

The **AI Agents with Gemini and Antigravity** sample covers two sessions and 150 minutes. Learners define rules and checks with Gemini, then review a plan, build a local lesson validator and test it with Antigravity. [Source lesson plan](docs/media/ai-agent/LESSON-PLAN.md) · [Six-case offline demo](https://opc-os.one/plugins/agent-academy-team/media/workflow-demo.html) · [Editable Word and PowerPoint materials](https://opc-os.one/plugins/agent-academy-team/en/ho-so/)

## OpcOS

Use Academy standalone or with an existing OpcOS installation. Map workspace roles to folders under your selected root. See the [ecosystem map](ECOSYSTEM.md) for optional tools and handoffs.

## Engine and model

Academy skills run in your selected agent host, which supplies the language model. [OfficeCLI](https://github.com/iOfficeAI/OfficeCLI) (Apache-2.0) generates editable Word and PowerPoint output. The optional [classroom server](classroom/README.md) has a simulated engine for local trials.

## Author

Created by [Nguyễn Quang Đức](https://opc-os.one). The author maintains the learning workflow and welcomes review of clarity, evidence and practical usefulness. Instructors remain responsible for reviewing generated materials and decisions involving their own learners.

## License

Academy source code, documentation, and synthetic release examples are available under the [MIT license](LICENSE). The [NOTICE](NOTICE) records third-party copyright and permissions.
