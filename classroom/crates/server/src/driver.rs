use crate::http::{finish, ApiError, Runtime};
use classroom_core::step::{advance, StepAbort, StepInput, StepOutput};
use std::sync::Arc;

const MAX_ROUNDS: usize = 8;

pub(crate) async fn drive(
    state: Arc<Runtime>,
    owner: String,
    session_id: String,
    initial: StepOutput,
) -> Result<StepOutput, ApiError> {
    if matches!(initial, StepOutput::Done(_)) {
        return Ok(initial);
    }
    // Keep the task alive after a client disconnect so the reserved turn closes and
    // the event is still available when the learner reconnects.
    tokio::spawn(run(state, owner, session_id, initial))
        .await
        .map_err(|_| ApiError::unavailable())?
}

async fn run(
    state: Arc<Runtime>,
    owner: String,
    session_id: String,
    mut output: StepOutput,
) -> Result<StepOutput, ApiError> {
    let engine = state
        .engine
        .as_ref()
        .ok_or_else(ApiError::engine_unavailable)?;
    for _ in 0..MAX_ROUNDS {
        let StepOutput::NeedsEngine { step_id, requests } = output else {
            return Ok(output);
        };
        let deadline = state
            .store
            .lock()
            .await
            .owned(&session_id, &owner)
            .ok_or_else(ApiError::not_found)?
            .core
            .step_deadline(&step_id)
            .ok_or_else(ApiError::stale)?;
        let mut results = Vec::with_capacity(requests.len());
        let mut timed_out = false;
        for request in &requests {
            let call = tokio::time::timeout_at(
                tokio::time::Instant::from_std(deadline),
                engine.run(request),
            );
            match call.await {
                Ok(result) => results.push(result),
                Err(_) => {
                    timed_out = true;
                    break;
                }
            }
        }
        let input = if timed_out {
            StepInput::Abort {
                step_id,
                reason: StepAbort::Timeout,
            }
        } else {
            StepInput::LocalEngineResults { step_id, results }
        };
        output = apply(&state, &owner, &session_id, input).await?;
    }
    match output {
        StepOutput::Done(_) => Ok(output),
        StepOutput::NeedsEngine { step_id, .. } => {
            apply(
                &state,
                &owner,
                &session_id,
                StepInput::Abort {
                    step_id,
                    reason: StepAbort::LoopLimit,
                },
            )
            .await
        }
    }
}

async fn apply(
    state: &Runtime,
    owner: &str,
    session_id: &str,
    input: StepInput,
) -> Result<StepOutput, ApiError> {
    let mut store = state.store.lock().await;
    let session = store
        .owned_mut(session_id, owner)
        .ok_or_else(ApiError::not_found)?;
    let output = advance(&mut session.core, input, &state.budget)?;
    finish(session, output, None)
}
