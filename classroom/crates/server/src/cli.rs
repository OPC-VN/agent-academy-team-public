use classroom_core::schema::{validate, SchemaKind};
use std::{
    collections::BTreeMap,
    ffi::OsString,
    fs,
    path::{Path, PathBuf},
    process::ExitCode,
};

pub(crate) fn run(args: &[OsString]) -> ExitCode {
    let root = match args {
        [] => std::env::current_dir(),
        [flag, path] if flag == "--repo-root" => Ok(PathBuf::from(path)),
        _ => {
            eprintln!("Usage: academy-classroom check-schemas [--repo-root <dir>]");
            return ExitCode::from(2);
        }
    };

    match root
        .map_err(|error| error.to_string())
        .and_then(|root| check(&root, args.is_empty()))
    {
        Ok((valid, invalid)) => {
            println!("valid: {valid} ok, invalid: {invalid} rejected");
            ExitCode::SUCCESS
        }
        Err(error) => {
            eprintln!("{error}");
            ExitCode::FAILURE
        }
    }
}

fn check(root: &Path, search_parents: bool) -> Result<(usize, usize), String> {
    let examples = root
        .ancestors()
        .take(if search_parents { usize::MAX } else { 1 })
        .flat_map(|parent| {
            [
                parent.join("classroom/schemas/examples"),
                parent.join("schemas/examples"),
            ]
        })
        .find(|path| path.is_dir())
        .ok_or("Could not locate classroom/schemas/examples")?;
    Ok((
        check_dir(&examples.join("valid"), true)?,
        check_dir(&examples.join("invalid"), false)?,
    ))
}

fn check_dir(dir: &Path, should_pass: bool) -> Result<usize, String> {
    let entries = fs::read_dir(dir).map_err(|error| error.to_string())?;
    let mut paths = Vec::new();
    for entry in entries {
        let entry = entry.map_err(|error| error.to_string())?;
        let path = entry.path();
        if entry
            .file_type()
            .map_err(|error| error.to_string())?
            .is_file()
            && path.extension().is_some_and(|ext| ext == "json")
        {
            paths.push(path);
        }
    }
    paths.sort();
    let mut counts = BTreeMap::new();
    for path in paths {
        let stem = path
            .file_stem()
            .and_then(|value| value.to_str())
            .ok_or("Example has a non-UTF-8 file name")?;
        let name = stem.split("--").next().ok_or("Missing schema name")?;
        let kind =
            SchemaKind::from_name(name).ok_or_else(|| format!("Unknown example schema: {stem}"))?;
        let bytes = fs::read(&path).map_err(|error| format!("{stem}.json: {error}"))?;
        let value =
            serde_json::from_slice(&bytes).map_err(|error| format!("{stem}.json: {error}"))?;
        match (validate(kind, &value), should_pass) {
            (Err(error), true) => return Err(format!("{stem}.json: {error}")),
            (Ok(()), false) => return Err(format!("{stem}.json: expected rejection")),
            _ => {}
        }
        *counts.entry(kind.name()).or_insert(0) += 1;
    }
    let minimum = if should_pass { 1 } else { 2 };
    for kind in SchemaKind::ALL {
        if counts.get(kind.name()).copied().unwrap_or(0) < minimum {
            return Err(format!(
                "Expected at least {minimum} {} example(s) for {}",
                if should_pass { "valid" } else { "invalid" },
                kind.name()
            ));
        }
    }
    Ok(counts.values().sum())
}
