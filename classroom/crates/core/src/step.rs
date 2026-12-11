use crate::{
    budget::{Budget, BudgetError, EngineRequestMeta, SessionBudget},
    document::Document,
    fence::FenceNonce,
    ledger::{LedgerOutcome, LedgerStore, Owner, Purpose},
    roles::TUTOR,
    tutor,
};
use serde::{Deserialize, Serialize};
use std::{
    collections::{HashMap, HashSet},
    sync::Arc,
    time::{Duration, Instant},
};

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct EngineRequest {
    pub request_id: String,
    pub step_id: String,
    pub session_id: String,
    pub purpose: Purpose,
    pub role_id: String,
    pub prompt: String,
    pub max_output_words: u32,
    pub timeout_ms: u64,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct EngineResult {
    pub request_id: String,
    pub ok: bool,
    pub text: String,
    pub tool_used: bool,
    pub duration_ms: u64,
    pub timings: EngineTimings,
    pub model_requested: String,
    pub model: Option<String>,
    pub engine_version: Option<String>,
    pub tokens_in: Option<u64>,
    pub tokens_out: Option<u64>,
    pub error_code: Option<EngineErrorCode>,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct EngineTimings {
    pub spawn_to_first_event_ms: Option<u64>,
    pub first_event_to_done_ms: Option<u64>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum EngineErrorCode {
    #[serde(rename = "engine_timeout")]
    Timeout,
    #[serde(rename = "engine_error")]
    Error,
    #[serde(rename = "governor_blocked")]
    GovernorBlocked,
    #[serde(rename = "engine_unsafe")]
    Unsafe,
}

impl EngineErrorCode {
    pub fn code(self) -> &'static str {
        match self {
            Self::Timeout => "engine_timeout",
            Self::Error => "engine_error",
            Self::GovernorBlocked => "governor_blocked",
            Self::Unsafe => "engine_unsafe",
        }
    }
}

impl EngineResult {
    pub fn success(request_id: String, text: String) -> Self {
        Self {
            request_id,
            text,
            ok: true,
            tool_used: false,
            duration_ms: 0,
            timings: EngineTimings::default(),
            model_requested: "unspecified".into(),
            model: None,
            engine_version: None,
            tokens_in: None,
            tokens_out: None,
            error_code: None,
        }
    }

    pub fn failure(request_id: String, error_code: EngineErrorCode) -> Self {
        Self {
            ok: false,
            error_code: Some(error_code),
            ..Self::success(request_id, String::new())
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Event {
    pub seq: u64,
    #[serde(flatten)]
    pub data: EventData,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(tag = "type", content = "data", rename_all = "snake_case")]
pub enum EventData {
    Utterance {
        role_id: String,
        text: String,
        source_ids: Vec<String>,
        #[serde(default)]
        unsourced: bool,
    },
    Error {
        code: String,
        message: String,
    },
}

pub enum StepInput {
    Ask {
        text: String,
        choice_id: Option<String>,
    },
    EngineResults(Vec<EngineResult>),
    EngineResultsFor {
        step_id: String,
        results: Vec<EngineResult>,
    },
    LocalEngineResults {
        step_id: String,
        results: Vec<EngineResult>,
    },
    Abort {
        step_id: String,
        reason: StepAbort,
    },
}

#[derive(Clone, Copy, Debug)]
pub enum StepAbort {
    Timeout,
    LoopLimit,
}

#[derive(Debug)]
pub enum StepOutput {
    Done(Vec<Event>),
    NeedsEngine {
        step_id: String,
        requests: Vec<EngineRequest>,
    },
}

#[derive(Debug, thiserror::Error)]
pub enum StepError {
    #[error("question must not be empty")]
    InvalidQuestion,
    #[error("result or step is stale")]
    Stale,
    #[error("session event sequence exhausted")]
    EventSequenceExhausted,
    #[error(transparent)]
    Budget(#[from] BudgetError),
}

impl StepError {
    pub fn code(&self) -> &'static str {
        match self {
            Self::InvalidQuestion => "invalid_question",
            Self::Stale => "step_result_stale",
            Self::EventSequenceExhausted => "event_sequence_exhausted",
            Self::Budget(error) => error.code(),
        }
    }
}

/// Session state passed to the tutor state machine. Reservations remain in the shared
/// budget so concurrent sessions always contend for the same daily limit.
pub struct Session {
    budget: SessionBudget,
    tutor_prompt: Arc<str>,
    document: Option<Document>,
    last_event_seq: u64,
    pending: HashMap<String, PendingStep>,
}

struct PendingStep {
    request_id: String,
    source_ids: HashSet<String>,
    deadline: Instant,
}

impl Session {
    pub fn new(budget: SessionBudget, tutor_prompt: impl Into<Arc<str>>) -> Self {
        Self {
            budget,
            tutor_prompt: tutor_prompt.into(),
            document: None,
            last_event_seq: 0,
            pending: HashMap::new(),
        }
    }

    pub fn owner(&self) -> &Owner {
        self.budget.owner()
    }

    pub fn set_document(&mut self, document: Option<Document>) {
        self.document = document;
    }

    pub fn restore_last_event_seq(&mut self, seq: u64) {
        self.last_event_seq = self.last_event_seq.max(seq);
    }

    pub fn pending_step(&self, step_id: &str) -> bool {
        self.pending.contains_key(step_id)
    }

    pub fn step_deadline(&self, step_id: &str) -> Option<Instant> {
        self.pending.get(step_id).map(|step| step.deadline)
    }

    pub fn expire_steps(
        &mut self,
        budget: &Budget<impl LedgerStore>,
        now: Instant,
    ) -> Result<(), StepError> {
        let expired: Vec<_> = self
            .pending
            .iter()
            .filter(|(_, step)| step.deadline <= now)
            .map(|(id, _)| id.clone())
            .collect();
        for step_id in expired {
            self.close_aborted(&step_id, EngineErrorCode::Timeout.code(), budget)?;
        }
        Ok(())
    }

    fn start(
        &mut self,
        question: &str,
        budget: &Budget<impl LedgerStore>,
    ) -> Result<StepOutput, StepError> {
        let question = question.trim();
        if question.is_empty() {
            return Err(StepError::InvalidQuestion);
        }
        let step_id = format!("s-{}", FenceNonce::random().as_str());
        let request = EngineRequest {
            request_id: format!("r-{}", FenceNonce::random().as_str()),
            step_id: step_id.clone(),
            session_id: self.owner().session_id.clone(),
            purpose: Purpose::TutorAnswer,
            role_id: TUTOR.id.to_owned(),
            prompt: tutor::prompt(&self.tutor_prompt, self.document.as_ref(), question),
            max_output_words: TUTOR.max_output_words,
            timeout_ms: TUTOR.timeout_ms,
        };
        let deadline = budget.reserve_with_deadline(
            &self.budget,
            &EngineRequestMeta {
                request_id: request.request_id.clone(),
                step_id: step_id.clone(),
                purpose: request.purpose,
                role_id: request.role_id.clone(),
                timeout: Duration::from_millis(request.timeout_ms),
            },
        )?;
        let source_ids = self
            .document
            .iter()
            .flat_map(|document| &document.chunks)
            .map(|chunk| chunk.id.clone())
            .collect();
        self.pending.insert(
            step_id.clone(),
            PendingStep {
                request_id: request.request_id.clone(),
                source_ids,
                deadline,
            },
        );
        Ok(StepOutput::NeedsEngine {
            step_id,
            requests: vec![request],
        })
    }

    fn receive(
        &mut self,
        step_id: Option<String>,
        mut results: Vec<EngineResult>,
        local: bool,
        budget: &Budget<impl LedgerStore>,
    ) -> Result<StepOutput, StepError> {
        let Some(result) = results.pop().filter(|_| results.is_empty()) else {
            return Err(StepError::Stale);
        };
        let step_id = step_id
            .or_else(|| {
                self.pending
                    .iter()
                    .find(|(_, step)| step.request_id == result.request_id)
                    .map(|(id, _)| id.clone())
            })
            .ok_or(StepError::Stale)?;
        let pending = self.pending.get(&step_id).ok_or(StepError::Stale)?;
        if pending.request_id != result.request_id {
            return Err(StepError::Stale);
        }
        let event = tutor::result_event(&result, &pending.source_ids);
        let error_code = match &event {
            EventData::Error { code, .. } => Some(code.clone()),
            EventData::Utterance { .. } => None,
        };
        let outcome = LedgerOutcome {
            ok: Some(error_code.is_none()),
            tool_used: Some(result.tool_used),
            duration_ms: Some(result.duration_ms),
            tokens_in: result.tokens_in,
            tokens_out: result.tokens_out,
            error_code,
            // The v1 result field is arbitrary text supplied by the host.
            // This sprint records typed metrics and keeps free text out of the turn audit.
            model: None,
        };
        match budget.accept_result_with_outcome(
            self.owner(),
            &step_id,
            &result.request_id,
            Some(&outcome),
        ) {
            Ok(()) => {
                budget.close_step(self.owner(), &step_id)?;
                self.pending.remove(&step_id);
                self.finish(event)
            }
            Err(BudgetError::Stale) => {
                let code = EngineErrorCode::Timeout.code();
                self.close_aborted(&step_id, code, budget)?;
                if local {
                    self.finish(tutor::engine_error(code))
                } else {
                    Err(StepError::Stale)
                }
            }
            Err(error) => Err(error.into()),
        }
    }

    fn close_aborted(
        &mut self,
        step_id: &str,
        code: &str,
        budget: &Budget<impl LedgerStore>,
    ) -> Result<(), StepError> {
        let pending = self.pending.get(step_id).ok_or(StepError::Stale)?;
        let outcome = LedgerOutcome {
            ok: Some(false),
            error_code: Some(code.into()),
            ..LedgerOutcome::default()
        };
        budget.close_step_with_outcome(
            self.owner(),
            step_id,
            Some((&pending.request_id, &outcome)),
        )?;
        self.pending.remove(step_id);
        Ok(())
    }

    fn finish(&mut self, data: EventData) -> Result<StepOutput, StepError> {
        self.last_event_seq = self
            .last_event_seq
            .checked_add(1)
            .ok_or(StepError::EventSequenceExhausted)?;
        Ok(StepOutput::Done(vec![Event {
            seq: self.last_event_seq,
            data,
        }]))
    }
}

/// Advances a tutor step without calling any external engine or doing transport I/O.
pub fn advance(
    session: &mut Session,
    input: StepInput,
    budget: &Budget<impl LedgerStore>,
) -> Result<StepOutput, StepError> {
    match input {
        StepInput::Ask { text, .. } => session.start(&text, budget),
        StepInput::EngineResults(results) => session.receive(None, results, false, budget),
        StepInput::EngineResultsFor { step_id, results } => {
            session.receive(Some(step_id), results, false, budget)
        }
        StepInput::LocalEngineResults { step_id, results } => {
            session.receive(Some(step_id), results, true, budget)
        }
        StepInput::Abort { step_id, reason } => {
            let code = match reason {
                StepAbort::Timeout => EngineErrorCode::Timeout.code(),
                StepAbort::LoopLimit => "step_loop_limit",
            };
            session.close_aborted(&step_id, code, budget)?;
            session.finish(tutor::engine_error(code))
        }
    }
}
