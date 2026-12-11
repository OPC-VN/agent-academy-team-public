use crate::ledger::{Date, LedgerError, LedgerOutcome, LedgerRecord, LedgerStore, Owner, Purpose};
use jiff::{tz::TimeZone, ZonedDateTime};
use serde::{Deserialize, Serialize};
use std::{
    collections::{HashMap, HashSet},
    sync::{Mutex, MutexGuard},
    time::{Duration, Instant},
};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Settings {
    pub max_model_turns_per_session: u32,
    pub max_model_turns_per_day: u32,
}

impl Default for Settings {
    fn default() -> Self {
        Self {
            max_model_turns_per_session: 40,
            max_model_turns_per_day: 120,
        }
    }
}

#[derive(Debug, thiserror::Error)]
pub enum SettingsError {
    #[error("{field} is outside its allowed range")]
    OutOfRange { field: &'static str },
}

impl Settings {
    pub fn validate(&self) -> Result<(), SettingsError> {
        if !(1..=200).contains(&self.max_model_turns_per_session) {
            return Err(SettingsError::OutOfRange {
                field: "max_model_turns_per_session",
            });
        }
        if !(1..=1_000).contains(&self.max_model_turns_per_day) {
            return Err(SettingsError::OutOfRange {
                field: "max_model_turns_per_day",
            });
        }
        Ok(())
    }
}

#[derive(Debug, Clone)]
pub struct SessionBudget {
    owner: Owner,
    limit: u32,
    unattributed_at_creation: u32,
}

impl SessionBudget {
    pub fn restore(owner: Owner, limit: u32) -> Result<Self, SettingsError> {
        Self::restore_with_unattributed(owner, limit, 0)
    }

    pub fn restore_with_unattributed(
        owner: Owner,
        limit: u32,
        unattributed_at_creation: u32,
    ) -> Result<Self, SettingsError> {
        Settings {
            max_model_turns_per_session: limit,
            ..Settings::default()
        }
        .validate()?;
        Ok(Self {
            owner,
            limit,
            unattributed_at_creation,
        })
    }

    pub fn limit(&self) -> u32 {
        self.limit
    }

    pub fn unattributed_at_creation(&self) -> u32 {
        self.unattributed_at_creation
    }

    fn usage(&self, store: &impl LedgerStore) -> u32 {
        let baseline = self
            .unattributed_at_creation
            .min(store.unattributed_turns());
        store.count_session(&self.owner).saturating_sub(baseline)
    }

    pub fn owner(&self) -> &Owner {
        &self.owner
    }
}

#[derive(Debug)]
pub struct EngineRequestMeta {
    pub request_id: String,
    pub step_id: String,
    pub purpose: Purpose,
    pub role_id: String,
    pub timeout: Duration,
}

#[derive(Debug, Clone, Copy, Eq, PartialEq)]
pub enum Scope {
    Session,
    Day,
}

#[derive(Debug, thiserror::Error)]
pub enum BudgetError {
    #[error("{scope:?} model budget exhausted ({used}/{cap})")]
    Exhausted { scope: Scope, used: u32, cap: u32 },
    #[error("step or account not found")]
    NotFound,
    #[error("result or step is stale")]
    Stale,
    #[error("request has already reserved a turn")]
    DuplicateRequest,
    #[error("invalid model reservation metadata")]
    InvalidRequest,
    #[error("budget state unavailable")]
    Lock,
    #[error(transparent)]
    InvalidSettings(#[from] SettingsError),
    #[error(transparent)]
    Ledger(#[from] LedgerError),
}

impl BudgetError {
    pub fn code(&self) -> &'static str {
        match self {
            Self::Exhausted { .. } => "budget_exhausted",
            Self::NotFound => "not_found",
            Self::Stale => "step_result_stale",
            Self::DuplicateRequest => "duplicate_request",
            Self::InvalidRequest => "invalid_engine_request",
            Self::InvalidSettings(_) => "setting_out_of_range",
            Self::Lock | Self::Ledger(_) => "budget_unavailable",
        }
    }
}

struct Pending {
    step_id: String,
    deadline: Instant,
}

struct State<S> {
    store: S,
    settings: Settings,
    active_steps: HashSet<String>,
    pending: HashMap<String, Pending>,
}

pub struct Budget<S> {
    state: Mutex<State<S>>,
}

impl<S: LedgerStore> Budget<S> {
    pub fn open(store: S) -> Result<Self, BudgetError> {
        let settings = store.load_settings()?.unwrap_or_default();
        settings.validate()?;
        Ok(Self {
            state: Mutex::new(State {
                store,
                settings,
                active_steps: HashSet::new(),
                pending: HashMap::new(),
            }),
        })
    }

    pub fn settings(&self) -> Result<Settings, BudgetError> {
        Ok(self.lock()?.settings)
    }

    pub fn update_settings(&self, settings: Settings) -> Result<(), BudgetError> {
        settings.validate()?;
        let mut state = self.lock()?;
        state.store.save_settings(&settings)?;
        state.settings = settings;
        Ok(())
    }

    pub fn new_session(&self, owner: Owner) -> Result<SessionBudget, BudgetError> {
        let state = self.lock()?;
        Ok(SessionBudget::restore_with_unattributed(
            owner,
            state.settings.max_model_turns_per_session,
            state.store.unattributed_turns(),
        )?)
    }

    pub fn used_today(&self) -> Result<u32, BudgetError> {
        Ok(self.lock()?.store.count_day(ZonedDateTime::now().date()))
    }

    pub fn used_in_session(&self, session: &SessionBudget) -> Result<u32, BudgetError> {
        Ok(session.usage(&self.lock()?.store))
    }

    pub fn reserve(
        &self,
        session: &SessionBudget,
        req: &EngineRequestMeta,
    ) -> Result<(), BudgetError> {
        self.reserve_with_deadline(session, req).map(|_| ())
    }

    pub(crate) fn reserve_with_deadline(
        &self,
        session: &SessionBudget,
        req: &EngineRequestMeta,
    ) -> Result<Instant, BudgetError> {
        let mut state = self.lock()?;
        // The daily quota follows the machine's local date at reservation time. The wall clock
        // is persisted for the ledger, while expiration uses a monotonic clock.
        let local = ZonedDateTime::now();
        Self::reserve_at(
            &mut state,
            session,
            req,
            local.with_time_zone(TimeZone::fixed(local.offset())),
            Instant::now(),
        )
    }

    fn reserve_at(
        state: &mut State<S>,
        session: &SessionBudget,
        req: &EngineRequestMeta,
        ts: ZonedDateTime,
        now: Instant,
    ) -> Result<Instant, BudgetError> {
        if req.timeout.is_zero()
            || !is_id(&req.request_id)
            || !is_id(&req.step_id)
            || !is_id(&req.role_id)
            || !is_id(&session.owner.session_id)
            || session.owner.account.trim().is_empty()
            || session.owner.account.len() > 512
        {
            return Err(BudgetError::InvalidRequest);
        }
        let deadline = now
            .checked_add(req.timeout)
            .ok_or(BudgetError::InvalidRequest)?;
        let owner = &session.owner;
        if let Some(existing) = state.store.step_owner(&req.step_id) {
            if existing != owner {
                return Err(BudgetError::NotFound);
            }
            if !state.active_steps.contains(&req.step_id) {
                return Err(BudgetError::Stale);
            }
        }
        if state.store.has_request(&req.request_id) {
            return Err(BudgetError::DuplicateRequest);
        }
        check_limit(Scope::Session, session.usage(&state.store), session.limit)?;
        check_limit(
            Scope::Day,
            state.store.count_day(ts.date()),
            state.settings.max_model_turns_per_day,
        )?;

        state.store.append(LedgerRecord {
            ts,
            owner: owner.clone(),
            step_id: req.step_id.clone(),
            request_id: req.request_id.clone(),
            purpose: req.purpose,
            role_id: req.role_id.clone(),
            outcome: LedgerOutcome::default(),
        })?;
        let deadline = Instant::now().checked_add(req.timeout).unwrap_or(deadline);
        state.active_steps.insert(req.step_id.clone());
        state.pending.retain(|_, entry| entry.deadline > now);
        state.pending.insert(
            req.request_id.clone(),
            Pending {
                step_id: req.step_id.clone(),
                deadline,
            },
        );
        Ok(deadline)
    }

    pub fn accept_result(
        &self,
        owner: &Owner,
        step_id: &str,
        request_id: &str,
    ) -> Result<(), BudgetError> {
        self.accept_result_with_outcome(owner, step_id, request_id, None)
    }

    pub(crate) fn accept_result_with_outcome(
        &self,
        owner: &Owner,
        step_id: &str,
        request_id: &str,
        outcome: Option<&LedgerOutcome>,
    ) -> Result<(), BudgetError> {
        let mut state = self.lock()?;
        authorize(&state.store, owner, step_id)?;
        let entry = state
            .pending
            .get(request_id)
            .filter(|entry| entry.step_id == step_id)
            .ok_or(BudgetError::Stale)?;
        if entry.deadline <= Instant::now() {
            state.pending.remove(request_id);
            return Err(BudgetError::Stale);
        }
        if let Some(outcome) = outcome {
            state.store.save_outcome(request_id, outcome)?;
        }
        state.pending.remove(request_id);
        Ok(())
    }

    pub fn close_step(&self, owner: &Owner, step_id: &str) -> Result<(), BudgetError> {
        self.close_step_with_outcome(owner, step_id, None)
    }

    pub(crate) fn close_step_with_outcome(
        &self,
        owner: &Owner,
        step_id: &str,
        outcome: Option<(&str, &LedgerOutcome)>,
    ) -> Result<(), BudgetError> {
        let mut state = self.lock()?;
        authorize(&state.store, owner, step_id)?;
        if let Some((request_id, outcome)) = outcome {
            state.store.save_outcome(request_id, outcome)?;
        }
        state.active_steps.remove(step_id);
        state.pending.retain(|_, entry| entry.step_id != step_id);
        Ok(())
    }

    pub fn step_owner(&self, step_id: &str) -> Result<Option<Owner>, BudgetError> {
        Ok(self.lock()?.store.step_owner(step_id).cloned())
    }

    pub fn used_on(&self, day: Date) -> Result<u32, BudgetError> {
        Ok(self.lock()?.store.count_day(day))
    }

    fn lock(&self) -> Result<MutexGuard<'_, State<S>>, BudgetError> {
        self.state.lock().map_err(|_| BudgetError::Lock)
    }
}

fn authorize(store: &impl LedgerStore, owner: &Owner, step: &str) -> Result<(), BudgetError> {
    if store.step_owner(step) == Some(owner) {
        Ok(())
    } else {
        Err(BudgetError::NotFound)
    }
}

fn is_id(id: &str) -> bool {
    !id.is_empty()
        && id.len() <= 128
        && id.as_bytes()[0].is_ascii_alphanumeric()
        && id
            .bytes()
            .all(|byte| byte.is_ascii_alphanumeric() || byte == b'_' || byte == b'-')
}

fn check_limit(scope: Scope, used: u32, cap: u32) -> Result<(), BudgetError> {
    if used >= cap {
        Err(BudgetError::Exhausted { scope, used, cap })
    } else {
        Ok(())
    }
}
