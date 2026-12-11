# Academy workspace

This is a folder map for Academy tools. Keep course files, submissions and learner records in this workspace outside the plugin installation. Copy this document to README.md at the workspace root. Change each relative path to match your folders and leave out unused roles.

<!-- academy-workspace -->
```json
{
  "schema_version": 1,
  "paths": {
    "academy": "01_ACADEMY",
    "curriculum": "02_CURRICULUM",
    "materials": "03_COURSE_MATERIALS"
  }
}
```

- **Academy** holds course operations, planning and role descriptions.
- **Curriculum** holds the course outline, outcomes and approved lesson plan.
- **Course materials** hold workbooks, reading material, labs, handouts and slides.
- Add assessments, classroom, grading or learners only when you have that work and its access is controlled. Learner storage requires explicit opt-in.

Use forward slashes and paths below this workspace. For example, change curriculum to Courses/Design and materials to Courses/Delivery. Academy can resolve the path before a workflow writes any output.
