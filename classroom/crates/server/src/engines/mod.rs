use classroom_core::step::{EngineRequest, EngineResult};
use std::{future::Future, pin::Pin};

pub mod fake;
#[cfg(windows)]
pub mod process;
#[cfg(windows)]
pub(crate) mod winjob;

pub trait EngineExecutor: Send + Sync {
    fn run<'a>(
        &'a self,
        request: &'a EngineRequest,
    ) -> Pin<Box<dyn Future<Output = EngineResult> + Send + 'a>>;
}
