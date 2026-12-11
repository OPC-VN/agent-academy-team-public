use classroom_core::budget::{Budget, SessionBudget, Settings};
use classroom_core::ledger::{
    Date, JsonlLedger, LedgerError, LedgerOutcome, LedgerRecord, LedgerStore, Owner, Purpose,
};
use std::{error::Error, fs, path::Path};

const EARLIER: &str = "2026-12-03";
const NEWEST: &str = "2026-12-04";

fn row(day: &str, suffix: &str) -> Result<LedgerRecord, Box<dyn Error>> {
    Ok(LedgerRecord {
        ts: format!("{day}T09:00:00+07:00[+07:00]").parse()?,
        owner: Owner {
            account: "example-account".into(),
            session_id: "example-session".into(),
        },
        step_id: format!("step-{suffix}"),
        request_id: format!("request-{suffix}"),
        purpose: Purpose::TutorAnswer,
        role_id: "tutor".into(),
        outcome: LedgerOutcome::default(),
    })
}

fn written_row(root: &Path, day: &str, suffix: &str) -> Result<LedgerRecord, Box<dyn Error>> {
    let record = row(day, suffix)?;
    JsonlLedger::open(root)?.append(record.clone())?;
    Ok(record)
}

#[test]
fn truncated_last_line_quarantined_and_counted() -> Result<(), Box<dyn Error>> {
    let temp = tempfile::tempdir()?;
    let root = temp.path();
    let intact = written_row(root, NEWEST, "intact")?;
    let path = root.join("ledger").join(format!("{NEWEST}.jsonl"));
    let mut content = fs::read(&path)?;
    let partial = b"{\"ts\":\"2026-12-04T09:00";
    content.extend_from_slice(partial);
    fs::write(&path, content)?;

    let day: Date = NEWEST.parse()?;
    for _ in 0..2 {
        let ledger = JsonlLedger::open(root)?;
        assert_eq!(ledger.count_day(day), 2);
        assert_eq!(ledger.count_session(&intact.owner), 2);
        assert_eq!(ledger.recovery_warnings(), 1);
        assert!(ledger.has_request(&intact.request_id));
    }

    let mut archived = fs::read_dir(root.join("ledger/quarantine"))?;
    let entry = archived.next().ok_or("missing quarantined row")??;
    assert!(archived.next().is_none());
    assert_eq!(fs::read(entry.path())?, partial);

    let persisted = fs::read_to_string(&path)?;
    let mut lines = persisted.lines();
    let first: LedgerRecord = serde_json::from_str(lines.next().ok_or("missing intact row")?)?;
    assert_eq!(first.request_id, intact.request_id);
    let second: serde_json::Value =
        serde_json::from_str(lines.next().ok_or("missing recovery warning")?)?;
    assert_eq!(second["event"], "ledger_tail_quarantined");
    assert!(lines.next().is_none());
    Ok(())
}

#[test]
fn unattributed_tail_debits_old_sessions_and_spares_new_sessions() -> Result<(), Box<dyn Error>> {
    let temp = tempfile::tempdir()?;
    let root = temp.path();
    let owner = row(NEWEST, "unused")?.owner;
    let ledger = JsonlLedger::open(root)?;
    drop(ledger);
    fs::write(root.join("ledger").join(format!("{NEWEST}.jsonl")), b"{")?;
    let budget = Budget::open(JsonlLedger::open(root)?)?;
    budget.update_settings(Settings {
        max_model_turns_per_session: 1,
        ..Settings::default()
    })?;
    let old = SessionBudget::restore(owner.clone(), 1)?;
    assert_eq!(budget.used_in_session(&old)?, 1);
    let new = budget.new_session(Owner {
        session_id: "new-session".into(),
        ..owner
    })?;
    assert_eq!(new.limit(), 1);
    assert_eq!(budget.used_in_session(&new)?, 0);
    assert_eq!(budget.used_on(NEWEST.parse()?)?, 1);
    Ok(())
}

#[test]
fn fully_decodable_unterminated_row_retains_owner_and_step() -> Result<(), Box<dyn Error>> {
    let temp = tempfile::tempdir()?;
    let root = temp.path();
    let intact = written_row(root, NEWEST, "intact")?;
    let recovered = row(NEWEST, "recovered")?;
    let path = root.join("ledger").join(format!("{NEWEST}.jsonl"));
    let mut content = fs::read(&path)?;
    content.extend(serde_json::to_vec(&recovered)?);
    fs::write(path, content)?;

    let mut ledger = JsonlLedger::open(root)?;
    assert!(ledger.has_request(&recovered.request_id));
    assert_eq!(ledger.step_owner(&recovered.step_id), Some(&intact.owner));
    ledger.append(row(NEWEST, "after-recovery")?)?;
    drop(ledger);

    let ledger = JsonlLedger::open(root)?;
    assert_eq!(ledger.count_day(NEWEST.parse()?), 3);
    assert_eq!(ledger.count_session(&intact.owner), 3);
    assert_eq!(
        ledger.count_session(&Owner {
            account: "another-account".into(),
            session_id: "another-session".into(),
        }),
        0
    );
    Ok(())
}

#[test]
fn old_unterminated_row_still_prevents_opening() -> Result<(), Box<dyn Error>> {
    let temp = tempfile::tempdir()?;
    let root = temp.path();
    written_row(root, NEWEST, "intact")?;
    let older = root.join("ledger").join(format!("{EARLIER}.jsonl"));
    fs::write(&older, b"{")?;

    assert!(matches!(
        JsonlLedger::open(root),
        Err(LedgerError::InvalidRecordSize)
    ));
    assert_eq!(fs::read(older)?, b"{");
    assert!(!root.join("ledger/quarantine").exists());
    Ok(())
}

#[test]
fn newline_terminated_bad_row_prevents_later_recovery() -> Result<(), Box<dyn Error>> {
    let temp = tempfile::tempdir()?;
    let root = temp.path();
    written_row(root, NEWEST, "intact")?;
    let path = root.join("ledger").join(format!("{NEWEST}.jsonl"));
    let mut content = fs::read(&path)?;
    content.extend_from_slice(b"{\"truncated\"\n{\"tail");
    fs::write(&path, &content)?;

    assert!(matches!(JsonlLedger::open(root), Err(LedgerError::Json(_))));
    assert_eq!(fs::read(path)?, content);
    assert!(!root.join("ledger/quarantine").exists());
    Ok(())
}

#[test]
fn resumes_recovery_when_the_quarantine_copy_was_already_written() -> Result<(), Box<dyn Error>> {
    let temp = tempfile::tempdir()?;
    let root = temp.path();
    written_row(root, NEWEST, "intact")?;
    let path = root.join("ledger").join(format!("{NEWEST}.jsonl"));
    let mut content = fs::read(&path)?;
    let offset = content.len();
    let partial = b"{\"tail";
    content.extend_from_slice(partial);
    fs::write(&path, content)?;
    let quarantine = root.join("ledger/quarantine");
    fs::create_dir(&quarantine)?;
    fs::write(
        quarantine.join(format!("{NEWEST}-{offset}.partial")),
        partial,
    )?;

    let ledger = JsonlLedger::open(root)?;
    assert_eq!(ledger.count_day(NEWEST.parse()?), 2);
    assert_eq!(fs::read_dir(quarantine)?.count(), 1);
    Ok(())
}
