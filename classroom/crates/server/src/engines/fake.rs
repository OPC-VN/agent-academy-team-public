use super::EngineExecutor;
use classroom_core::step::{EngineErrorCode, EngineRequest, EngineResult};
use std::{collections::VecDeque, future::Future, pin::Pin, sync::Mutex};

pub struct FakeEngine {
    replies: Replies,
}

enum Replies {
    Scripted(Mutex<VecDeque<EngineResult>>),
    Repeating(EngineResult),
}

impl FakeEngine {
    pub fn scripted(results: Vec<EngineResult>) -> Self {
        Self {
            replies: Replies::Scripted(Mutex::new(results.into())),
        }
    }

    pub fn repeating(result: EngineResult) -> Self {
        Self {
            replies: Replies::Repeating(result),
        }
    }
}

impl EngineExecutor for FakeEngine {
    fn run<'a>(
        &'a self,
        request: &'a EngineRequest,
    ) -> Pin<Box<dyn Future<Output = EngineResult> + Send + 'a>> {
        Box::pin(async {
            let result = match &self.replies {
                Replies::Scripted(replies) => {
                    replies.lock().ok().and_then(|mut queue| queue.pop_front())
                }
                Replies::Repeating(reply) => Some(reply.clone()),
            };
            let mut result = result.unwrap_or_else(|| {
                EngineResult::failure(request.request_id.clone(), EngineErrorCode::Error)
            });
            result.request_id.clone_from(&request.request_id);
            result.model_requested = "fake".to_owned();
            result
        })
    }
}
