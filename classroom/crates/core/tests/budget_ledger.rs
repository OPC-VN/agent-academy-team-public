use classroom_core::{
    budget::{
        Budget, BudgetError, EngineRequestMeta, Scope, SessionBudget, Settings, SettingsError,
    },
    ledger::{JsonlLedger, LedgerError, LedgerOutcome, LedgerRecord, LedgerStore, Owner, Purpose},
    schema::{validate, SchemaKind},
};
use jiff::ZonedDateTime;
use std::{
    error::Error,
    fs,
    sync::{Arc, Barrier},
    time::Duration,
};

fn owner(account: &str, session: &str) -> Owner {
    Owner {
        account: account.into(),
        session_id: session.into(),
    }
}

fn request(n: u32, step: &str) -> EngineRequestMeta {
    EngineRequestMeta {
        request_id: format!("request-{n}"),
        step_id: step.into(),
        purpose: Purpose::TutorAnswer,
        role_id: "tutor".into(),
        timeout: Duration::from_secs(10),
    }
}

fn setup() -> Result<(tempfile::TempDir, Budget<JsonlLedger>), Box<dyn Error>> {
    let temp = tempfile::tempdir()?;
    let budget = Budget::open(JsonlLedger::open(temp.path())?)?;
    Ok((temp, budget))
}

fn use_count(path: &std::path::Path) -> Result<(usize, String), Box<dyn Error>> {
    let mut records = String::new();
    for entry in fs::read_dir(path.join("ledger"))? {
        let path = entry?.path();
        if path.extension().is_some_and(|ext| ext == "jsonl") {
            records.push_str(&fs::read_to_string(path)?);
        }
    }
    Ok((records.lines().count(), records))
}

#[test]
fn session_cap_3_blocks_fourth() -> Result<(), Box<dyn Error>> {
    let (_tmp, budget) = setup()?;
    budget.update_settings(Settings {
        max_model_turns_per_session: 3,
        ..Settings::default()
    })?;
    let session = budget.new_session(owner("A", "one"))?;
    for n in 1..=3 {
        budget.reserve(&session, &request(n, "step"))?;
    }
    assert!(matches!(
        budget.reserve(&session, &request(4, "step")),
        Err(BudgetError::Exhausted {
            scope: Scope::Session,
            used: 3,
            cap: 3
        })
    ));
    assert_eq!(budget.used_in_session(&session)?, 3);
    Ok(())
}

#[test]
fn daily_cap_counts_across_sessions() -> Result<(), Box<dyn Error>> {
    let (_tmp, budget) = setup()?;
    budget.update_settings(Settings {
        max_model_turns_per_day: 1,
        ..Settings::default()
    })?;
    let a = budget.new_session(owner("A", "one"))?;
    let b = budget.new_session(owner("B", "two"))?;
    budget.reserve(&a, &request(1, "step-a"))?;
    assert!(matches!(
        budget.reserve(&b, &request(2, "step-b")),
        Err(BudgetError::Exhausted {
            scope: Scope::Day,
            used: 1,
            cap: 1
        })
    ));
    assert_eq!(budget.used_today()?, 1);
    Ok(())
}

#[test]
fn settings_out_of_range_rejected() -> Result<(), Box<dyn Error>> {
    let (_tmp, budget) = setup()?;
    for value in [0, 201] {
        let settings = Settings {
            max_model_turns_per_session: value,
            ..Settings::default()
        };
        assert!(matches!(
            budget.update_settings(settings),
            Err(BudgetError::InvalidSettings(SettingsError::OutOfRange {
                field: "max_model_turns_per_session"
            }))
        ));
    }
    for value in [0, 1001] {
        let settings = Settings {
            max_model_turns_per_day: value,
            ..Settings::default()
        };
        assert!(matches!(
            budget.update_settings(settings),
            Err(BudgetError::InvalidSettings(SettingsError::OutOfRange {
                field: "max_model_turns_per_day"
            }))
        ));
    }
    assert!(validate(
        SchemaKind::Settings,
        &serde_json::to_value(budget.settings()?)?
    )
    .is_ok());
    assert!(SessionBudget::restore(owner("A", "one"), 0).is_err());
    Ok(())
}

#[test]
fn failed_turn_still_counts() -> Result<(), Box<dyn Error>> {
    let (tmp, budget) = setup()?;
    let alice = owner("A", "one");
    let session = budget.new_session(alice.clone())?;
    let req = request(1, "step");
    budget.reserve(&session, &req)?;
    // Closing without a result represents failure or a cancelled turn.
    budget.close_step(&alice, "step")?;
    assert!(matches!(
        budget.accept_result(&alice, "step", "request-1"),
        Err(BudgetError::Stale)
    ));
    assert!(matches!(
        budget.reserve(&session, &request(2, "step")),
        Err(BudgetError::Stale)
    ));
    assert_eq!(budget.used_in_session(&session)?, 1);
    assert_eq!(use_count(tmp.path())?.0, 1);
    Ok(())
}

#[test]
fn result_for_unknown_or_repeated_request_rejected() -> Result<(), Box<dyn Error>> {
    let (tmp, budget) = setup()?;
    let alice = owner("A", "one");
    let session = budget.new_session(alice.clone())?;
    let req = request(1, "step");
    assert!(matches!(
        budget.accept_result(&alice, "step", "unknown"),
        Err(BudgetError::NotFound)
    ));
    budget.reserve(&session, &req)?;
    assert!(matches!(
        budget.reserve(&session, &req),
        Err(BudgetError::DuplicateRequest)
    ));
    assert!(matches!(
        budget.accept_result(&alice, "step", "unknown"),
        Err(BudgetError::Stale)
    ));
    budget.reserve(&session, &request(2, "step-alt"))?;
    assert!(matches!(
        budget.accept_result(&alice, "step-alt", "request-1"),
        Err(BudgetError::Stale)
    ));
    budget.accept_result(&alice, "step", "request-1")?;
    assert!(matches!(
        budget.accept_result(&alice, "step", "request-1"),
        Err(BudgetError::Stale)
    ));
    assert_eq!(use_count(tmp.path())?.0, 2);
    Ok(())
}

#[test]
fn concurrent_last_turn_only_one_wins() -> Result<(), Box<dyn Error>> {
    let (tmp, budget) = setup()?;
    budget.update_settings(Settings {
        max_model_turns_per_session: 1,
        ..Settings::default()
    })?;
    let session = budget.new_session(owner("A", "one"))?;
    let budget = Arc::new(budget);
    let barrier = Arc::new(Barrier::new(16));
    let jobs: Vec<_> = (1..=16)
        .map(|n| {
            let barrier = Arc::clone(&barrier);
            let budget = Arc::clone(&budget);
            let session = session.clone();
            std::thread::spawn(move || {
                barrier.wait();
                budget.reserve(&session, &request(n, "step"))
            })
        })
        .collect();
    let mut wins = 0;
    for job in jobs {
        match job.join().map_err(|_| "thread panicked")? {
            Ok(()) => wins += 1,
            Err(BudgetError::Exhausted {
                scope: Scope::Session,
                used: 1,
                cap: 1,
            }) => {}
            Err(error) => return Err(error.into()),
        }
    }
    assert_eq!(wins, 1);
    let (count, raw) = use_count(tmp.path())?;
    assert_eq!(count, 1);
    assert!(!raw.contains("prompt"));
    let record: serde_json::Value = serde_json::from_str(raw.trim())?;
    assert!(record.get("ok").is_some_and(serde_json::Value::is_null));
    assert!(record
        .get("tool_used")
        .is_some_and(serde_json::Value::is_null));
    Ok(())
}

#[test]
fn day_cap_lowered_applies_immediately() -> Result<(), Box<dyn Error>> {
    let (tmp, budget) = setup()?;
    let a = budget.new_session(owner("A", "one"))?;
    budget.reserve(&a, &request(1, "step"))?;
    budget.update_settings(Settings {
        max_model_turns_per_session: 1,
        max_model_turns_per_day: 1,
    })?;
    assert_eq!(a.limit(), 40);
    assert_eq!(budget.new_session(owner("B", "two"))?.limit(), 1);
    assert!(matches!(
        budget.reserve(&a, &request(2, "step")),
        Err(BudgetError::Exhausted {
            scope: Scope::Day,
            used: 1,
            cap: 1
        })
    ));
    budget.update_settings(Settings {
        max_model_turns_per_session: 3,
        max_model_turns_per_day: 2,
    })?;
    budget.reserve(&a, &request(2, "step"))?;
    drop(budget);
    let reopened = Budget::open(JsonlLedger::open(tmp.path())?)?;
    assert_eq!(reopened.settings()?.max_model_turns_per_day, 2);
    assert_eq!(reopened.used_in_session(&a)?, 2);
    assert!(matches!(
        reopened.accept_result(&owner("A", "one"), "step", "request-2"),
        Err(BudgetError::Stale)
    ));
    Ok(())
}

#[test]
fn late_result_after_timeout_is_stale() -> Result<(), Box<dyn Error>> {
    let (_tmp, budget) = setup()?;
    let alice = owner("A", "one");
    let session = budget.new_session(alice.clone())?;
    let mut req = request(1, "step");
    req.timeout = Duration::from_millis(1);
    budget.reserve(&session, &req)?;
    std::thread::sleep(Duration::from_millis(20));
    assert!(matches!(
        budget.accept_result(&alice, "step", "request-1"),
        Err(BudgetError::Stale)
    ));
    assert_eq!(budget.used_in_session(&session)?, 1);
    Ok(())
}

#[test]
fn result_from_other_account_rejected() -> Result<(), Box<dyn Error>> {
    let (_tmp, budget) = setup()?;
    let alice = owner("A", "one");
    let eve = owner("B", "one");
    let a = budget.new_session(alice.clone())?;
    let b = budget.new_session(eve.clone())?;
    budget.reserve(&a, &request(1, "step"))?;
    assert!(matches!(
        budget.reserve(&b, &request(2, "step")),
        Err(BudgetError::NotFound)
    ));
    assert!(matches!(
        budget.close_step(&eve, "step"),
        Err(BudgetError::NotFound)
    ));
    assert!(matches!(
        budget.accept_result(&eve, "step", "request-1"),
        Err(BudgetError::NotFound)
    ));
    budget.accept_result(&alice, "step", "request-1")?;
    assert_eq!(budget.used_in_session(&b)?, 0);
    Ok(())
}

#[test]
fn local_day_and_session_totals_are_separate() -> Result<(), Box<dyn Error>> {
    let tmp = tempfile::tempdir()?;
    let mut store = JsonlLedger::open(tmp.path())?;
    let who = owner("A", "one");
    let yesterday = ZonedDateTime::now().yesterday()?;
    store.append(LedgerRecord {
        ts: yesterday.clone(),
        owner: who.clone(),
        step_id: "old-step".into(),
        request_id: "old-request".into(),
        purpose: Purpose::TutorAnswer,
        role_id: "tutor".into(),
        outcome: LedgerOutcome::default(),
    })?;
    let budget = Budget::open(store)?;
    budget.update_settings(Settings {
        max_model_turns_per_day: 1,
        ..Settings::default()
    })?;
    let session = budget.new_session(who)?;
    budget.reserve(&session, &request(1, "new-step"))?;
    assert_eq!(budget.used_on(yesterday.date())?, 1);
    assert_eq!(budget.used_today()?, 1);
    assert_eq!(budget.used_in_session(&session)?, 2);
    Ok(())
}

#[test]
fn exclusive_data_directory_and_invalid_ledger_fail_closed() -> Result<(), Box<dyn Error>> {
    let tmp = tempfile::tempdir()?;
    let store = JsonlLedger::open(tmp.path())?;
    assert!(matches!(
        JsonlLedger::open(tmp.path()),
        Err(LedgerError::Io(_))
    ));
    drop(store);
    fs::write(tmp.path().join("ledger/2026-12-04.jsonl"), b"{\n")?;
    assert!(matches!(
        JsonlLedger::open(tmp.path()),
        Err(LedgerError::Json(_))
    ));
    Ok(())
}

#[test]
fn rejects_wrong_day_and_duplicate_records_on_load() -> Result<(), Box<dyn Error>> {
    let tmp = tempfile::tempdir()?;
    let store = JsonlLedger::open(tmp.path())?;
    drop(store);
    let when: ZonedDateTime = "2026-12-04T09:00:00+07:00[+07:00]".parse()?;
    let record = LedgerRecord {
        ts: when,
        owner: owner("A", "one"),
        step_id: "step".into(),
        request_id: "req".into(),
        purpose: Purpose::TutorAnswer,
        role_id: "tutor".into(),
        outcome: LedgerOutcome::default(),
    };
    let bytes = serde_json::to_string(&record)?;
    let old = tmp.path().join("ledger/2026-12-03.jsonl");
    let new = tmp.path().join("ledger/2026-12-04.jsonl");
    fs::write(&old, format!("{bytes}\n"))?;
    assert!(matches!(
        JsonlLedger::open(tmp.path()),
        Err(LedgerError::InvalidDay)
    ));
    fs::rename(old, &new)?;
    fs::write(&new, format!("{bytes}\n{bytes}\n"))?;
    assert!(matches!(
        JsonlLedger::open(tmp.path()),
        Err(LedgerError::Duplicate)
    ));
    Ok(())
}

#[test]
fn invalid_fields_and_error_codes_are_stable() -> Result<(), Box<dyn Error>> {
    let (_tmp, budget) = setup()?;
    let a = budget.new_session(owner("A", "one"))?;
    let mut req = request(1, "step");
    req.timeout = Duration::ZERO;
    assert_eq!(
        budget
            .reserve(&a, &req)
            .expect_err("invalid timeout")
            .code(),
        "invalid_engine_request"
    );
    for (error, code) in [
        (
            BudgetError::Exhausted {
                scope: Scope::Day,
                used: 1,
                cap: 1,
            },
            "budget_exhausted",
        ),
        (BudgetError::NotFound, "not_found"),
        (BudgetError::Stale, "step_result_stale"),
        (BudgetError::DuplicateRequest, "duplicate_request"),
        (BudgetError::Lock, "budget_unavailable"),
        (
            BudgetError::InvalidSettings(SettingsError::OutOfRange { field: "limit" }),
            "setting_out_of_range",
        ),
    ] {
        assert_eq!(error.code(), code);
    }
    Ok(())
}
