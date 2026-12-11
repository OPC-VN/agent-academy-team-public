pub(crate) struct EngineRole {
    pub id: &'static str,
    pub max_output_words: u32,
    pub timeout_ms: u64,
}

pub(crate) const TUTOR: EngineRole = EngineRole {
    id: "tutor",
    max_output_words: 150,
    timeout_ms: 120_000,
};
