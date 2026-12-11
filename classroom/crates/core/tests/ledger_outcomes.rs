use classroom_core::ledger::{
    JsonlLedger, LedgerError, LedgerOutcome, LedgerRecord, LedgerStore, Owner, Purpose,
};
use std::{error::Error, fs};

fn record(id: &str) -> Result<LedgerRecord, Box<dyn Error>> {
    Ok(LedgerRecord {
        ts: "2026-12-04T09:00:00+07:00[+07:00]".parse()?,
        owner: Owner {
            account: "example-account".into(),
            session_id: "example-session".into(),
        },
        step_id: "example-step".into(),
        request_id: id.into(),
        purpose: Purpose::TutorAnswer,
        role_id: "tutor".into(),
        outcome: LedgerOutcome::default(),
    })
}

#[test]
fn outcome_is_durable_idempotent_and_does_not_debit_again() -> Result<(), Box<dyn Error>> {
    let temp = tempfile::tempdir()?;
    let root = temp.path();
    let mut ledger = JsonlLedger::open(root)?;
    let turn = record("request-1")?;
    ledger.append(turn.clone())?;
    let outcome = LedgerOutcome {
        ok: Some(false),
        tool_used: Some(true),
        error_code: Some("tool_use_blocked".into()),
        ..LedgerOutcome::default()
    };
    ledger.save_outcome(&turn.request_id, &outcome)?;
    drop(ledger);

    let mut ledger = JsonlLedger::open(root)?;
    ledger.save_outcome(&turn.request_id, &outcome)?;
    assert_eq!(ledger.count_day(turn.ts.date()), 1);
    assert_eq!(ledger.count_session(&turn.owner), 1);
    let mut entries = fs::read_dir(root.join("ledger/outcomes"))?;
    let entry = entries.next().ok_or("missing outcome")??;
    assert!(entries.next().is_none());
    let saved: serde_json::Value = serde_json::from_slice(&fs::read(entry.path())?)?;
    assert_eq!(saved["request_id"], turn.request_id);
    assert_eq!(saved["error_code"], "tool_use_blocked");
    assert_eq!(saved["tool_used"], true);
    assert!(saved.get("text").is_none());
    let modified = LedgerOutcome {
        ok: Some(true),
        ..LedgerOutcome::default()
    };
    assert!(matches!(
        ledger.save_outcome(&turn.request_id, &modified),
        Err(LedgerError::OutcomeConflict)
    ));
    Ok(())
}

#[test]
fn outcomes_have_distinct_keys_on_case_insensitive_filesystems() -> Result<(), Box<dyn Error>> {
    let temp = tempfile::tempdir()?;
    let root = temp.path();
    let mut ledger = JsonlLedger::open(root)?;
    let mixed_case_id = "A".repeat(128);
    let lowercase_id = mixed_case_id.to_ascii_lowercase();
    for id in [&mixed_case_id, &lowercase_id] {
        ledger.append(record(id)?)?;
        ledger.save_outcome(id, &LedgerOutcome::default())?;
    }
    assert_eq!(fs::read_dir(root.join("ledger/outcomes"))?.count(), 2);
    Ok(())
}

#[test]
fn refuses_outcomes_without_a_reservation() -> Result<(), Box<dyn Error>> {
    let temp = tempfile::tempdir()?;
    let mut ledger = JsonlLedger::open(temp.path())?;
    assert!(matches!(
        ledger.save_outcome("missing", &LedgerOutcome::default()),
        Err(LedgerError::UnknownRequest)
    ));
    assert!(!temp.path().join("ledger/outcomes").exists());
    Ok(())
}
