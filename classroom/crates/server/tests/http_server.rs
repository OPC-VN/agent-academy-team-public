#![allow(clippy::expect_used, clippy::unwrap_used)]

use serde_json::{json, Value};
use std::{
    io::{BufRead, BufReader, Read, Write},
    net::TcpStream,
    path::Path,
    process::{Child, Command, Stdio},
    time::Duration,
};

const ACCOUNT: &str = "classroom-test-a";
const OTHER: &str = "classroom-test-b";
const TEST_HEADER_VALUE: &str = "synthetic-integration-credential-0123456789";
const API: &str = "/api/classroom";

struct Server {
    child: Child,
    ready: Value,
    port: u16,
}

impl Server {
    fn spawn(data: &Path, mode: &str, engine: bool) -> Self {
        let (mut server, line) = Self::launch(data, mode, engine);
        server.ready = serde_json::from_str(&line).expect("server must produce readiness JSON");
        server.port = server.ready["port"].as_u64().expect("assigned port") as u16;
        assert_eq!(server.ready["ready"], true);
        assert_eq!(server.ready["mode"], mode);
        server
    }

    fn launch(data: &Path, mode: &str, engine: bool) -> (Self, String) {
        let mut cmd = Command::new(env!("CARGO_BIN_EXE_academy-classroom"));
        cmd.args(["serve", "--mode", mode, "--data-dir"])
            .arg(data)
            .arg("--repo-root")
            .arg(Path::new(env!("CARGO_MANIFEST_DIR")).join("../.."))
            .stdout(Stdio::piped())
            .stderr(Stdio::null());
        if engine {
            cmd.args(["--engine", "fake"]);
        }
        if mode == "embedded" {
            cmd.env("ACADEMY_CLASSROOM_TOKEN", TEST_HEADER_VALUE);
        }
        let child = cmd.spawn().expect("spawn test server");
        let mut server = Self {
            child,
            ready: Value::Null,
            port: 0,
        };
        let stdout = server.child.stdout.take().expect("stdout pipe");
        let (sender, receiver) = std::sync::mpsc::channel();
        std::thread::spawn(move || {
            let mut line = String::new();
            let result = BufReader::new(stdout).read_line(&mut line).map(|_| line);
            let _ = sender.send(result);
        });
        let line = receiver
            .recv_timeout(Duration::from_secs(10))
            .expect("server readiness deadline")
            .expect("ready line");
        (server, line)
    }

    fn embedded(data: &Path) -> Self {
        Self::spawn(data, "embedded", false)
    }

    fn host(&self) -> String {
        format!("127.0.0.1:{}", self.port)
    }

    fn authenticated(&self, method: &str, path: &str, account: &str, body: Option<Value>) -> Reply {
        self.request(
            method,
            path,
            &self.host(),
            &[
                ("X-Academy-Token", TEST_HEADER_VALUE),
                ("X-Classroom-Account", account),
            ],
            body,
        )
    }

    fn request(
        &self,
        method: &str,
        path: &str,
        host: &str,
        headers: &[(&str, &str)],
        body: Option<Value>,
    ) -> Reply {
        let mut connection = self.connect(method, path, host, headers, body);
        let mut output = String::new();
        connection.read_to_string(&mut output).expect("response");
        let (head, body) = output.split_once("\r\n\r\n").expect("HTTP response");
        Reply {
            head: head.to_owned(),
            body: body.to_owned(),
        }
    }

    fn connect(
        &self,
        method: &str,
        path: &str,
        host: &str,
        headers: &[(&str, &str)],
        body: Option<Value>,
    ) -> TcpStream {
        let mut connection = TcpStream::connect(self.host()).expect("loopback connection");
        connection
            .set_read_timeout(Some(Duration::from_secs(5)))
            .expect("socket read timeout");
        write!(
            connection,
            "{method} {path} HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n"
        )
        .unwrap();
        for (key, value) in headers {
            write!(connection, "{key}: {value}\r\n").unwrap();
        }
        if let Some(body) = body {
            let body = body.to_string();
            write!(
                connection,
                "Content-Type: application/json\r\nContent-Length: {}\r\n\r\n{}",
                body.len(),
                body
            )
            .unwrap();
        } else {
            write!(connection, "\r\n").unwrap();
        }
        connection
    }

    fn new_session(&self, account: &str) -> String {
        let created = self.authenticated(
            "POST",
            &format!("{API}/sessions"),
            account,
            Some(json!({"title":"Demo","goal":"Learn","mode":"tutor"})),
        );
        assert_eq!(created.status(), 201, "{}", created.body);
        created.json()["session_id"].as_str().unwrap().to_owned()
    }

    fn ask(&self, session: &str, account: &str) -> Reply {
        self.authenticated(
            "POST",
            &format!("{API}/sessions/{session}/ask"),
            account,
            Some(json!({"text":"Một câu hỏi"})),
        )
    }

    fn result(&self, request: &Value, account: &str) -> Reply {
        let step = request["step_id"].as_str().unwrap();
        self.authenticated(
            "POST",
            &format!("/host/v1/steps/{step}/results"),
            account,
            Some(json!({"results":[{
                "request_id": request["engine_requests"][0]["request_id"],
                "ok": true, "text": "Một câu trả lời", "tool_used": false,
                "duration_ms": 0, "model_requested": "fake", "model": null,
                "engine_version": null, "tokens_in": null, "tokens_out": null,
                "timings": {"spawn_to_first_event_ms":null,"first_event_to_done_ms":null},
                "error_code": null
            }]})),
        )
    }
}

impl Drop for Server {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

struct Reply {
    head: String,
    body: String,
}

impl Reply {
    fn status(&self) -> u16 {
        self.head
            .split_whitespace()
            .nth(1)
            .unwrap()
            .parse()
            .unwrap()
    }

    fn json(&self) -> Value {
        serde_json::from_str(&self.body).expect("JSON response")
    }
}

#[test]
fn embedded_requires_token_exit_2() {
    let tmp = tempfile::tempdir().unwrap();
    let arg = tmp.path();
    let output = Command::new(env!("CARGO_BIN_EXE_academy-classroom"))
        .args(["serve", "--mode", "embedded", "--data-dir"])
        .arg(arg)
        .env_remove("ACADEMY_CLASSROOM_TOKEN")
        .output()
        .unwrap();
    assert_eq!(output.status.code(), Some(2));
    assert!(output.stdout.is_empty());
    assert!(String::from_utf8_lossy(&output.stderr).contains("ACADEMY_CLASSROOM_TOKEN"));
}

#[test]
fn data_directory_cannot_switch_authentication_modes() {
    let tmp = tempfile::tempdir().unwrap();
    let embedded = Server::embedded(tmp.path());
    embedded.new_session("standalone");
    drop(embedded);
    let (mut standalone, ready) = Server::launch(tmp.path(), "standalone", false);
    assert!(ready.is_empty(), "wrong mode must not become ready");
    assert_eq!(standalone.child.wait().unwrap().code(), Some(2));
    let embedded = Server::embedded(tmp.path());
    assert_eq!(
        embedded
            .authenticated("GET", &format!("{API}/sessions"), "standalone", None)
            .json()["sessions"]
            .as_array()
            .unwrap()
            .len(),
        1
    );
}

#[test]
fn standalone_rejects_foreign_host() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::spawn(tmp.path(), "standalone", false);
    let response = server.request("GET", &format!("{API}/status"), "invalid.test", &[], None);
    assert_eq!(response.status(), 403);
}

#[test]
fn standalone_write_without_cookie_403() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::spawn(tmp.path(), "standalone", false);
    let origin = format!("http://{}", server.host());
    let response = server.request(
        "POST",
        &format!("{API}/sessions"),
        &server.host(),
        &[("Origin", &origin)],
        Some(json!({"title":"Demo","goal":"Learn","mode":"tutor"})),
    );
    assert_eq!(response.status(), 403);
}

#[test]
#[cfg(debug_assertions)]
fn standalone_exchanges_open_code_once_and_answers_with_fake_engine() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::spawn(tmp.path(), "standalone", true);
    let url = server.ready["open_url"].as_str().unwrap();
    let origin = format!("http://{}", server.host());
    let path = url.strip_prefix(&origin).expect("open URL is on loopback");
    let opened = server.request("GET", path, &server.host(), &[], None);
    assert_eq!(opened.status(), 303);
    let set_cookie = opened
        .head
        .lines()
        .find_map(|line| line.strip_prefix("set-cookie: "))
        .expect("session cookie");
    assert!(set_cookie.starts_with("cls_session="));
    for attr in ["HttpOnly", "SameSite=Strict", "Path=/"] {
        assert!(set_cookie.contains(attr));
    }
    let cookie = set_cookie.split(';').next().unwrap();
    let headers = [("Origin", origin.as_str()), ("Cookie", cookie)];
    let repeated = server.request("GET", path, &server.host(), &[], None);
    assert_eq!(repeated.status(), 403);
    let session = server
        .request(
            "POST",
            &format!("{API}/sessions"),
            &server.host(),
            &headers,
            Some(json!({"title":"Demo","goal":"Learn","mode":"tutor"})),
        )
        .json();
    let id = session["session_id"].as_str().unwrap();
    let response = server.request(
        "POST",
        &format!("{API}/sessions/{id}/ask"),
        &server.host(),
        &headers,
        Some(json!({"text":"Xin chào"})),
    );
    assert_eq!(response.status(), 200);
    assert_eq!(response.json()["status"], "done");
    assert!(response.body.contains("utterance"));
    assert!(response.head.contains("cache-control: no-store"));
    assert!(response.head.contains("x-frame-options: DENY"));
    let rejected = server.request(
        "POST",
        &format!("{API}/sessions/{id}/ask"),
        &server.host(),
        &[("Origin", "http://invalid.test"), ("Cookie", cookie)],
        Some(json!({"text":"Xin chào"})),
    );
    assert_eq!(rejected.status(), 403);
}

#[test]
fn embedded_route_without_header_401() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::embedded(tmp.path());
    assert_eq!(server.ready["api"], "classroom/1");
    assert!(!server.ready.to_string().contains(TEST_HEADER_VALUE));
    for (method, path) in [
        ("GET", format!("{API}/status")),
        ("GET", "/".into()),
        ("POST", "/host/v1/steps/unknown/results".into()),
    ] {
        let response = server.request(method, &path, &server.host(), &[], None);
        assert_eq!(response.status(), 401);
        assert!(!response.body.contains(TEST_HEADER_VALUE));
    }
}

#[test]
fn embedded_reports_limits_and_lists_only_owned_sessions() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::embedded(tmp.path());
    let first = server.new_session(ACCOUNT);
    let second = server.new_session(OTHER);
    let status = server.authenticated("GET", &format!("{API}/status"), ACCOUNT, None);
    assert_eq!(status.json()["budget"]["daily_cap"], 120);
    assert_eq!(status.json()["engine"]["kind"], "host");
    let settings = server.authenticated("GET", &format!("{API}/settings"), ACCOUNT, None);
    assert_eq!(settings.json()["max_model_turns_per_session"], 40);
    let listing = server.authenticated("GET", &format!("{API}/sessions"), ACCOUNT, None);
    assert_eq!(listing.json()["sessions"].as_array().unwrap().len(), 1);
    assert_eq!(listing.json()["sessions"][0]["session_id"], first);
    assert!(!listing.body.contains(&second));
    assert_eq!(
        server
            .authenticated("GET", &format!("{API}/sessions/{first}"), OTHER, None)
            .status(),
        404
    );
}

#[test]
fn later_sprint_routes_report_501_to_the_account_owner() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::embedded(tmp.path());
    let created = server.authenticated(
        "POST",
        &format!("{API}/sessions"),
        ACCOUNT,
        Some(json!({"title":"Demo","goal":"Learn","mode":"classroom"})),
    );
    let session = created.json();
    let id = session["session_id"].as_str().unwrap();
    for (method, route) in [
        ("POST", "ask"),
        ("POST", "outline/generate"),
        ("PUT", "outline"),
        ("POST", "outline/approve"),
        ("POST", "script/generate"),
        ("POST", "playback"),
        ("POST", "quiz/answers"),
    ] {
        let path = format!("{API}/sessions/{id}/{route}");
        let response = server.authenticated(method, &path, ACCOUNT, Some(json!({"text":"Demo"})));
        assert_eq!(response.status(), 501, "{route}");
        assert_eq!(response.json()["error"]["code"], "not_implemented");
        assert_eq!(
            server.authenticated(method, &path, OTHER, None).status(),
            404
        );
    }
}

#[test]
fn invalid_doc_and_settings_return_safe_errors() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::embedded(tmp.path());
    let id = server.new_session(ACCOUNT);
    let invalid = server.authenticated(
        "PUT",
        &format!("{API}/settings"),
        ACCOUNT,
        Some(json!({"max_model_turns_per_session": 0,"max_model_turns_per_day": 120})),
    );
    assert_eq!(invalid.json()["error"]["code"], "setting_out_of_range");
    let path = format!("{API}/sessions/{id}/document");
    let unknown = server.authenticated(
        "POST",
        &path,
        ACCOUNT,
        Some(json!({"filename":"demo.pdf","content_base64":"eA=="})),
    );
    assert_eq!(unknown.status(), 415);
    assert_eq!(unknown.json()["error"]["code"], "converter_missing");
    let invalid = server.authenticated(
        "POST",
        &path,
        ACCOUNT,
        Some(json!({"filename":"demo.txt","content_base64":"not base64"})),
    );
    assert_eq!(invalid.status(), 400);
    assert!(!invalid.body.contains("not base64"));
}

#[cfg(not(debug_assertions))]
#[test]
fn release_rejects_fake_engine() {
    let output = Command::new(env!("CARGO_BIN_EXE_academy-classroom"))
        .args(["serve", "--mode", "standalone", "--engine", "fake"])
        .output()
        .unwrap();
    assert_eq!(output.status.code(), Some(2));
    assert!(output.stdout.is_empty());
}

#[test]
fn ask_in_embedded_returns_needs_engine() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::embedded(tmp.path());
    let id = server.new_session(ACCOUNT);
    let ask = server.ask(&id, ACCOUNT).json();
    assert_eq!(ask["status"], "needs_engine");
    assert_eq!(ask["engine_requests"].as_array().unwrap().len(), 1);
    assert_eq!(ask["engine_requests"][0]["purpose"], "tutor_answer");
    assert_eq!(ask["engine_requests"][0]["session_id"], id);
}

#[test]
fn host_results_complete_step() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::embedded(tmp.path());
    let id = server.new_session(ACCOUNT);
    let ask = server.ask(&id, ACCOUNT).json();
    let response = server.result(&ask, ACCOUNT);
    assert_eq!(response.status(), 200);
    assert_eq!(response.json()["status"], "done");
    assert!(response.body.contains("Một câu trả lời"));
}

#[test]
fn host_can_retry_a_result_after_an_event_write_error() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::embedded(tmp.path());
    let id = server.new_session(ACCOUNT);
    let ask = server.ask(&id, ACCOUNT).json();
    let blocked = tmp.path().join("sessions").join(&id).join("events.jsonl");
    std::fs::create_dir(&blocked).unwrap();
    assert_eq!(server.result(&ask, ACCOUNT).status(), 500);
    std::fs::remove_dir(blocked).unwrap();
    let retry = server.result(&ask, ACCOUNT);
    assert_eq!(retry.status(), 200);
    assert_eq!(retry.json()["events"].as_array().unwrap().len(), 1);
    assert_eq!(server.result(&ask, ACCOUNT).status(), 409);
    let detail = server.authenticated("GET", &format!("{API}/sessions/{id}"), ACCOUNT, None);
    assert_eq!(detail.json()["budget"]["used"], 1);
}

#[test]
fn document_update_recovers_the_derived_files_together() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::embedded(tmp.path());
    let id = server.new_session(ACCOUNT);
    let blocked = tmp.path().join("sessions").join(&id).join("chunks.json");
    std::fs::create_dir(&blocked).unwrap();
    let reply = server.authenticated(
        "POST",
        &format!("{API}/sessions/{id}/document"),
        ACCOUNT,
        Some(json!({"filename":"example.md","content_base64":"IyBUb3BpYwoKVGVzdAo="})),
    );
    assert_eq!(reply.status(), 500);
    drop(server);
    std::fs::remove_dir(blocked).unwrap();
    let reopened = Server::embedded(tmp.path());
    let detail = reopened.authenticated("GET", &format!("{API}/sessions/{id}"), ACCOUNT, None);
    assert_eq!(detail.json()["document"]["chunks"], 1);
    assert!(!tmp
        .path()
        .join("sessions")
        .join(&id)
        .join(".document-pending.json")
        .exists());
}

#[test]
fn data_written_under_data_dir_only() {
    let tmp = tempfile::tempdir().unwrap();
    let data = tmp.path().join("data");
    let server = Server::embedded(&data);
    let id = server.new_session(ACCOUNT);
    let doc = server.authenticated(
        "POST",
        &format!("{API}/sessions/{id}/document"),
        ACCOUNT,
        Some(json!({"filename":"example.md","content_base64":"IyBUb3BpYwoKVGVzdAo="})),
    );
    assert_eq!(doc.status(), 200);
    let ask = server.ask(&id, ACCOUNT).json();
    assert_eq!(server.result(&ask, ACCOUNT).status(), 200);
    let session = data.join("sessions").join(&id);
    for file in ["session.json", "document.md", "chunks.json", "events.jsonl"] {
        assert!(session.join(file).is_file(), "missing {file}");
    }
    assert_eq!(std::fs::read_dir(tmp.path()).unwrap().count(), 1);
    drop(server);
    let reopened = Server::embedded(&data);
    assert_eq!(
        reopened
            .authenticated("GET", &format!("{API}/sessions/{id}"), ACCOUNT, None)
            .json()["document"]["chunks"],
        1
    );
}

#[test]
fn sse_streams_events_after_seq() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::embedded(tmp.path());
    let id = server.new_session(ACCOUNT);
    let ask = server.ask(&id, ACCOUNT).json();
    let first = server.result(&ask, ACCOUNT).json();
    let cursor = first["events"].as_array().unwrap().last().unwrap()["seq"]
        .as_u64()
        .unwrap();
    let client = server.connect(
        "GET",
        &format!("{API}/sessions/{id}/events?after={cursor}"),
        &server.host(),
        &[
            ("X-Academy-Token", TEST_HEADER_VALUE),
            ("X-Classroom-Account", ACCOUNT),
        ],
        None,
    );
    let ask = server.ask(&id, ACCOUNT).json();
    let second = server.result(&ask, ACCOUNT).json();
    let next = second["events"][0]["seq"].as_u64().unwrap();
    let mut seen = Vec::new();
    let mut reader = BufReader::new(client);
    loop {
        let mut line = String::new();
        assert!(reader.read_line(&mut line).expect("next SSE event") > 0);
        if let Some(id) = line.strip_prefix("id: ") {
            seen.push(id.trim().parse::<u64>().unwrap());
            break;
        }
    }
    assert_eq!(seen, vec![next]);
}

#[test]
fn other_account_events_404() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::embedded(tmp.path());
    let id = server.new_session(ACCOUNT);
    for path in [
        format!("{API}/sessions/{id}/events"),
        format!("{API}/sessions/{id}"),
    ] {
        assert_eq!(
            server.authenticated("GET", &path, OTHER, None).status(),
            404
        );
    }
    let ask = server.ask(&id, ACCOUNT).json();
    assert_eq!(server.result(&ask, OTHER).status(), 404);
    assert_eq!(server.result(&ask, ACCOUNT).status(), 200);
}

#[test]
fn double_submit_one_reservation() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::embedded(tmp.path());
    let reply = server.authenticated(
        "PUT",
        &format!("{API}/settings"),
        ACCOUNT,
        Some(json!({"max_model_turns_per_session": 1, "max_model_turns_per_day": 120})),
    );
    assert_eq!(reply.status(), 200);
    let id = server.new_session(ACCOUNT);
    let (first, second) = std::thread::scope(|scope| {
        let first = scope.spawn(|| server.ask(&id, ACCOUNT));
        let second = scope.spawn(|| server.ask(&id, ACCOUNT));
        (first.join().unwrap(), second.join().unwrap())
    });
    let replies = [first.json(), second.json()];
    assert_eq!(
        replies
            .iter()
            .filter(|r| r["status"] == "needs_engine")
            .count(),
        1
    );
    assert_eq!(
        replies
            .iter()
            .filter(|r| r["error"]["code"] == "budget_exhausted")
            .count(),
        1
    );
}

#[test]
fn stale_host_result_rejected() {
    let tmp = tempfile::tempdir().unwrap();
    let server = Server::embedded(tmp.path());
    let id = server.new_session(ACCOUNT);
    let completed = server.ask(&id, ACCOUNT).json();
    assert_eq!(server.result(&completed, ACCOUNT).status(), 200);
    assert_eq!(
        server.result(&completed, ACCOUNT).json()["error"]["code"],
        "step_result_stale"
    );
    let waiting = server.ask(&id, ACCOUNT).json();
    drop(server);
    let reopened = Server::embedded(tmp.path());
    assert_eq!(
        reopened.result(&waiting, ACCOUNT).json()["error"]["code"],
        "step_result_stale"
    );
}
