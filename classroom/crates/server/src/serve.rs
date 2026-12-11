use crate::{
    auth::Gate,
    engines::EngineExecutor,
    http::{self, Runtime},
    storage::SessionStore,
};
use classroom_core::{budget::Budget, ledger::JsonlLedger, API_VERSION};
use serde_json::{json, Value};
use std::{
    ffi::OsString,
    fs, io,
    io::Write,
    net::{Ipv4Addr, SocketAddrV4},
    path::{Component, Path, PathBuf},
    process::{Command, ExitCode},
    sync::{Arc, Weak},
    time::{Duration, Instant},
};
use tokio::{net::TcpListener, sync::Mutex};

const DEFAULT_WORKSPACE: &str = "workspaces/classroom";

#[derive(Clone, Copy, PartialEq, Eq)]
enum Mode {
    Standalone,
    Embedded,
}

impl Mode {
    fn marker(self) -> &'static [u8] {
        match self {
            Self::Standalone => b"standalone\n",
            Self::Embedded => b"embedded\n",
        }
    }
}

enum ServeError {
    Io(io::Error),
    DataMode,
}

impl From<io::Error> for ServeError {
    fn from(error: io::Error) -> Self {
        Self::Io(error)
    }
}

struct Options {
    mode: Mode,
    port: u16,
    repo_root: Option<PathBuf>,
    data_dir: Option<PathBuf>,
    #[cfg(debug_assertions)]
    fake: bool,
}

impl Options {
    fn parse(args: &[OsString]) -> Result<Self, &'static str> {
        let mut mode = None;
        let mut port = None;
        let mut repo_root = None;
        let mut data_dir = None;
        #[cfg(debug_assertions)]
        let mut fake = false;
        for pair in args.chunks(2) {
            let [flag, value] = pair else {
                return Err(usage());
            };
            match flag.to_str() {
                Some("--mode") if mode.is_none() => {
                    mode = Some(match value.to_str() {
                        Some("standalone") => Mode::Standalone,
                        Some("embedded") => Mode::Embedded,
                        _ => return Err(usage()),
                    });
                }
                Some("--port") if port.is_none() => {
                    port = value.to_str().and_then(|port| port.parse::<u16>().ok());
                    if port.is_none() {
                        return Err(usage());
                    }
                }
                Some("--repo-root") if repo_root.is_none() => {
                    repo_root = Some(PathBuf::from(value))
                }
                Some("--data-dir") if data_dir.is_none() => data_dir = Some(PathBuf::from(value)),
                #[cfg(debug_assertions)]
                Some("--engine") if value == "fake" && !fake => fake = true,
                _ => return Err(usage()),
            }
        }
        let mode = mode.ok_or_else(usage)?;
        #[cfg(debug_assertions)]
        if fake && mode == Mode::Embedded {
            return Err(usage());
        }
        Ok(Self {
            mode,
            port: port.unwrap_or_default(),
            repo_root,
            data_dir,
            #[cfg(debug_assertions)]
            fake,
        })
    }

    fn engine(&self) -> Option<Box<dyn EngineExecutor>> {
        #[cfg(debug_assertions)]
        if self.fake {
            use crate::engines::fake::FakeEngine;
            use classroom_core::step::EngineResult;
            return Some(Box::new(FakeEngine::repeating(EngineResult::success(
                String::new(),
                "Đây là câu trả lời thử của gia sư. Đối chiếu đoạn [D1].".to_owned(),
            ))));
        }
        None
    }
}

fn usage() -> &'static str {
    "Usage: academy-classroom serve --mode standalone|embedded [--port <port>] [--repo-root <dir>] [--data-dir <dir>]"
}

pub fn run(args: &[OsString]) -> ExitCode {
    match configure(args) {
        Err(message) => {
            eprintln!("{message}");
            ExitCode::from(2)
        }
        Ok(config) => match tokio::runtime::Builder::new_multi_thread()
            .enable_all()
            .build()
            .map_err(ServeError::from)
            .and_then(|runtime| runtime.block_on(serve(config)))
        {
            Ok(()) => ExitCode::SUCCESS,
            Err(ServeError::DataMode) => {
                eprintln!(
                    "The data directory belongs to another classroom mode or has no mode marker. Use a separate data directory."
                );
                ExitCode::from(2)
            }
            Err(ServeError::Io(error)) => {
                eprintln!(
                    "The classroom server could not run ({:?}). Check the port and data directory.",
                    error.kind()
                );
                ExitCode::FAILURE
            }
        },
    }
}

struct Config {
    options: Options,
    data_dir: PathBuf,
    prompt: Arc<str>,
    embedded: Option<Arc<Gate>>,
    opcos_detected: bool,
}

fn configure(args: &[OsString]) -> Result<Config, &'static str> {
    let options = Options::parse(args)?;
    let embedded = if options.mode == Mode::Embedded {
        let token = std::env::var("ACADEMY_CLASSROOM_TOKEN")
            .ok()
            .and_then(|value| Gate::embedded(&value))
            .ok_or("Embedded mode needs ACADEMY_CLASSROOM_TOKEN with at least 32 characters.")?;
        if options.data_dir.is_none() {
            return Err("Embedded mode needs --data-dir.");
        }
        Some(token)
    } else {
        None
    };
    let repo = repository(options.repo_root.as_deref())
        .ok_or("Could not locate the Academy classroom. Provide --repo-root.")?;
    let default = repo.join(DEFAULT_WORKSPACE);
    let selected = match &options.data_dir {
        Some(path) => path.clone(),
        None => resolve_classroom_workspace(&repo)?,
    };
    let data_dir = resolve_data_dir(&selected, &repo, &default)
        .map_err(|_| "The data directory must be separate from tracked Academy source files.")?;
    if options.data_dir.is_none() && selected == default && data_dir != default {
        return Err("The default classroom workspace must not redirect to another directory.");
    }
    let prompt = fs::read_to_string(repo.join("classroom/data/prompts/tutor.vi.md"))
        .ok()
        .filter(|text| !text.trim().is_empty())
        .ok_or("Could not load classroom/data/prompts/tutor.vi.md.")?;
    let opcos_detected = ["OPCOS_ROOT", "USERPROFILE", "HOME"]
        .into_iter()
        .filter_map(|variable| {
            std::env::var_os(variable).map(|value| {
                let base = PathBuf::from(value);
                if variable == "OPCOS_ROOT" {
                    base
                } else {
                    base.join("OpcOS")
                }
            })
        })
        .any(|root| root.join("system/bridges").is_dir());
    Ok(Config {
        options,
        data_dir,
        prompt: Arc::from(prompt.trim()),
        embedded,
        opcos_detected,
    })
}

fn resolve_classroom_workspace(repo: &Path) -> Result<PathBuf, &'static str> {
    let resolver = repo.join("scripts/academy_paths.py");
    if !resolver.is_file() {
        return Err(
            "Academy workspace resolver is missing. Reinstall the plugin or provide --data-dir.",
        );
    }
    for python in ["python", "python3"] {
        let output = match Command::new(python)
            .arg("-B")
            .arg(&resolver)
            .arg("classroom")
            .env("PYTHONIOENCODING", "utf-8")
            .current_dir(repo)
            .output()
        {
            Ok(output) => output,
            Err(error) if error.kind() == io::ErrorKind::NotFound => continue,
            Err(_) => {
                return Err(
                    "Could not run the Academy workspace resolver. Check Python or provide --data-dir.",
                );
            }
        };
        if !output.status.success() {
            return Err(
                "Could not resolve the classroom workspace. Set WS_AGENT_ACADEMY_TEAM or ACADEMY_WORK, check the workspace README, or provide --data-dir.",
            );
        }
        return parse_resolved_path(&output.stdout);
    }
    Err(
        "Python is required to resolve the classroom workspace. Install Python or provide --data-dir.",
    )
}

fn parse_resolved_path(output: &[u8]) -> Result<PathBuf, &'static str> {
    let invalid = "The Academy workspace resolver returned an invalid path. Check the workspace or provide --data-dir.";
    let text = std::str::from_utf8(output).map_err(|_| invalid)?;
    let mut lines = text.lines();
    let path = PathBuf::from(
        lines
            .next()
            .filter(|line| !line.is_empty())
            .ok_or(invalid)?,
    );
    if lines.next().is_some() || !path.is_absolute() {
        return Err(invalid);
    }
    Ok(path)
}

fn repository(explicit: Option<&Path>) -> Option<PathBuf> {
    if let Some(explicit) = explicit {
        let root = explicit.canonicalize().ok()?;
        return as_repo_root(&root);
    }
    let cwd = std::env::current_dir()
        .ok()
        .and_then(|path| path.canonicalize().ok());
    let binary = std::env::current_exe()
        .ok()
        .and_then(|path| path.canonicalize().ok());
    [cwd, binary]
        .iter()
        .flatten()
        .flat_map(|path| path.ancestors())
        .find_map(as_repo_root)
}

fn as_repo_root(path: &Path) -> Option<PathBuf> {
    if path.join("classroom/Cargo.toml").is_file() {
        return Some(path.to_path_buf());
    }
    (path.file_name().is_some_and(|name| name == "classroom") && path.join("Cargo.toml").is_file())
        .then(|| path.parent().map(Path::to_path_buf))
        .flatten()
}

// Resolve the longest existing prefix before creating anything. This detects redirects
// through existing symlinks or junctions and lets the caller validate a new data directory.
fn resolve_data_dir(target: &Path, repo: &Path, default: &Path) -> io::Result<PathBuf> {
    let absolute = std::path::absolute(target)?;
    if absolute
        .components()
        .any(|component| matches!(component, Component::ParentDir))
    {
        return Err(io::Error::other(
            "data directory contains an unresolved parent component",
        ));
    }
    let target = absolute
        .ancestors()
        .find(|ancestor| ancestor.exists())
        .ok_or_else(|| io::Error::other("data directory has no existing ancestor"))?;
    let path = target
        .canonicalize()?
        .join(absolute.strip_prefix(target).map_err(io::Error::other)?);
    let in_git = path.components().any(
        |component| matches!(component, Component::Normal(name) if name.eq_ignore_ascii_case(".git"))
    );
    if in_git || (path.starts_with(repo) && !path.starts_with(default)) {
        return Err(io::Error::other("data directory overlaps source"));
    }
    Ok(path)
}

fn check_data_mode(directory: &Path, mode: Mode) -> Result<bool, ServeError> {
    let marker = directory.join(".classroom-mode");
    match fs::symlink_metadata(&marker) {
        Ok(metadata) => {
            if !metadata.file_type().is_file()
                || metadata.len() != mode.marker().len() as u64
                || marker.canonicalize()? != marker
                || fs::read(&marker)? != mode.marker()
            {
                return Err(ServeError::DataMode);
            }
            Ok(true)
        }
        Err(error) if error.kind() == io::ErrorKind::NotFound => {
            let sessions = directory.join("sessions");
            match fs::symlink_metadata(&sessions) {
                Ok(metadata) => {
                    if !metadata.file_type().is_dir()
                        || sessions.canonicalize()? != sessions
                        || fs::read_dir(&sessions)?.next().transpose()?.is_some()
                    {
                        return Err(ServeError::DataMode);
                    }
                }
                Err(error) if error.kind() == io::ErrorKind::NotFound => {}
                Err(error) => return Err(error.into()),
            }
            Ok(false)
        }
        Err(error) => Err(error.into()),
    }
}

fn bind_data_mode(directory: &Path, mode: Mode) -> Result<(), ServeError> {
    if !check_data_mode(directory, mode)? {
        let mut marker = tempfile::NamedTempFile::new_in(directory)?;
        marker.write_all(mode.marker())?;
        marker.as_file().sync_all()?;
        marker
            .persist_noclobber(directory.join(".classroom-mode"))
            .map_err(|error| error.error)?;
    }
    Ok(())
}

async fn serve(config: Config) -> Result<(), ServeError> {
    let listener =
        TcpListener::bind(SocketAddrV4::new(Ipv4Addr::LOCALHOST, config.options.port)).await?;
    let port = listener.local_addr()?.port();
    fs::create_dir_all(&config.data_dir)?;
    let data_dir = config.data_dir.canonicalize()?;
    if data_dir != config.data_dir {
        return Err(ServeError::DataMode);
    }
    check_data_mode(&data_dir, config.options.mode)?;
    let ledger = JsonlLedger::open(&data_dir).map_err(io::Error::other)?;
    // The ledger lock serializes binding a new data directory to its first mode.
    bind_data_mode(&data_dir, config.options.mode)?;
    let warnings = ledger.recovery_warnings();
    if warnings > 0 {
        eprintln!("Classroom ledger recovery warnings: {warnings}.");
    }
    let budget = Budget::open(ledger).map_err(io::Error::other)?;
    let store = SessionStore::open(&data_dir, config.prompt)?;
    let engine = config.options.engine();
    let embedded = config.embedded.is_some();
    let (gate, ready): (_, Value) = match config.embedded {
        Some(gate) => (
            gate,
            json!({
                "ready":true,"mode":"embedded","port":port,"api":API_VERSION,
                "build_id":env!("ACADEMY_CLASSROOM_BUILD_ID")
            }),
        ),
        None => {
            let (gate, code) = Gate::standalone(port)?;
            (
                gate,
                json!({
                    "ready":true,"mode":"standalone","port":port,
                    "open_url":format!("http://127.0.0.1:{port}/?t={code}")
                }),
            )
        }
    };
    let state = Arc::new(Runtime {
        store: Mutex::new(store),
        budget,
        engine,
        embedded,
        opcos_detected: config.opcos_detected,
    });
    if embedded {
        drop(tokio::spawn(expire_abandoned(Arc::downgrade(&state))));
    }
    let mut stdout = io::stdout();
    writeln!(stdout, "{ready}")?;
    stdout.flush()?;
    axum::serve(listener, http::router(state, gate)).await?;
    Ok(())
}

async fn expire_abandoned(state: Weak<Runtime>) {
    let mut ticker = tokio::time::interval(Duration::from_secs(2));
    ticker.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Skip);
    let mut last_warning: Option<Instant> = None;
    loop {
        ticker.tick().await;
        let Some(state) = state.upgrade() else {
            return;
        };
        let mut store = state.store.lock().await;
        let now = Instant::now();
        let mut failed = false;
        for session in store.sessions.values_mut() {
            failed |= session.core.expire_steps(&state.budget, now).is_err();
        }
        if failed
            && last_warning
                .is_none_or(|warning| now.duration_since(warning) >= Duration::from_secs(60))
        {
            eprintln!("The classroom server could not close an expired step. It will retry.");
            last_warning = Some(now);
        }
    }
}

#[cfg(test)]
mod workspace_tests {
    use super::{parse_resolved_path, resolve_classroom_workspace};

    #[test]
    fn resolver_output_must_be_one_absolute_utf8_path() {
        let path = std::env::temp_dir().join("academy classroom");
        let output = format!("{}\n", path.display());
        assert_eq!(parse_resolved_path(output.as_bytes()).unwrap(), path);
        assert!(parse_resolved_path(b"relative/path\n").is_err());
        assert!(parse_resolved_path(b"\n").is_err());
        assert!(parse_resolved_path(b"/one\n/two\n").is_err());
        assert!(parse_resolved_path(&[0xff]).is_err());
    }

    #[test]
    fn missing_resolver_fails_without_creating_workspace() {
        let repo = tempfile::tempdir().unwrap();
        assert!(resolve_classroom_workspace(repo.path()).is_err());
        assert!(!repo.path().join("workspaces").exists());
    }
}
