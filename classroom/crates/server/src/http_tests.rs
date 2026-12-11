//! Exercise the production router in-process so the handlers' coverage is flushed
//! when the test process exits, including on Windows.
#![allow(clippy::expect_used, clippy::unwrap_used)]

use crate::{
    auth::Gate,
    engines::{fake::FakeEngine, EngineExecutor},
    http::{router, Runtime},
    storage::SessionStore,
};
use axum::{
    body::{to_bytes, Body},
    extract::Request,
    http::{header, StatusCode},
    response::Response,
    Router,
};
use base64::{engine::general_purpose::STANDARD, Engine};
use classroom_core::{budget::Budget, ledger::JsonlLedger, step::EngineResult};
use futures_util::StreamExt;
use serde_json::{json, Value};
use std::{sync::Arc, time::Duration};
use tokio::sync::Mutex;
use tower::ServiceExt;

const API: &str = "/api/classroom";
const HOST: &str = "localhost:20480";
const ORIGIN: &str = "http://localhost:20480";
const ACCOUNT: &str = "sample-learner";
const OTHER: &str = "another-sample-learner";
const TEST_HEADER: &str = "synthetic-router-fixture-0123456789";

struct App {
    app: Router,
    directory: tempfile::TempDir,
}

impl App {
    fn new(gate: Arc<Gate>, engine: Option<Box<dyn EngineExecutor>>) -> Self {
        let directory = tempfile::tempdir().unwrap();
        let path = directory.path().canonicalize().unwrap();
        let state = Arc::new(Runtime {
            store: Mutex::new(SessionStore::open(&path, Arc::from("Lời nhắc mẫu")).unwrap()),
            budget: Budget::open(JsonlLedger::open(&path).unwrap()).unwrap(),
            engine,
            embedded: gate.is_embedded(),
            opcos_detected: false,
        });
        Self {
            app: router(state, gate),
            directory,
        }
    }

    fn embedded() -> Self {
        Self::new(Gate::embedded(TEST_HEADER).unwrap(), None)
    }

    async fn call(
        &self,
        method: &str,
        path: &str,
        headers: &[(&str, &str)],
        value: Option<Value>,
    ) -> Response {
        let mut request = Request::builder().method(method).uri(path);
        for &(key, value) in headers {
            request = request.header(key, value);
        }
        let body = if let Some(value) = value {
            request = request.header(header::CONTENT_TYPE, "application/json");
            Body::from(value.to_string())
        } else {
            Body::empty()
        };
        self.app
            .clone()
            .oneshot(request.body(body).unwrap())
            .await
            .unwrap()
    }

    async fn embedded_call(
        &self,
        method: &str,
        path: &str,
        account: &str,
        value: Option<Value>,
    ) -> Response {
        self.call(
            method,
            path,
            &[
                ("x-academy-token", TEST_HEADER),
                ("x-classroom-account", account),
            ],
            value,
        )
        .await
    }

    async fn create(&self, mode: &str) -> String {
        let response = self
            .embedded_call(
                "POST",
                &format!("{API}/sessions"),
                ACCOUNT,
                Some(session_input(mode)),
            )
            .await;
        let body = json_response(response, StatusCode::CREATED).await;
        body["session_id"].as_str().unwrap().to_owned()
    }
}

fn session_input(mode: &str) -> Value {
    json!({"title": "Lớp mẫu", "goal": "Học và thực hành", "mode": mode})
}

async fn json_response(response: Response, expected: StatusCode) -> Value {
    let status = response.status();
    let bytes = to_bytes(response.into_body(), 16_384).await.unwrap();
    assert_eq!(status, expected, "{}", String::from_utf8_lossy(&bytes));
    serde_json::from_slice(&bytes).unwrap()
}

async fn error(response: Response, status: StatusCode, code: &str) -> Value {
    let body = json_response(response, status).await;
    assert_eq!(body["error"]["code"], code);
    body
}

async fn cookie(app: &App, code: &str) -> String {
    let opened = app
        .call("GET", &format!("/?t={code}"), &[("host", HOST)], None)
        .await;
    assert_eq!(opened.status(), StatusCode::SEE_OTHER);
    assert_eq!(opened.headers()[header::LOCATION], "/");
    let cookie = opened.headers()[header::SET_COOKIE].to_str().unwrap();
    for attribute in ["HttpOnly", "SameSite=Strict", "Path=/"] {
        assert!(cookie.contains(attribute));
    }
    cookie.split_once(';').unwrap().0.to_owned()
}

#[tokio::test]
async fn standalone_bootstraps_once_and_serves_only_the_authenticated_origin() {
    let (gate, code) = Gate::standalone(20_480).unwrap();
    let result = EngineResult::success("ignored".to_owned(), "Một ý chính.".to_owned());
    let app = App::new(gate, Some(Box::new(FakeEngine::repeating(result))));
    for (path, headers) in [
        ("/", vec![("host", "outside.invalid")]),
        ("/", vec![("host", HOST), ("host", HOST)]),
        ("/?test=1", vec![("host", HOST)]),
        ("/?t=wrong", vec![("host", HOST)]),
    ] {
        let response = app.call("GET", path, &headers, None).await;
        assert_eq!(response.headers()[header::CACHE_CONTROL], "no-store");
        assert_eq!(response.headers()[header::X_FRAME_OPTIONS], "DENY");
        assert_eq!(response.headers()[header::REFERRER_POLICY], "no-referrer");
        error(response, StatusCode::FORBIDDEN, "forbidden").await;
    }

    let cookie = cookie(&app, &code).await;
    let replay = app
        .call("GET", &format!("/?t={code}"), &[("host", HOST)], None)
        .await;
    error(replay, StatusCode::FORBIDDEN, "forbidden").await;
    let session_path = format!("{API}/sessions");
    for headers in [
        vec![("host", HOST), ("origin", ORIGIN)],
        vec![("host", HOST), ("cookie", &cookie)],
        vec![
            ("host", HOST),
            ("origin", "http://outside.invalid"),
            ("cookie", &cookie),
        ],
        vec![
            ("host", HOST),
            ("origin", ORIGIN),
            ("cookie", &cookie),
            ("cookie", &cookie),
        ],
    ] {
        let response = app
            .call(
                "POST",
                &session_path,
                &headers,
                Some(session_input("tutor")),
            )
            .await;
        error(response, StatusCode::FORBIDDEN, "forbidden").await;
    }

    let auth = &[
        ("host", HOST),
        ("origin", ORIGIN),
        ("cookie", cookie.as_str()),
    ];
    let root = app.call("GET", "/", auth, None).await;
    assert_eq!(root.status(), StatusCode::OK);
    let body = to_bytes(root.into_body(), 128).await.unwrap();
    assert_eq!(body, "Academy Classroom");
    let status = app.call("GET", &format!("{API}/status"), auth, None).await;
    assert_eq!(
        json_response(status, StatusCode::OK).await["engine"]["kind"],
        "fake"
    );
    let created = app
        .call("POST", &session_path, auth, Some(session_input("tutor")))
        .await;
    let session = json_response(created, StatusCode::CREATED).await;
    let turn = app
        .call(
            "POST",
            &format!(
                "{API}/sessions/{}/ask",
                session["session_id"].as_str().unwrap()
            ),
            auth,
            Some(json!({"text":"Bài học hôm nay là gì?"})),
        )
        .await;
    assert_eq!(
        json_response(turn, StatusCode::OK).await["events"][0]["data"]["text"],
        "Một ý chính."
    );
}

#[tokio::test]
async fn embedded_requires_a_single_credential_and_explicit_account_for_sessions() {
    assert!(Gate::embedded("too-short").is_none());
    assert!(Gate::embedded(&format!(" {TEST_HEADER}")).is_none());
    assert!(Gate::embedded(&format!("{TEST_HEADER}\ninvalid")).is_none());
    let app = App::embedded();
    for headers in [
        vec![],
        vec![("x-academy-token", "wrong")],
        vec![
            ("x-academy-token", TEST_HEADER),
            ("x-academy-token", TEST_HEADER),
        ],
    ] {
        let response = app
            .call("GET", &format!("{API}/status"), &headers, None)
            .await;
        error(response, StatusCode::UNAUTHORIZED, "unauthorized").await;
    }
    let auth = &[("x-academy-token", TEST_HEADER)];
    let status = app.call("GET", &format!("{API}/status"), auth, None).await;
    assert_eq!(
        json_response(status, StatusCode::OK).await["engine"]["kind"],
        "host"
    );

    let long = "a".repeat(513);
    for account in ["", " padded ", long.as_str()] {
        let response = app
            .embedded_call("GET", &format!("{API}/sessions"), account, None)
            .await;
        error(response, StatusCode::BAD_REQUEST, "account_required").await;
    }
    let response = app
        .call("GET", &format!("{API}/sessions"), auth, None)
        .await;
    error(response, StatusCode::BAD_REQUEST, "account_required").await;
    let response = app.call("GET", "/unregistered", auth, None).await;
    error(response, StatusCode::NOT_FOUND, "not_found").await;
    let response = app
        .call("DELETE", &format!("{API}/settings"), auth, None)
        .await;
    error(
        response,
        StatusCode::METHOD_NOT_ALLOWED,
        "method_not_allowed",
    )
    .await;
}

#[tokio::test]
async fn session_document_and_settings_routes_keep_their_contract() {
    let app = App::embedded();
    let settings_path = format!("{API}/settings");
    let initial = app
        .embedded_call("GET", &settings_path, ACCOUNT, None)
        .await;
    assert_eq!(
        json_response(initial, StatusCode::OK).await["max_model_turns_per_session"],
        40
    );
    let small_budget = json!({"max_model_turns_per_session": 3, "max_model_turns_per_day": 1});
    let updated = app
        .embedded_call("PUT", &settings_path, ACCOUNT, Some(small_budget))
        .await;
    assert_eq!(
        json_response(updated, StatusCode::OK).await["max_model_turns_per_day"],
        1
    );
    let rejected = app
        .embedded_call(
            "PUT",
            &settings_path,
            ACCOUNT,
            Some(json!({
                "max_model_turns_per_session": 0, "max_model_turns_per_day": 1
            })),
        )
        .await;
    error(rejected, StatusCode::BAD_REQUEST, "setting_out_of_range").await;

    let created_path = format!("{API}/sessions");
    let too_long = app
        .embedded_call(
            "POST",
            &created_path,
            ACCOUNT,
            Some(json!({
                "title": "a".repeat(1025), "goal": "", "mode": "tutor"
            })),
        )
        .await;
    error(too_long, StatusCode::BAD_REQUEST, "invalid_request").await;
    let invalid_mode = app
        .embedded_call(
            "POST",
            &created_path,
            ACCOUNT,
            Some(session_input("unknown")),
        )
        .await;
    error(invalid_mode, StatusCode::BAD_REQUEST, "invalid_request").await;

    let session = app.create("tutor").await;
    let path = format!("{API}/sessions/{session}");
    let before = app.embedded_call("GET", &path, ACCOUNT, None).await;
    let before = json_response(before, StatusCode::OK).await;
    assert_eq!(before["document"], Value::Null);
    assert_eq!(before["budget"]["cap"], 3);
    let denied = app.embedded_call("GET", &path, OTHER, None).await;
    error(denied, StatusCode::NOT_FOUND, "not_found").await;
    let own = app.embedded_call("GET", &created_path, ACCOUNT, None).await;
    assert_eq!(
        json_response(own, StatusCode::OK).await["sessions"][0]["session_id"],
        session
    );
    let others = app.embedded_call("GET", &created_path, OTHER, None).await;
    assert_eq!(
        json_response(others, StatusCode::OK).await["sessions"],
        json!([])
    );

    let document = format!("{path}/document");
    for (filename, encoded, status, code) in [
        ("", "YQ==", StatusCode::BAD_REQUEST, "invalid_request"),
        (
            "a.txt",
            "not base64",
            StatusCode::BAD_REQUEST,
            "invalid_request",
        ),
        (
            "a.pdf",
            "YQ==",
            StatusCode::UNSUPPORTED_MEDIA_TYPE,
            "converter_missing",
        ),
        (
            "a.txt",
            "/w==",
            StatusCode::BAD_REQUEST,
            "document_not_utf8",
        ),
        ("a.txt", "", StatusCode::BAD_REQUEST, "document_empty"),
    ] {
        let rejected = app
            .embedded_call(
                "POST",
                &document,
                ACCOUNT,
                Some(json!({
                    "filename":filename, "content_base64":encoded
                })),
            )
            .await;
        error(rejected, status, code).await;
    }
    let too_large = STANDARD.encode("a".repeat(80_001));
    let rejected = app
        .embedded_call(
            "POST",
            &document,
            ACCOUNT,
            Some(json!({
                "filename": "large.txt", "content_base64": too_large
            })),
        )
        .await;
    error(
        rejected,
        StatusCode::PAYLOAD_TOO_LARGE,
        "document_too_large",
    )
    .await;
    let oversized = app
        .embedded_call(
            "POST",
            &document,
            ACCOUNT,
            Some(json!({
                "filename": "large.txt", "content_base64": "a".repeat(2_800_001)
            })),
        )
        .await;
    error(
        oversized,
        StatusCode::PAYLOAD_TOO_LARGE,
        "request_too_large",
    )
    .await;
    let saved = app
        .embedded_call(
            "POST",
            &document,
            ACCOUNT,
            Some(json!({
                "filename": "fixture.md", "content_base64": STANDARD.encode("# Một\nNội dung mẫu")
            })),
        )
        .await;
    assert_eq!(json_response(saved, StatusCode::OK).await["chunks"], 1);
    let detail = app.embedded_call("GET", &path, ACCOUNT, None).await;
    assert_eq!(
        json_response(detail, StatusCode::OK).await["document"]["chunks"],
        1
    );

    let ask = format!("{path}/ask");
    let empty = app
        .embedded_call("POST", &ask, ACCOUNT, Some(json!({"text":" "})))
        .await;
    error(empty, StatusCode::BAD_REQUEST, "invalid_question").await;
    let turn = app
        .embedded_call("POST", &ask, ACCOUNT, Some(json!({"text":"Hỏi một câu"})))
        .await;
    assert_eq!(
        json_response(turn, StatusCode::OK).await["status"],
        "needs_engine"
    );
    let exhausted = app
        .embedded_call("POST", &ask, ACCOUNT, Some(json!({"text":"Hỏi tiếp"})))
        .await;
    let exhausted = error(exhausted, StatusCode::CONFLICT, "budget_exhausted").await;
    assert!(exhausted["error"]["message"]
        .as_str()
        .unwrap()
        .contains("daily"));
    let classroom = app.create("classroom").await;
    let reserved = app
        .embedded_call(
            "POST",
            &format!("{API}/sessions/{classroom}/ask"),
            ACCOUNT,
            Some(json!({"text":"later"})),
        )
        .await;
    error(reserved, StatusCode::NOT_IMPLEMENTED, "not_implemented").await;
    let reserved = app
        .embedded_call("POST", &format!("{path}/quiz/answers"), ACCOUNT, None)
        .await;
    error(reserved, StatusCode::NOT_IMPLEMENTED, "not_implemented").await;
}

#[tokio::test]
async fn host_result_is_owned_replayable_only_after_write_failure_and_streamed() {
    let app = App::embedded();
    let session = app.create("tutor").await;
    let path = format!("{API}/sessions/{session}");
    let denied = app
        .embedded_call("GET", &format!("{path}/events"), OTHER, None)
        .await;
    error(denied, StatusCode::NOT_FOUND, "not_found").await;
    let rejected = app
        .embedded_call("GET", &format!("{path}/events?after=x"), ACCOUNT, None)
        .await;
    error(rejected, StatusCode::BAD_REQUEST, "invalid_request").await;
    let turn = app
        .embedded_call(
            "POST",
            &format!("{path}/ask"),
            ACCOUNT,
            Some(json!({"text":"Câu hỏi"})),
        )
        .await;
    let pending = json_response(turn, StatusCode::OK).await;
    let step = pending["step_id"].as_str().unwrap();
    let request = pending["engine_requests"][0]["request_id"]
        .as_str()
        .unwrap();
    let result = EngineResult::success(request.to_owned(), "Câu trả lời".to_owned());
    let result = json!({"results": [result]});
    let result_path = format!("/host/v1/steps/{step}/results");
    let denied = app
        .embedded_call("POST", &result_path, OTHER, Some(result.clone()))
        .await;
    error(denied, StatusCode::NOT_FOUND, "not_found").await;
    for invalid in [
        json!({"results": []}),
        json!({"results": [{"request_id":request}]}),
    ] {
        let rejected = app
            .embedded_call("POST", &result_path, ACCOUNT, Some(invalid))
            .await;
        error(rejected, StatusCode::BAD_REQUEST, "invalid_request").await;
    }

    let stream = app
        .embedded_call("GET", &format!("{path}/events?after=0"), ACCOUNT, None)
        .await;
    assert_eq!(stream.status(), StatusCode::OK);
    assert_eq!(stream.headers()[header::CONTENT_TYPE], "text/event-stream");
    let mut body = stream.into_body().into_data_stream();
    let next = tokio::spawn(async move { body.next().await.unwrap().unwrap() });

    let events = app
        .directory
        .path()
        .join("sessions")
        .join(&session)
        .join("events.jsonl");
    std::fs::create_dir(&events).unwrap();
    let failed = app
        .embedded_call("POST", &result_path, ACCOUNT, Some(result.clone()))
        .await;
    error(
        failed,
        StatusCode::INTERNAL_SERVER_ERROR,
        "classroom_unavailable",
    )
    .await;
    std::fs::remove_dir(&events).unwrap();

    let done = app
        .embedded_call("POST", &result_path, ACCOUNT, Some(result.clone()))
        .await;
    let answer = json_response(done, StatusCode::OK).await;
    assert_eq!(answer["events"][0]["seq"], 1);
    assert_eq!(answer["events"][0]["data"]["text"], "Câu trả lời");
    let data = tokio::time::timeout(Duration::from_secs(2), next)
        .await
        .unwrap()
        .unwrap();
    let data = std::str::from_utf8(&data).unwrap();
    assert!(data.contains("id: 1"));
    assert!(data.contains("Câu trả lời"));
    let replay = app
        .embedded_call("POST", &result_path, ACCOUNT, Some(result))
        .await;
    error(replay, StatusCode::CONFLICT, "step_result_stale").await;
}

#[tokio::test]
async fn standalone_without_an_engine_exposes_a_safe_unavailable_state() {
    let (gate, code) = Gate::standalone(20_480).unwrap();
    let app = App::new(gate, None);
    let cookie = cookie(&app, &code).await;
    let headers = &[
        ("host", HOST),
        ("origin", ORIGIN),
        ("cookie", cookie.as_str()),
    ];
    let status = app
        .call("GET", &format!("{API}/status"), headers, None)
        .await;
    assert_eq!(
        json_response(status, StatusCode::OK).await["engine"]["ready"],
        false
    );
    let created = app
        .call(
            "POST",
            &format!("{API}/sessions"),
            headers,
            Some(session_input("tutor")),
        )
        .await;
    let created = json_response(created, StatusCode::CREATED).await;
    let ask = app
        .call(
            "POST",
            &format!(
                "{API}/sessions/{}/ask",
                created["session_id"].as_str().unwrap()
            ),
            headers,
            Some(json!({"text":"Câu hỏi"})),
        )
        .await;
    error(ask, StatusCode::CONFLICT, "engine_unsafe").await;
}
