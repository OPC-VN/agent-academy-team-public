use std::process::Command;

#[test]
fn reports_api_version() -> Result<(), Box<dyn std::error::Error>> {
    let output = Command::new(env!("CARGO_BIN_EXE_academy-classroom"))
        .arg("--version")
        .output()?;
    assert!(output.status.success());
    let text = std::str::from_utf8(&output.stdout)?;
    assert!(text.contains("classroom/1"));
    Ok(())
}
