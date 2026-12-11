use classroom_core::{
    budget::{Budget, SessionBudget},
    document::Document,
    ledger::{JsonlLedger, Owner},
    step::{Event, Session},
};
use serde::{de::DeserializeOwned, Deserialize, Serialize};
use std::{
    collections::HashMap,
    fs::{self, File},
    io::{self, BufRead, BufReader, Write},
    path::{Path, PathBuf},
    sync::Arc,
};
use tokio::sync::watch;

#[derive(Clone, Copy, Debug, Deserialize, Eq, PartialEq, Serialize)]
#[serde(rename_all = "lowercase")]
pub(crate) enum SessionMode {
    Tutor,
    Classroom,
}

#[derive(Deserialize, Serialize)]
pub(crate) struct SessionMeta {
    pub(crate) owner: Owner,
    pub(crate) title: String,
    pub(crate) goal: String,
    pub(crate) mode: SessionMode,
    pub(crate) cap: u32,
    #[serde(default)]
    unattributed_at_creation: u32,
}

pub(crate) struct SessionData {
    pub(crate) meta: SessionMeta,
    pub(crate) core: Session,
    pub(crate) budget: SessionBudget,
    pub(crate) document: Option<Document>,
    pub(crate) events: Vec<Event>,
    pub(crate) changes: watch::Sender<u64>,
    path: PathBuf,
    pending_events: Vec<PendingEvents>,
}

struct PendingEvents {
    step: Option<(String, String)>,
    events: Vec<Event>,
}

#[derive(Deserialize, Serialize)]
struct DocumentUpdate {
    raw: String,
    document: Document,
}

pub(crate) struct SessionStore {
    pub(crate) sessions: HashMap<String, SessionData>,
    path: PathBuf,
    prompt: Arc<str>,
}

impl SessionStore {
    pub(crate) fn open(root: &Path, prompt: Arc<str>) -> io::Result<Self> {
        let path = root.canonicalize()?.join("sessions");
        ensure_local_dir(&path)?;
        let mut sessions = HashMap::new();
        for entry in fs::read_dir(&path)? {
            let entry = entry?;
            let name = entry.file_name();
            let Some(id) = name.to_str().filter(|id| session_id_valid(id)) else {
                continue;
            };
            checked_directory(&entry.path())?;
            let data = SessionData::load(entry.path(), prompt.clone())?;
            if data.meta.owner.session_id != id {
                return Err(io::Error::other("session directory and metadata disagree"));
            }
            sessions.insert(id.to_owned(), data);
        }
        Ok(Self {
            sessions,
            path,
            prompt,
        })
    }

    pub(crate) fn create(
        &mut self,
        account: &str,
        title: String,
        goal: String,
        mode: SessionMode,
        budget: &Budget<JsonlLedger>,
    ) -> io::Result<String> {
        let id = format!("s-{:032x}", rand::random::<u128>());
        let owner = Owner {
            account: account.to_owned(),
            session_id: id.clone(),
        };
        let session_budget = budget
            .new_session(owner.clone())
            .map_err(io::Error::other)?;
        let meta = SessionMeta {
            owner,
            title,
            goal,
            mode,
            cap: session_budget.limit(),
            unattributed_at_creation: session_budget.unattributed_at_creation(),
        };
        let path = self.path.join(&id);
        let staging = tempfile::tempdir_in(&self.path)?;
        write_json(&staging.path().join("session.json"), &meta)?;
        if path.try_exists()? {
            return Err(io::Error::new(
                io::ErrorKind::AlreadyExists,
                "session id collision",
            ));
        }
        fs::rename(staging.path(), &path)?;
        self.sessions.insert(
            id.clone(),
            SessionData::new(meta, session_budget, path, self.prompt.clone()),
        );
        Ok(id)
    }

    pub(crate) fn owned(&self, id: &str, account: &str) -> Option<&SessionData> {
        self.sessions
            .get(id)
            .filter(|data| data.meta.owner.account == account)
    }

    pub(crate) fn owned_mut(&mut self, id: &str, account: &str) -> Option<&mut SessionData> {
        self.sessions
            .get_mut(id)
            .filter(|data| data.meta.owner.account == account)
    }
}

impl SessionData {
    fn new(meta: SessionMeta, budget: SessionBudget, path: PathBuf, prompt: Arc<str>) -> Self {
        Self {
            meta,
            core: Session::new(budget.clone(), prompt),
            budget,
            document: None,
            events: Vec::new(),
            changes: watch::channel(0).0,
            path,
            pending_events: Vec::new(),
        }
    }

    fn load(path: PathBuf, prompt: Arc<str>) -> io::Result<Self> {
        let meta: SessionMeta = read_json(&path.join("session.json"))?
            .ok_or_else(|| io::Error::other("missing session metadata"))?;
        let budget = SessionBudget::restore_with_unattributed(
            meta.owner.clone(),
            meta.cap,
            meta.unattributed_at_creation,
        )
        .map_err(io::Error::other)?;
        let mut session = Self::new(meta, budget, path, prompt);
        let journal = session.path.join(".document-pending.json");
        if let Some(update) = read_json(&journal)? {
            session.commit_document(&update)?;
            fs::remove_file(&journal)?;
        }
        let chunks = read_json(&session.path.join("chunks.json"))?;
        session.core.set_document(chunks.clone());
        session.document = chunks;
        if let Some(file) = open_regular(&session.path.join("events.jsonl"))? {
            let mut last = 0;
            for line in BufReader::new(file).lines() {
                let event: Event = serde_json::from_str(&line?).map_err(io::Error::other)?;
                if event.seq <= last {
                    return Err(io::Error::other("session events are out of order"));
                }
                last = event.seq;
                session.events.push(event);
            }
            session.core.restore_last_event_seq(last);
            session.changes.send_replace(last);
        }
        Ok(session)
    }

    pub(crate) fn save_document(&mut self, raw: &[u8], document: Document) -> io::Result<()> {
        let journal = self.path.join(".document-pending.json");
        let update = DocumentUpdate {
            raw: std::str::from_utf8(raw)
                .map_err(io::Error::other)?
                .to_owned(),
            document,
        };
        // Commit the two derived files from the same update, including after a restart.
        write_json(&journal, &update)?;
        self.commit_document(&update)?;
        self.core.set_document(Some(update.document.clone()));
        self.document = Some(update.document);
        fs::remove_file(&journal)?;
        Ok(())
    }

    fn commit_document(&self, update: &DocumentUpdate) -> io::Result<()> {
        write_atomic(&self.path.join("document.md"), |file| {
            file.write_all(update.raw.as_bytes())
        })?;
        write_json(&self.path.join("chunks.json"), &update.document)
    }

    pub(crate) fn save_events(
        &mut self,
        events: &[Event],
        step: Option<(String, String)>,
    ) -> io::Result<()> {
        if !events.is_empty() {
            self.pending_events.push(PendingEvents {
                step,
                events: events.to_vec(),
            });
        }
        self.flush_events()
    }

    pub(crate) fn has_unpublished(&self, step_id: &str) -> bool {
        self.pending_events
            .iter()
            .any(|entry| entry.step.as_ref().is_some_and(|(step, _)| step == step_id))
    }

    pub(crate) fn retry_events(
        &mut self,
        step_id: &str,
        request_id: &str,
    ) -> io::Result<Option<Vec<Event>>> {
        let events = self
            .pending_events
            .iter()
            .find(|entry| {
                entry
                    .step
                    .as_ref()
                    .is_some_and(|(step, request)| step == step_id && request == request_id)
            })
            .map(|entry| entry.events.clone());
        if events.is_some() {
            self.flush_events()?;
        }
        Ok(events)
    }

    fn flush_events(&mut self) -> io::Result<()> {
        if self.pending_events.is_empty() {
            return Ok(());
        }
        write_atomic(&self.path.join("events.jsonl"), |file| {
            let pending = self.pending_events.iter().flat_map(|entry| &entry.events);
            for event in self.events.iter().chain(pending) {
                serde_json::to_writer(&mut *file, event).map_err(io::Error::other)?;
                file.write_all(b"\n")?;
            }
            Ok(())
        })?;
        self.events
            .extend(self.pending_events.drain(..).flat_map(|entry| entry.events));
        if let Some(last) = self.events.last() {
            self.changes.send_replace(last.seq);
        }
        Ok(())
    }
}

fn session_id_valid(id: &str) -> bool {
    id.strip_prefix("s-")
        .is_some_and(|hex| hex.len() == 32 && hex.bytes().all(|byte| byte.is_ascii_hexdigit()))
}

pub(crate) fn ensure_local_dir(path: &Path) -> io::Result<()> {
    match fs::create_dir(path) {
        Ok(()) => Ok(()),
        Err(error) if error.kind() == io::ErrorKind::AlreadyExists => checked_directory(path),
        Err(error) => Err(error),
    }
}

fn checked_directory(path: &Path) -> io::Result<()> {
    if fs::symlink_metadata(path)?.file_type().is_dir() && path.canonicalize()? == path {
        Ok(())
    } else {
        Err(io::Error::other(
            "classroom directory must not redirect outside the data directory",
        ))
    }
}

fn open_regular(path: &Path) -> io::Result<Option<File>> {
    match fs::symlink_metadata(path) {
        Ok(metadata) if metadata.file_type().is_file() => File::open(path).map(Some),
        Ok(_) => Err(io::Error::other("classroom data file must be regular")),
        Err(error) if error.kind() == io::ErrorKind::NotFound => Ok(None),
        Err(error) => Err(error),
    }
}

fn read_json<T: DeserializeOwned>(path: &Path) -> io::Result<Option<T>> {
    open_regular(path)?
        .map(|file| serde_json::from_reader(BufReader::new(file)).map_err(io::Error::other))
        .transpose()
}

fn write_json(path: &Path, value: &impl Serialize) -> io::Result<()> {
    write_atomic(path, |file| {
        serde_json::to_writer(&mut *file, value).map_err(io::Error::other)?;
        file.write_all(b"\n")
    })
}

fn write_atomic(path: &Path, write: impl FnOnce(&mut File) -> io::Result<()>) -> io::Result<()> {
    let parent = path
        .parent()
        .ok_or_else(|| io::Error::other("classroom data file needs a parent directory"))?;
    checked_directory(parent)?;
    let mut temporary = tempfile::NamedTempFile::new_in(parent)?;
    write(temporary.as_file_mut())?;
    temporary.as_file().sync_all()?;
    temporary.persist(path).map_err(|error| error.error)?;
    Ok(())
}
