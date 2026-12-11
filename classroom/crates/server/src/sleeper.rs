use std::{
    ffi::OsString,
    io::{self, Read},
    process::{Command, Stdio},
    thread::sleep,
    time::Duration,
};

pub(crate) fn run(args: &[OsString]) -> io::Result<()> {
    if args
        .first()
        .is_some_and(|arg| arg == "__sleeper_grandchild")
    {
        sleep(Duration::from_secs(10));
        return Ok(());
    }
    let mut text = String::new();
    io::stdin().read_to_string(&mut text)?;
    if let Some(marker) = args.get(1) {
        let mut grandchild = Command::new(std::env::current_exe()?)
            .arg("__sleeper_grandchild")
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()?;
        std::fs::write(
            marker,
            format!("{} {}\n", std::process::id(), grandchild.id()),
        )?;
        grandchild.wait()?;
    } else {
        print!("{text}");
    }
    Ok(())
}
