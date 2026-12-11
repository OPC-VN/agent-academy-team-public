use axum::Router;
use std::path::PathBuf;

#[cfg(debug_assertions)]
pub use crate::engines::winjob::ProcessWitness;

#[cfg(debug_assertions)]
mod debug {
    use super::*;
    use axum::{
        extract::{DefaultBodyLimit, State},
        http::StatusCode,
        routing::post,
        Json,
    };
    use serde::Deserialize;
    use std::time::Duration;
    use tokio::{process::Command, sync::watch};

    use crate::engines::process::{run_child, ChildRun};

    #[derive(Clone)]
    struct SliceState {
        executable: PathBuf,
        marker: Option<PathBuf>,
    }

    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct SliceRequest {
        stdin: String,
        timeout_ms: u64,
        #[serde(default)]
        sleep: bool,
    }

    pub(super) fn router(executable: PathBuf, marker: Option<PathBuf>) -> Router {
        Router::new()
            .route("/api/classroom/_slice/run", post(run))
            .layer(DefaultBodyLimit::max(100_000))
            .with_state(SliceState { executable, marker })
    }

    async fn run(
        State(state): State<SliceState>,
        Json(input): Json<SliceRequest>,
    ) -> Result<Json<ChildRun>, StatusCode> {
        if !(1..=15_000).contains(&input.timeout_ms) {
            return Err(StatusCode::BAD_REQUEST);
        }
        let mut command = Command::new(state.executable);
        command.arg("__sleeper");
        if input.sleep {
            command.arg(state.marker.ok_or(StatusCode::BAD_REQUEST)?);
        }
        let (cancel, watch) = watch::channel(false);
        let task = tokio::spawn(async move {
            run_child(
                command,
                &input.stdin,
                Duration::from_millis(input.timeout_ms),
                watch,
            )
            .await
        });
        // The connection dropping this handler closes the sender and cancels the worker.
        let result = task.await;
        drop(cancel);
        result
            .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?
            .map(Json)
            .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)
    }
}

/// Windows harness router. Release builds register no diagnostic route.
#[cfg(debug_assertions)]
pub fn router(executable: PathBuf, marker: Option<PathBuf>) -> Router {
    debug::router(executable, marker)
}

#[cfg(not(debug_assertions))]
pub fn router(_: PathBuf, _: Option<PathBuf>) -> Router {
    Router::new()
}
