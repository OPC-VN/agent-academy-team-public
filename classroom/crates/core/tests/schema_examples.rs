use classroom_core::schema::{validate, SchemaKind};
use serde_json::Value;
use std::{error::Error, fs, path::Path};

fn check(folder: &str, passes: bool) -> Result<(), Box<dyn Error>> {
    let dir = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../schemas/examples")
        .join(folder);
    let mut counts = [0; 9];
    for entry in fs::read_dir(dir)? {
        let path = entry?.path();
        let stem = path
            .file_stem()
            .and_then(|value| value.to_str())
            .ok_or("invalid file name")?;
        let kind = SchemaKind::from_name(stem.split("--").next().ok_or("missing schema name")?)
            .ok_or("unknown schema")?;
        let data: Value = serde_json::from_slice(&fs::read(&path)?)?;
        let result = validate(kind, &data);
        assert_eq!(result.is_ok(), passes, "{path:?}: {result:?}");
        counts[kind as usize] += 1;
    }
    assert!(
        counts
            .iter()
            .all(|count| *count >= if passes { 1 } else { 2 }),
        "{counts:?}"
    );
    Ok(())
}

#[test]
fn every_valid_example_passes() -> Result<(), Box<dyn Error>> {
    check("valid", true)
}

#[test]
fn every_invalid_example_fails() -> Result<(), Box<dyn Error>> {
    check("invalid", false)
}

#[test]
fn error_reports_pointer_without_value() -> Result<(), Box<dyn Error>> {
    let mut value: Value = serde_json::from_str(include_str!(
        "../../../schemas/examples/valid/settings.json"
    ))?;
    value["max_model_turns_per_session"] = Value::String("SYNTHETIC_PRIVATE_VALUE".into());
    let error = validate(SchemaKind::Settings, &value).expect_err("invalid value must be rejected");
    assert_eq!(error.first_error_path, "/max_model_turns_per_session");
    assert!(!error.message.contains("SYNTHETIC_PRIVATE_VALUE"));
    Ok(())
}

#[test]
fn nested_quiz_uses_the_same_constraints() -> Result<(), Box<dyn Error>> {
    let mut quiz: Value = serde_json::from_str(include_str!("../../../schemas/quiz.schema.json"))?;
    let fields = quiz.as_object_mut().ok_or("expected quiz object")?;
    fields.remove("$schema");
    fields.remove("$id");
    let script: Value = serde_json::from_str(include_str!("../../../schemas/script.schema.json"))?;
    assert_eq!(
        script.pointer("/properties/scenes/items/oneOf/1/properties/quiz"),
        Some(&quiz)
    );
    Ok(())
}
