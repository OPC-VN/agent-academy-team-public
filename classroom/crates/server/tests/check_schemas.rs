use std::{error::Error, fs, path::Path, process::Command};

#[test]
fn check_schemas_reports_all_fixtures() -> Result<(), Box<dyn Error>> {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../..");
    let output = Command::new(env!("CARGO_BIN_EXE_academy-classroom"))
        .args(["check-schemas", "--repo-root"])
        .arg(root)
        .output()?;
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    assert_eq!(
        std::str::from_utf8(&output.stdout)?.trim(),
        "valid: 9 ok, invalid: 18 rejected"
    );
    Ok(())
}

#[test]
fn check_schemas_rejects_invalid_fixture_in_valid_folder() -> Result<(), Box<dyn Error>> {
    let root = tempfile::tempdir()?;
    let valid = root.path().join("classroom/schemas/examples/valid");
    fs::create_dir_all(&valid)?;
    fs::write(valid.join("document.json"), r#"{"chars": 10}"#)?;
    let output = Command::new(env!("CARGO_BIN_EXE_academy-classroom"))
        .args(["check-schemas", "--repo-root"])
        .arg(root.path())
        .output()?;
    assert_eq!(output.status.code(), Some(1));
    assert!(std::str::from_utf8(&output.stderr)?.contains("document.json"));
    Ok(())
}
