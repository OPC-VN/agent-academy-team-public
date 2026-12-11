use crate::budget::Settings;
use jiff::ZonedDateTime;
use serde::{Deserialize, Serialize};
use std::{
    collections::HashMap,
    fs::{self, File, OpenOptions},
    io::{self, BufRead, BufReader, Read, Write},
    path::{Path, PathBuf},
};

pub use jiff::civil::Date;
const MAX_RECORD_BYTES: u64 = 8192;

#[derive(Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
enum RecoveryEvent {
    LedgerTailQuarantined,
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct RecoveryWarning {
    event: RecoveryEvent,
    offset: u64,
}

#[derive(Deserialize)]
#[serde(untagged)]
enum JournalRow {
    Warning(RecoveryWarning),
    Reservation(Box<LedgerRecord>),
}

#[derive(Clone, Debug, Serialize, Deserialize, Eq, PartialEq, Hash)]
pub struct Owner {
    pub account: String,
    pub session_id: String,
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Purpose {
    TutorAnswer,
    Outline,
    ScriptBatch,
    RoleUtterance,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct LedgerRecord {
    pub ts: ZonedDateTime,
    #[serde(flatten)]
    pub owner: Owner,
    pub step_id: String,
    pub request_id: String,
    pub purpose: Purpose,
    pub role_id: String,
    #[serde(flatten, default)]
    pub outcome: LedgerOutcome,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct LedgerOutcome {
    pub ok: Option<bool>,
    pub tool_used: Option<bool>,
    pub duration_ms: Option<u64>,
    pub model: Option<String>,
    pub tokens_in: Option<u64>,
    pub tokens_out: Option<u64>,
    pub error_code: Option<String>,
}

#[derive(Serialize)]
struct OutcomeEntry<'a> {
    request_id: &'a str,
    #[serde(flatten)]
    outcome: &'a LedgerOutcome,
}

#[derive(Debug, thiserror::Error)]
pub enum LedgerError {
    #[error("ledger I/O failed: {0}")]
    Io(#[from] io::Error),
    #[error("ledger JSON is invalid: {0}")]
    Json(#[from] serde_json::Error),
    #[error("ledger record was truncated or exceeded its limit")]
    InvalidRecordSize,
    #[error("invalid ledger day or timestamp")]
    InvalidDay,
    #[error("duplicate ledger request")]
    Duplicate,
    #[error("ledger step has conflicting owners")]
    OwnershipConflict,
    #[error("ledger unavailable after a write failure")]
    WriteFailed,
    #[error("this ledger does not persist outcomes")]
    OutcomeUnsupported,
    #[error("ledger outcome does not have a matching reservation")]
    UnknownRequest,
    #[error("ledger outcome conflicts with a previous outcome")]
    OutcomeConflict,
}

pub trait LedgerStore {
    fn count_day(&self, day: Date) -> u32;
    fn count_session(&self, owner: &Owner) -> u32;
    fn unattributed_turns(&self) -> u32 {
        0
    }
    fn has_request(&self, request_id: &str) -> bool;
    fn step_owner(&self, step_id: &str) -> Option<&Owner>;
    fn append(&mut self, record: LedgerRecord) -> Result<(), LedgerError>;

    /// Persist an outcome for an existing reservation without counting another turn.
    fn save_outcome(
        &mut self,
        _request_id: &str,
        _outcome: &LedgerOutcome,
    ) -> Result<(), LedgerError> {
        Err(LedgerError::OutcomeUnsupported)
    }
    fn load_settings(&self) -> Result<Option<Settings>, LedgerError>;
    fn save_settings(&mut self, settings: &Settings) -> Result<(), LedgerError>;
}

#[derive(Default)]
struct Index {
    days: HashMap<Date, u32>,
    sessions: HashMap<Owner, u32>,
    unattributed_turns: u32,
    recovery_warnings: usize,
    requests: std::collections::HashSet<String>,
    steps: HashMap<String, Owner>,
}

impl Index {
    fn verify(&self, record: &LedgerRecord) -> Result<(), LedgerError> {
        if self.requests.contains(&record.request_id) {
            return Err(LedgerError::Duplicate);
        }
        if self
            .steps
            .get(&record.step_id)
            .is_some_and(|owner| owner != &record.owner)
        {
            return Err(LedgerError::OwnershipConflict);
        }
        Ok(())
    }

    fn add(&mut self, record: LedgerRecord) {
        self.add_day(record.ts.date());
        let sessions = self.sessions.entry(record.owner.clone()).or_default();
        *sessions = sessions.saturating_add(1);
        self.steps.entry(record.step_id).or_insert(record.owner);
        self.requests.insert(record.request_id);
    }

    fn add_day(&mut self, day: Date) {
        let count = self.days.entry(day).or_default();
        *count = count.saturating_add(1);
    }

    fn load_reservation(&mut self, day: Date, record: LedgerRecord) -> Result<(), LedgerError> {
        if record.ts.date() != day {
            return Err(LedgerError::InvalidDay);
        }
        self.verify(&record)?;
        self.add(record);
        Ok(())
    }

    fn load_recovery(&mut self, day: Date, partial: &[u8]) -> Result<(), LedgerError> {
        if let Ok(record) = serde_json::from_slice(partial) {
            self.load_reservation(day, record)?;
        } else {
            self.add_day(day);
            // The lost row may belong to any session. Charging each session avoids reducing
            // its used quota when the owner cannot be reconstructed.
            self.unattributed_turns = self.unattributed_turns.saturating_add(1);
        }
        self.recovery_warnings += 1;
        Ok(())
    }
}

pub struct JsonlLedger {
    root: PathBuf,
    index: Index,
    write_failed: bool,
    // A second process must not load an out-of-date index for the same data directory.
    _lock: File,
}

impl JsonlLedger {
    pub fn open(root: impl AsRef<Path>) -> Result<Self, LedgerError> {
        let root = root.as_ref().to_path_buf();
        let folder = root.join("ledger");
        check_path(&root, true)?;
        check_path(&folder, true)?;
        fs::create_dir_all(&folder)?;
        let lock_path = folder.join(".lock");
        check_path(&lock_path, false)?;
        let lock = OpenOptions::new()
            .read(true)
            .write(true)
            .create(true)
            .truncate(false)
            .open(lock_path)?;
        lock.try_lock().map_err(io::Error::from)?;

        let mut files = Vec::new();
        for entry in fs::read_dir(&folder)? {
            let entry = entry?;
            let path = entry.path();
            if path.extension().is_none_or(|value| value != "jsonl") {
                continue;
            }
            check_path(&path, false)?;
            let day = path
                .file_stem()
                .and_then(|value| value.to_str())
                .and_then(|value| {
                    value
                        .parse::<Date>()
                        .ok()
                        .filter(|day| day.to_string() == value)
                })
                .ok_or(LedgerError::InvalidDay)?;
            files.push((day, path));
        }
        files.sort_unstable_by_key(|(day, _)| *day);

        let mut index = Index::default();
        if let Some(((latest_day, latest_path), previous)) = files.split_last() {
            let quarantine = folder.join("quarantine");
            for (day, path) in previous {
                read_records(path, *day, &quarantine, false, &mut index)?;
            }
            read_records(latest_path, *latest_day, &quarantine, true, &mut index)?;
        }

        Ok(Self {
            root,
            index,
            write_failed: false,
            _lock: lock,
        })
    }

    /// Number of persistent warnings for ledger tails recovered after an interrupted write.
    pub fn recovery_warnings(&self) -> usize {
        self.index.recovery_warnings
    }
}

fn read_records(
    path: &Path,
    day: Date,
    quarantine: &Path,
    recover_tail: bool,
    index: &mut Index,
) -> Result<(), LedgerError> {
    let mut reader = BufReader::new(File::open(path)?);
    let mut bytes = Vec::new();
    let mut offset = 0;
    loop {
        bytes.clear();
        let read = reader
            .by_ref()
            .take(MAX_RECORD_BYTES + 1)
            .read_until(b'\n', &mut bytes)?;
        if read == 0 {
            return Ok(());
        }
        if read as u64 > MAX_RECORD_BYTES {
            return Err(LedgerError::InvalidRecordSize);
        }
        if bytes.last() != Some(&b'\n') {
            if !recover_tail || read as u64 == MAX_RECORD_BYTES {
                return Err(LedgerError::InvalidRecordSize);
            }
            index.load_recovery(day, &bytes)?;
            drop(reader);
            return quarantine_tail(path, day, quarantine, offset, &bytes);
        }
        match serde_json::from_slice(&bytes)? {
            JournalRow::Reservation(record) => index.load_reservation(day, *record)?,
            JournalRow::Warning(warning) => {
                if warning.offset != offset {
                    return Err(LedgerError::InvalidRecordSize);
                }
                let partial = read_quarantine(quarantine, day, offset)?;
                index.load_recovery(day, &partial)?;
            }
        }
        offset += read as u64;
    }
}

fn quarantine_tail(
    source: &Path,
    day: Date,
    quarantine: &Path,
    offset: u64,
    partial: &[u8],
) -> Result<(), LedgerError> {
    let parent = source
        .parent()
        .ok_or_else(|| io::Error::other("ledger file has no directory"))?;
    check_path(quarantine, true)?;
    fs::create_dir_all(quarantine)?;
    sync_directory(parent)?;
    let archived = quarantine.join(format!("{day}-{offset}.partial"));
    if check_path(&archived, false)? {
        // Recovery may have stopped after saving the copy but before replacing the journal.
        if read_quarantine(quarantine, day, offset)? != partial {
            return Err(LedgerError::InvalidRecordSize);
        }
    } else {
        let mut pending = tempfile::NamedTempFile::new_in(quarantine)?;
        pending.write_all(partial)?;
        pending.as_file().sync_all()?;
        pending
            .persist_noclobber(archived)
            .map_err(|error| error.error)?;
    }
    sync_directory(quarantine)?;

    let mut replacement = tempfile::NamedTempFile::new_in(parent)?;
    {
        let mut prefix = File::open(source)?.take(offset);
        if io::copy(&mut prefix, &mut replacement)? != offset {
            return Err(LedgerError::InvalidRecordSize);
        }
    }
    let warning = RecoveryWarning {
        event: RecoveryEvent::LedgerTailQuarantined,
        offset,
    };
    serde_json::to_writer(&mut replacement, &warning)?;
    replacement.write_all(b"\n")?;
    replacement.as_file().sync_all()?;
    // Replacing the daily file atomically keeps a single debit on either side of a restart.
    replacement.persist(source).map_err(|error| error.error)?;
    sync_directory(parent)?;
    Ok(())
}

fn read_quarantine(folder: &Path, day: Date, offset: u64) -> Result<Vec<u8>, LedgerError> {
    check_path(folder, true)?;
    let path = folder.join(format!("{day}-{offset}.partial"));
    check_path(&path, false)?;
    let mut bytes = Vec::new();
    File::open(path)?
        .take(MAX_RECORD_BYTES)
        .read_to_end(&mut bytes)?;
    if bytes.is_empty() || bytes.len() as u64 >= MAX_RECORD_BYTES || bytes.contains(&b'\n') {
        return Err(LedgerError::InvalidRecordSize);
    }
    Ok(bytes)
}

#[cfg(unix)]
fn sync_directory(path: &Path) -> io::Result<()> {
    File::open(path)?.sync_all()
}

#[cfg(not(unix))]
fn sync_directory(_path: &Path) -> io::Result<()> {
    Ok(())
}

fn check_path(path: &Path, directory: bool) -> io::Result<bool> {
    let metadata = match fs::symlink_metadata(path) {
        Ok(metadata) => metadata,
        Err(error) if error.kind() == io::ErrorKind::NotFound => return Ok(false),
        Err(error) => return Err(error),
    };
    #[cfg(windows)]
    {
        use std::os::windows::fs::MetadataExt;
        const FILE_ATTRIBUTE_REPARSE_POINT: u32 = 0x400;
        if metadata.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0 {
            return Err(io::Error::other("ledger path must not be a reparse point"));
        }
    }
    let kind = metadata.file_type();
    if (directory && kind.is_dir()) || (!directory && kind.is_file()) {
        Ok(true)
    } else {
        Err(io::Error::other(
            "ledger path must be an ordinary file or directory",
        ))
    }
}

fn outcome_key(request_id: &str) -> String {
    // A lowercase Base32 key preserves case-sensitive IDs on Windows and stays below
    // the filename limit for the longest contract ID.
    const ALPHABET: &[u8; 32] = b"abcdefghijklmnopqrstuvwxyz234567";
    let mut key = String::with_capacity((request_id.len() * 8).div_ceil(5));
    let mut buffer = 0_u16;
    let mut bits = 0;
    for byte in request_id.bytes() {
        buffer = (buffer << 8) | u16::from(byte);
        bits += 8;
        while bits >= 5 {
            bits -= 5;
            key.push(char::from(ALPHABET[usize::from((buffer >> bits) & 31)]));
        }
    }
    if bits != 0 {
        key.push(char::from(
            ALPHABET[usize::from((buffer << (5 - bits)) & 31)],
        ));
    }
    key
}

impl LedgerStore for JsonlLedger {
    fn count_day(&self, day: Date) -> u32 {
        self.index.days.get(&day).copied().unwrap_or_default()
    }

    fn count_session(&self, owner: &Owner) -> u32 {
        self.index
            .sessions
            .get(owner)
            .copied()
            .unwrap_or_default()
            .saturating_add(self.index.unattributed_turns)
    }

    fn unattributed_turns(&self) -> u32 {
        self.index.unattributed_turns
    }

    fn has_request(&self, request_id: &str) -> bool {
        self.index.requests.contains(request_id)
    }

    fn step_owner(&self, step_id: &str) -> Option<&Owner> {
        self.index.steps.get(step_id)
    }

    fn append(&mut self, record: LedgerRecord) -> Result<(), LedgerError> {
        if self.write_failed {
            return Err(LedgerError::WriteFailed);
        }
        self.index.verify(&record)?;
        let mut bytes = serde_json::to_vec(&record)?;
        bytes.push(b'\n');
        if bytes.len() as u64 > MAX_RECORD_BYTES {
            return Err(LedgerError::InvalidRecordSize);
        }
        let path = self
            .root
            .join("ledger")
            .join(format!("{}.jsonl", record.ts.date()));
        check_path(&path, false)?;
        let mut file = OpenOptions::new().create(true).append(true).open(path)?;
        if let Err(error) = file
            .write_all(&bytes)
            .and_then(|()| file.flush())
            .and_then(|()| file.sync_data())
        {
            // A partial record must never be followed by a second write or counted as an accepted reservation.
            self.write_failed = true;
            return Err(error.into());
        }
        self.index.add(record);
        Ok(())
    }

    fn save_outcome(
        &mut self,
        request_id: &str,
        outcome: &LedgerOutcome,
    ) -> Result<(), LedgerError> {
        if request_id.is_empty() || request_id.len() > 128 || !self.has_request(request_id) {
            return Err(LedgerError::UnknownRequest);
        }
        if self.write_failed {
            return Err(LedgerError::WriteFailed);
        }
        let mut bytes = serde_json::to_vec(&OutcomeEntry {
            request_id,
            outcome,
        })?;
        bytes.push(b'\n');
        if bytes.len() as u64 > MAX_RECORD_BYTES {
            return Err(LedgerError::InvalidRecordSize);
        }

        let ledger = self.root.join("ledger");
        let folder = ledger.join("outcomes");
        check_path(&ledger, true)?;
        check_path(&folder, true)?;
        fs::create_dir_all(&folder)?;
        sync_directory(&ledger)?;
        // The full path can cross Windows' short-path limit even when the filename does not.
        let folder = folder.canonicalize()?;
        let path = folder.join(format!("turn-{}.json", outcome_key(request_id)));
        if check_path(&path, false)? {
            let mut saved = Vec::new();
            File::open(path)?
                .take(MAX_RECORD_BYTES + 1)
                .read_to_end(&mut saved)?;
            if saved != bytes {
                return Err(LedgerError::OutcomeConflict);
            }
            return Ok(());
        }

        let mut pending = tempfile::NamedTempFile::new_in(&folder)?;
        pending.write_all(&bytes)?;
        pending.as_file().sync_all()?;
        pending
            .persist_noclobber(path)
            .map_err(|error| error.error)?;
        sync_directory(&folder)?;
        Ok(())
    }

    fn load_settings(&self) -> Result<Option<Settings>, LedgerError> {
        let path = self.root.join("settings.json");
        check_path(&path, false)?;
        match File::open(path) {
            Ok(file) => Ok(Some(serde_json::from_reader(BufReader::new(file))?)),
            Err(error) if error.kind() == io::ErrorKind::NotFound => Ok(None),
            Err(error) => Err(error.into()),
        }
    }

    fn save_settings(&mut self, settings: &Settings) -> Result<(), LedgerError> {
        let path = self.root.join("settings.json");
        check_path(&path, false)?;
        let mut pending = tempfile::NamedTempFile::new_in(&self.root)?;
        serde_json::to_writer_pretty(pending.as_file_mut(), settings)?;
        pending.as_file_mut().write_all(b"\n")?;
        pending.as_file().sync_all()?;
        pending.persist(path).map_err(|error| error.error)?;
        Ok(())
    }
}
