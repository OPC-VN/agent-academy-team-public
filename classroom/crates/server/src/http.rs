use crate::{
    auth::{self, Account, Gate},
    driver,
    engines::EngineExecutor,
    host_api,
    storage::{SessionData, SessionMode, SessionStore},
};
use axum::{
    extract::{rejection::JsonRejection, DefaultBodyLimit, Path, RawQuery, Request, State},
    http::{header, HeaderValue, StatusCode},
    middleware::{self, Next},
    response::{sse::Event as SseEvent, IntoResponse, Response, Sse},
    routing::{get, post, put},
    Extension, Json, Router,
};
use base64::{engine::general_purpose::STANDARD, Engine};
use classroom_core::{
    budget::{Budget, BudgetError, Scope, Settings},
    document::{ingest_text, DocError, DocLimits},
    ledger::JsonlLedger,
    step::{advance, StepError, StepInput, StepOutput},
    API_VERSION,
};
use futures_util::stream;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::{sync::Arc, time::Duration};
use tokio::sync::Mutex;

const BODY_LIMIT: usize = 2_800_000;

pub(crate) struct Runtime {
    pub(crate) store: Mutex<SessionStore>,
    pub(crate) budget: Budget<JsonlLedger>,
    pub(crate) engine: Option<Box<dyn EngineExecutor>>,
    pub(crate) embedded: bool,
    pub(crate) opcos_detected: bool,
}

pub(crate) fn router(state: Arc<Runtime>, gate: Arc<Gate>) -> Router {
    let mut routes = Router::new()
        .route("/", get(|| async { "Academy Classroom" }))
        .route("/api/classroom/status", get(status))
        .route(
            "/api/classroom/settings",
            get(settings).put(update_settings),
        )
        .route(
            "/api/classroom/sessions",
            get(sessions).post(create_session),
        )
        .route("/api/classroom/sessions/{id}", get(session_info))
        .route("/api/classroom/sessions/{id}/document", post(upload))
        .route("/api/classroom/sessions/{id}/ask", post(ask))
        .route("/api/classroom/sessions/{id}/events", get(events))
        .route(
            "/api/classroom/sessions/{id}/outline/generate",
            post(reserved),
        )
        .route("/api/classroom/sessions/{id}/outline", put(reserved))
        .route(
            "/api/classroom/sessions/{id}/outline/approve",
            post(reserved),
        )
        .route(
            "/api/classroom/sessions/{id}/script/generate",
            post(reserved),
        )
        .route("/api/classroom/sessions/{id}/playback", post(reserved))
        .route("/api/classroom/sessions/{id}/quiz/answers", post(reserved));
    if gate.is_embedded() {
        routes = routes.route(
            "/host/v1/steps/{step_id}/results",
            post(host_api::submit_results),
        );
    }
    routes
        .fallback(|| async { ApiError::not_found() })
        .method_not_allowed_fallback(|| async {
            ApiError::new(
                StatusCode::METHOD_NOT_ALLOWED,
                "method_not_allowed",
                "Method is not allowed.",
            )
        })
        .layer(DefaultBodyLimit::max(BODY_LIMIT))
        .layer(middleware::from_fn_with_state(gate, auth::enforce))
        .layer(middleware::from_fn(response_headers))
        .with_state(state)
}

async fn response_headers(request: Request, next: Next) -> Response {
    let mut response = next.run(request).await;
    let headers = response.headers_mut();
    headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("no-store"));
    headers.insert(
        header::CONTENT_SECURITY_POLICY,
        HeaderValue::from_static(
            "default-src 'self'; script-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        ),
    );
    headers.insert(header::X_FRAME_OPTIONS, HeaderValue::from_static("DENY"));
    headers.insert(
        header::X_CONTENT_TYPE_OPTIONS,
        HeaderValue::from_static("nosniff"),
    );
    headers.insert(
        header::REFERRER_POLICY,
        HeaderValue::from_static("no-referrer"),
    );
    response
}

#[derive(Debug)]
pub(crate) struct ApiError {
    status: StatusCode,
    code: &'static str,
    message: &'static str,
    budget: Option<(Scope, u32, u32)>,
}

impl ApiError {
    pub(crate) fn new(status: StatusCode, code: &'static str, message: &'static str) -> Self {
        Self {
            status,
            code,
            message,
            budget: None,
        }
    }

    pub(crate) fn unavailable() -> Self {
        Self::new(
            StatusCode::INTERNAL_SERVER_ERROR,
            "classroom_unavailable",
            "Classroom data is unavailable.",
        )
    }

    pub(crate) fn invalid_request() -> Self {
        Self::new(
            StatusCode::BAD_REQUEST,
            "invalid_request",
            "The request is invalid.",
        )
    }

    pub(crate) fn not_found() -> Self {
        Self::new(
            StatusCode::NOT_FOUND,
            "not_found",
            "The requested resource was not found.",
        )
    }

    pub(crate) fn stale() -> Self {
        Self::new(
            StatusCode::CONFLICT,
            "step_result_stale",
            "The step is no longer waiting for this result.",
        )
    }

    pub(crate) fn engine_unavailable() -> Self {
        Self::new(
            StatusCode::CONFLICT,
            "engine_unsafe",
            "The standalone engine is unavailable.",
        )
    }

    fn unimplemented() -> Self {
        Self::new(
            StatusCode::NOT_IMPLEMENTED,
            "not_implemented",
            "This classroom operation is reserved.",
        )
    }
}

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        let message = self.budget.map_or_else(
            || self.message.to_owned(),
            |(scope, used, cap)| {
                let label = match scope {
                    Scope::Day => "daily",
                    Scope::Session => "session",
                };
                format!("The {label} model budget is exhausted ({used}/{cap}).")
            },
        );
        (
            self.status,
            Json(json!({
                "api": API_VERSION,
                "error": {"code": self.code, "message": message}
            })),
        )
            .into_response()
    }
}

impl From<BudgetError> for ApiError {
    fn from(error: BudgetError) -> Self {
        match error {
            BudgetError::Exhausted { scope, used, cap } => Self {
                budget: Some((scope, used, cap)),
                ..Self::new(
                    StatusCode::CONFLICT,
                    "budget_exhausted",
                    "The model budget is exhausted.",
                )
            },
            BudgetError::InvalidSettings(_) => Self::new(
                StatusCode::BAD_REQUEST,
                "setting_out_of_range",
                "A classroom limit is out of range.",
            ),
            BudgetError::NotFound => Self::not_found(),
            BudgetError::Stale => Self::stale(),
            _ => Self::new(
                StatusCode::INTERNAL_SERVER_ERROR,
                error.code(),
                "The classroom budget is unavailable.",
            ),
        }
    }
}

impl From<StepError> for ApiError {
    fn from(error: StepError) -> Self {
        if let StepError::Budget(error) = error {
            return error.into();
        }
        match error.code() {
            "step_result_stale" => Self::stale(),
            "not_found" => Self::not_found(),
            code => Self::new(
                StatusCode::BAD_REQUEST,
                code,
                "The classroom step cannot accept this input.",
            ),
        }
    }
}

pub(crate) fn payload<T>(input: Result<Json<T>, JsonRejection>) -> Result<T, ApiError> {
    input.map(|Json(value)| value).map_err(|error| {
        if error.status() == StatusCode::PAYLOAD_TOO_LARGE {
            ApiError::new(
                error.status(),
                "request_too_large",
                "The request exceeds the size limit.",
            )
        } else {
            ApiError::invalid_request()
        }
    })
}

async fn status(State(state): State<Arc<Runtime>>) -> Result<Json<Value>, ApiError> {
    let settings = state.budget.settings()?;
    let (kind, ready, reason) = if state.embedded {
        ("host", true, None)
    } else if state.engine.is_some() {
        ("fake", true, None)
    } else {
        ("disabled", false, Some("engine_unsafe"))
    };
    Ok(Json(json!({
        "api": API_VERSION,
        "mode": if state.embedded {"embedded"} else {"standalone"},
        "engine": {"kind": kind, "ready": ready, "reason": reason},
        "opcos_detected": state.opcos_detected,
        "budget": {
            "session_cap": settings.max_model_turns_per_session,
            "daily_cap": settings.max_model_turns_per_day,
            "used_today": state.budget.used_today()?
        }
    })))
}

#[derive(Serialize)]
struct SettingsReply {
    api: &'static str,
    #[serde(flatten)]
    settings: Settings,
}

async fn settings(State(state): State<Arc<Runtime>>) -> Result<Json<SettingsReply>, ApiError> {
    Ok(Json(SettingsReply {
        api: API_VERSION,
        settings: state.budget.settings()?,
    }))
}

async fn update_settings(
    State(state): State<Arc<Runtime>>,
    input: Result<Json<Settings>, JsonRejection>,
) -> Result<Json<SettingsReply>, ApiError> {
    let updated = payload(input)?;
    state.budget.update_settings(updated)?;
    Ok(Json(SettingsReply {
        api: API_VERSION,
        settings: updated,
    }))
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct CreateSession {
    title: String,
    goal: String,
    mode: SessionMode,
}

async fn create_session(
    State(state): State<Arc<Runtime>>,
    Extension(account): Extension<Account>,
    input: Result<Json<CreateSession>, JsonRejection>,
) -> Result<(StatusCode, Json<Value>), ApiError> {
    let input = payload(input)?;
    if input.title.len() > 1024 || input.goal.len() > 16_384 {
        return Err(ApiError::invalid_request());
    }
    let id = state
        .store
        .lock()
        .await
        .create(
            account.require()?,
            input.title,
            input.goal,
            input.mode,
            &state.budget,
        )
        .map_err(|_| ApiError::unavailable())?;
    Ok((
        StatusCode::CREATED,
        Json(json!({"api":API_VERSION,"session_id":id})),
    ))
}

async fn sessions(
    State(state): State<Arc<Runtime>>,
    Extension(account): Extension<Account>,
) -> Result<Json<Value>, ApiError> {
    let account = account.require()?;
    let store = state.store.lock().await;
    let mut selected: Vec<_> = store
        .sessions
        .values()
        .filter(|session| session.meta.owner.account == account)
        .collect();
    selected.sort_unstable_by_key(|session| &session.meta.owner.session_id);
    let summaries: Vec<_> = selected.into_iter().map(summary).collect();
    Ok(Json(json!({"api":API_VERSION,"sessions":summaries})))
}

fn summary(session: &SessionData) -> Value {
    json!({
        "session_id": session.meta.owner.session_id,
        "mode": session.meta.mode,
        "title": session.meta.title,
        "goal": session.meta.goal,
        "status": "ready"
    })
}

async fn session_info(
    State(state): State<Arc<Runtime>>,
    Extension(account): Extension<Account>,
    Path(id): Path<String>,
) -> Result<Json<Value>, ApiError> {
    let store = state.store.lock().await;
    let session = store
        .owned(&id, account.require()?)
        .ok_or_else(ApiError::not_found)?;
    let mut info = summary(session);
    info["api"] = json!(API_VERSION);
    info["document"] = json!(session.document.as_ref().map(|doc| json!({
        "chunks": doc.chunks.len(), "chars": doc.chars
    })));
    info["budget"] =
        json!({"used":state.budget.used_in_session(&session.budget)?,"cap":session.meta.cap});
    Ok(Json(info))
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Upload {
    filename: String,
    content_base64: String,
}

async fn upload(
    State(state): State<Arc<Runtime>>,
    Extension(account): Extension<Account>,
    Path(id): Path<String>,
    input: Result<Json<Upload>, JsonRejection>,
) -> Result<Json<Value>, ApiError> {
    let mut store = state.store.lock().await;
    let session = store
        .owned_mut(&id, account.require()?)
        .ok_or_else(ApiError::not_found)?;
    let upload = payload(input)?;
    if upload.filename.is_empty() || upload.filename.len() > 1024 {
        return Err(ApiError::invalid_request());
    }
    let bytes = STANDARD
        .decode(upload.content_base64)
        .map_err(|_| ApiError::invalid_request())?;
    let doc = ingest_text(&upload.filename, &bytes, &DocLimits::default()).map_err(|error| {
        let status = match error {
            DocError::TooLarge { .. } => StatusCode::PAYLOAD_TOO_LARGE,
            DocError::UnsupportedType(_) => StatusCode::UNSUPPORTED_MEDIA_TYPE,
            _ => StatusCode::BAD_REQUEST,
        };
        ApiError::new(
            status,
            error.code(),
            "The classroom document could not be read.",
        )
    })?;
    let response = json!({"api":API_VERSION, "chunks":doc.chunks.len(),"chars":doc.chars});
    session
        .save_document(&bytes, doc)
        .map_err(|_| ApiError::unavailable())?;
    Ok(Json(response))
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Ask {
    text: String,
    choice_id: Option<String>,
}

async fn ask(
    State(state): State<Arc<Runtime>>,
    Extension(account): Extension<Account>,
    Path(id): Path<String>,
    input: Result<Json<Ask>, JsonRejection>,
) -> Result<Json<Value>, ApiError> {
    let owner = account.require()?.to_owned();
    let output = {
        let mut store = state.store.lock().await;
        let session = store
            .owned_mut(&id, &owner)
            .ok_or_else(ApiError::not_found)?;
        if session.meta.mode == SessionMode::Classroom {
            return Err(ApiError::unimplemented());
        }
        if !state.embedded && state.engine.is_none() {
            return Err(ApiError::engine_unavailable());
        }
        let input = payload(input)?;
        let output = advance(
            &mut session.core,
            StepInput::Ask {
                text: input.text,
                choice_id: input.choice_id,
            },
            &state.budget,
        )?;
        finish(session, output, None)?
    };
    let output = if state.embedded {
        output
    } else {
        driver::drive(state, owner, id, output).await?
    };
    Ok(turn_response(output))
}

pub(crate) fn finish(
    session: &mut SessionData,
    output: StepOutput,
    step: Option<(String, String)>,
) -> Result<StepOutput, ApiError> {
    if let StepOutput::Done(events) = &output {
        session
            .save_events(events, step)
            .map_err(|_| ApiError::unavailable())?;
    }
    Ok(output)
}

pub(crate) fn turn_response(output: StepOutput) -> Json<Value> {
    Json(match output {
        StepOutput::Done(events) => json!({"api":API_VERSION,"status":"done","events":events}),
        StepOutput::NeedsEngine { step_id, requests } => json!({
            "api":API_VERSION,"status":"needs_engine","step_id":step_id,"engine_requests":requests
        }),
    })
}

async fn reserved(
    State(state): State<Arc<Runtime>>,
    Extension(account): Extension<Account>,
    Path(id): Path<String>,
) -> Result<StatusCode, ApiError> {
    let store = state.store.lock().await;
    store
        .owned(&id, account.require()?)
        .ok_or_else(ApiError::not_found)?;
    Err(ApiError::unimplemented())
}

async fn events(
    State(state): State<Arc<Runtime>>,
    Extension(account): Extension<Account>,
    Path(id): Path<String>,
    RawQuery(query): RawQuery,
) -> Result<impl IntoResponse, ApiError> {
    let cursor = match query.as_deref() {
        None | Some("") => 0,
        Some(value) => value
            .strip_prefix("after=")
            .and_then(|value| value.parse::<u64>().ok())
            .ok_or_else(ApiError::invalid_request)?,
    };
    let owner = account.require()?.to_owned();
    let receiver = state
        .store
        .lock()
        .await
        .owned(&id, &owner)
        .ok_or_else(ApiError::not_found)?
        .changes
        .subscribe();
    let stream = stream::unfold(
        (state, id, owner, cursor, receiver),
        |(state, id, owner, mut cursor, mut receiver)| async move {
            loop {
                let next = {
                    let store = state.store.lock().await;
                    let session = store.owned(&id, &owner)?;
                    let index = session.events.partition_point(|event| event.seq <= cursor);
                    session.events.get(index).cloned()
                };
                if let Some(next) = next {
                    cursor = next.seq;
                    let data = SseEvent::default().id(cursor.to_string()).json_data(&next);
                    return Some((data, (state, id, owner, cursor, receiver)));
                }
                receiver.changed().await.ok()?;
            }
        },
    );
    Ok(Sse::new(stream)
        .keep_alive(axum::response::sse::KeepAlive::new().interval(Duration::from_secs(15))))
}
