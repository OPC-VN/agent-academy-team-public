use crate::{
    auth::Account,
    http::{finish, payload, turn_response, ApiError, Runtime},
};
use axum::{
    extract::{rejection::JsonRejection, Path, State},
    Extension, Json,
};
use classroom_core::{
    schema::{validate, SchemaKind},
    step::{advance, EngineResult, StepInput, StepOutput},
};
use serde::Deserialize;
use serde_json::Value;
use std::sync::Arc;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct Results {
    results: Vec<Value>,
}

pub(crate) async fn submit_results(
    State(state): State<Arc<Runtime>>,
    Extension(account): Extension<Account>,
    Path(step_id): Path<String>,
    body: Result<Json<Results>, JsonRejection>,
) -> Result<Json<Value>, ApiError> {
    let account = account.require()?;
    let owner = state
        .budget
        .step_owner(&step_id)?
        .filter(|owner| owner.account == account)
        .ok_or_else(ApiError::not_found)?;
    let mut store = state.store.lock().await;
    let session = store
        .owned_mut(&owner.session_id, account)
        .ok_or_else(ApiError::not_found)?;
    let waiting = session.core.pending_step(&step_id);
    if !waiting && !session.has_unpublished(&step_id) {
        return Err(ApiError::stale());
    }
    let mut body = payload(body)?;
    if body.results.len() != 1 {
        return Err(ApiError::invalid_request());
    }
    let result = body.results.pop().ok_or_else(ApiError::invalid_request)?;
    validate(SchemaKind::EngineResult, &result).map_err(|_| ApiError::invalid_request())?;
    let result: EngineResult =
        serde_json::from_value(result).map_err(|_| ApiError::invalid_request())?;
    if !waiting {
        let events = session
            .retry_events(&step_id, &result.request_id)
            .map_err(|_| ApiError::unavailable())?
            .ok_or_else(ApiError::stale)?;
        return Ok(turn_response(StepOutput::Done(events)));
    }
    let delivery = (step_id.clone(), result.request_id.clone());
    let output = advance(
        &mut session.core,
        StepInput::EngineResultsFor {
            step_id,
            results: vec![result],
        },
        &state.budget,
    )?;
    Ok(turn_response(finish(session, output, Some(delivery))?))
}
