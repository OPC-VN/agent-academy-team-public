use serde::Serialize;
use std::{io, process::Stdio, time::Duration};
use tokio::{
    io::{AsyncReadExt, AsyncWriteExt},
    process::Command,
    sync::watch,
    time::sleep,
};
use windows_sys::Win32::System::Threading::{CREATE_NO_WINDOW, CREATE_SUSPENDED};

use super::winjob::Job;

const MAX_STDOUT: usize = 4 * 1024 * 1024;

#[derive(Debug, Serialize)]
pub struct ChildRun {
    pub lines: Vec<String>,
    pub exit: Option<i32>,
    pub timed_out: bool,
    pub cancelled: bool,
}

#[derive(Debug, thiserror::Error)]
pub enum ProcError {
    #[error("child I/O failed: {0}")]
    Io(#[from] io::Error),
    #[error("child output exceeded its limit")]
    OutputTooLarge,
    #[error("child output is not UTF-8")]
    InvalidUtf8(#[from] std::string::FromUtf8Error),
}

pub async fn run_child(
    mut command: Command,
    input: &str,
    timeout: Duration,
    mut cancel: watch::Receiver<bool>,
) -> Result<ChildRun, ProcError> {
    if *cancel.borrow() || cancel.has_changed().is_err() {
        return Ok(stopped(false));
    }

    // The initial thread cannot spawn descendants until it is inside the job.
    let job = Job::new()?;
    let mut child = command
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .creation_flags(CREATE_SUSPENDED | CREATE_NO_WINDOW)
        .kill_on_drop(true)
        .spawn()?;
    if let Err(error) = job.attach_and_resume(&child) {
        child.kill().await?;
        return Err(error.into());
    }

    let mut stdin = child
        .stdin
        .take()
        .ok_or_else(|| io::Error::other("missing child stdin"))?;
    let stdout = child
        .stdout
        .take()
        .ok_or_else(|| io::Error::other("missing child stdout"))?;
    let result = tokio::select! {
        biased;
        () = cancelled(&mut cancel) => Ok(stopped(false)),
        () = sleep(timeout) => Ok(stopped(true)),
        result = async {
            let write = async move {
                stdin.write_all(input.as_bytes()).await?;
                stdin.shutdown().await?;
                drop(stdin);
                Ok::<(), ProcError>(())
            };
            let read = async {
                let mut bytes = Vec::new();
                stdout.take((MAX_STDOUT + 1) as u64).read_to_end(&mut bytes).await?;
                if bytes.len() > MAX_STDOUT {
                    return Err(ProcError::OutputTooLarge);
                }
                Ok::<_, ProcError>(String::from_utf8(bytes)?.lines().map(str::to_owned).collect())
            };
            let wait = async { Ok::<_, ProcError>(child.wait().await?) };
            let ((), lines, status) = tokio::try_join!(write, read, wait)?;
            Ok(ChildRun { lines, exit: status.code(), timed_out: false, cancelled: false })
        } => result,
    };
    // Closing the job also handles the case where the child exited but left descendants.
    drop(job);
    if !matches!(&result, Ok(run) if !run.timed_out && !run.cancelled) {
        child.wait().await?;
    }
    result
}

async fn cancelled(cancel: &mut watch::Receiver<bool>) {
    while !*cancel.borrow_and_update() {
        if cancel.changed().await.is_err() {
            break;
        }
    }
}

fn stopped(timed_out: bool) -> ChildRun {
    ChildRun {
        lines: Vec::new(),
        exit: None,
        timed_out,
        cancelled: !timed_out,
    }
}
