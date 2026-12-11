use academy_classroom::engines::{fake::FakeEngine, EngineExecutor};
use classroom_core::{
    ledger::Purpose,
    step::{EngineErrorCode, EngineRequest, EngineResult},
};

fn request(id: &str) -> EngineRequest {
    EngineRequest {
        request_id: id.into(),
        step_id: "step-1".into(),
        session_id: "session-1".into(),
        purpose: Purpose::TutorAnswer,
        role_id: "tutor".into(),
        prompt: "Câu hỏi mẫu".into(),
        max_output_words: 150,
        timeout_ms: 120_000,
    }
}

#[tokio::test]
async fn fake_engine_replays_script_in_order_and_correlates_request_ids() {
    let engine = FakeEngine::scripted(vec![
        EngineResult::success("script-id".into(), "Một".into()),
        EngineResult::failure("script-id".into(), EngineErrorCode::Timeout),
    ]);

    let first = engine.run(&request("request-one")).await;
    assert_eq!(first.request_id, "request-one");
    assert_eq!(first.text, "Một");
    assert!(first.ok);

    let second = engine.run(&request("request-two")).await;
    assert_eq!(second.request_id, "request-two");
    assert_eq!(second.error_code, Some(EngineErrorCode::Timeout));

    let empty = engine.run(&request("request-three")).await;
    assert_eq!(empty.request_id, "request-three");
    assert_eq!(empty.error_code, Some(EngineErrorCode::Error));
}
